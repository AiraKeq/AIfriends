import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase, override_settings
from langchain_core.documents import Document
from rest_framework.test import APIClient

from web.models.character import Character
from web.models.knowledge import KnowledgeDocument
from web.models.user import UserProfile
from web.documents.utils.publication import published_document_versions
from web.documents.utils.retriever import BM25Index, ChunkRecord, hybrid_retrieve


class KnowledgePublicationTests(TestCase):
    def setUp(self):
        self.media = tempfile.TemporaryDirectory()
        self.addCleanup(self.media.cleanup)
        self.settings_override = override_settings(MEDIA_ROOT=self.media.name)
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)
        self.user = User.objects.create_user(username='publisher')
        profile = UserProfile.objects.create(user=self.user)
        self.character = Character.objects.create(author=profile, name='角色', profile='设定', photo='test.png', background_image='test.png')
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def upload(self):
        return self.client.post('/api/knowledge/documents/upload/', {
            'character_id': str(self.character.pk),
            'file': SimpleUploadedFile('facts.md', b'# facts\ncurrent facts', content_type='text/markdown'),
        }, format='multipart')

    def test_index_preparation_failure_keeps_previous_active(self):
        with patch('web.views.knowledge.views.upsert_document_chunks', return_value=1):
            self.assertEqual(self.upload().status_code, 201)
        previous = KnowledgeDocument.objects.get(is_active=True)
        def fail(**kwargs):
            staged = KnowledgeDocument.objects.get(pk=kwargs['doc_id'])
            self.assertFalse(staged.is_active)
            self.assertEqual(published_document_versions(), {str(previous.pk): 1})
            raise RuntimeError('embedding failed')
        with patch('web.views.knowledge.views.upsert_document_chunks', side_effect=fail):
            self.assertEqual(self.upload().status_code, 400)
        previous.refresh_from_db()
        self.assertTrue(previous.is_active)
        self.assertEqual(KnowledgeDocument.objects.count(), 1)

    def test_cleanup_failure_is_reported_and_old_chunks_excluded(self):
        with patch('web.views.knowledge.views.upsert_document_chunks', return_value=1):
            self.upload()
            old = KnowledgeDocument.objects.get(is_active=True)
            with patch('web.views.knowledge.views.delete_document_chunks', side_effect=RuntimeError('cleanup failed')):
                response = self.upload()
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data['warnings'])
        current = KnowledgeDocument.objects.get(is_active=True)
        old.refresh_from_db()
        self.assertFalse(old.is_active)
        self.assertIn('待清理', old.error_message)
        versions = published_document_versions()
        index = BM25Index([
            ChunkRecord('MAX_TOOL_ROUNDS 旧值6', 'facts.md', '旧版', str(self.character.pk), str(old.pk)),
            ChunkRecord('MAX_TOOL_ROUNDS 新值8', 'facts.md', '新版', str(self.character.pk), str(current.pk)),
        ])
        results = hybrid_retrieve('MAX_TOOL_ROUNDS', None, mode='bm25', bm25_index=index,
                                  published_versions=versions, bm25_min_score=0)
        self.assertEqual([r['doc_id'] for r in results], [str(current.pk)])
        self.assertEqual(results[0]['version'], 2)

    def test_constraints_reject_duplicate_version_and_active_group(self):
        with patch('web.views.knowledge.views.upsert_document_chunks', return_value=1):
            self.upload()
        old = KnowledgeDocument.objects.get()
        data = dict(owner=old.owner, character=old.character, title='duplicate', source_name=old.source_name,
                    file='test.md', version_group=old.version_group)
        with self.assertRaises(IntegrityError), transaction.atomic():
            KnowledgeDocument.objects.create(**data, version=old.version, is_active=False)
        with self.assertRaises(IntegrityError), transaction.atomic():
            KnowledgeDocument.objects.create(**data, version=old.version + 1, is_active=True)

    def test_activation_transaction_failure_rolls_back_to_old_version(self):
        with patch('web.views.knowledge.views.upsert_document_chunks', return_value=1):
            self.upload()
            old = KnowledgeDocument.objects.get(is_active=True)
            with patch('web.views.knowledge.views.KnowledgePublishLog.objects.create', side_effect=RuntimeError('log write failed')):
                response = self.upload()
        self.assertEqual(response.status_code, 503)
        self.assertEqual(published_document_versions(), {str(old.pk): 1})
        self.assertEqual(KnowledgeDocument.objects.get(is_active=False).status, 'failed')

    def test_async_upload_returns_202_blocks_pending_rollback_and_handles_failures(self):
        spawned = []

        class FakeThread:
            def __init__(self, target=None, args=(), daemon=False):
                self.target = target
                self.args = args
                spawned.append((target, args))

            def start(self):
                pass

        with patch('web.views.knowledge.views.threading.Thread', side_effect=FakeThread):
            res = self.client.post('/api/knowledge/documents/upload/', {
                'character_id': str(self.character.pk),
                'async': '1',
                'file': SimpleUploadedFile('async_guide.md', b'# guide\nasync content', content_type='text/markdown'),
            }, format='multipart')
        self.assertEqual(res.status_code, 202)
        self.assertEqual(res.data['result'], 'pending')
        self.assertEqual(res.data['document']['status'], 'pending')
        doc_id = res.data['document']['id']
        self.assertEqual(len(spawned), 1)

        # 索引期间禁止回滚
        rb = self.client.post('/api/knowledge/documents/rollback/', {'document_id': doc_id}, format='json')
        self.assertEqual(rb.status_code, 409)

        # 后台执行成功：转 indexed 且激活
        with patch('web.views.knowledge.views.upsert_document_chunks', return_value=2):
            fn, args = spawned[0]
            fn(*args)
        doc = KnowledgeDocument.objects.get(pk=doc_id)
        self.assertEqual(doc.status, 'indexed')
        self.assertTrue(doc.is_active)
        self.assertEqual(doc.chunk_count, 2)

        # 异步二版失败：保留失败记录与错误文案，且一版保持生效
        with patch('web.views.knowledge.views.threading.Thread', side_effect=FakeThread):
            res2 = self.client.post('/api/knowledge/documents/upload/', {
                'character_id': str(self.character.pk),
                'async': '1',
                'file': SimpleUploadedFile('async_guide.md', b'# bad pdf', content_type='text/markdown'),
            }, format='multipart')
        self.assertEqual(res2.status_code, 202)
        with patch('web.views.knowledge.views.upsert_document_chunks', side_effect=RuntimeError('pdf broken')):
            fn2, args2 = spawned[1]
            fn2(*args2)
        failed_doc = KnowledgeDocument.objects.get(pk=res2.data['document']['id'])
        self.assertEqual(failed_doc.status, 'failed')
        self.assertFalse(failed_doc.is_active)
        self.assertIn('pdf broken', failed_doc.error_message)
        doc.refresh_from_db()
        self.assertTrue(doc.is_active)


class AtomicIndexWriteTests(SimpleTestCase):
    def setUp(self):
        from web.documents.utils import insert_documents
        self.module = insert_documents
        self.chunks = [Document(page_content='new facts', metadata={
            'source': 'facts.md', 'section': 'test', 'character_id': 'global', 'doc_id': '42',
        })]

    def test_embedding_failure_never_deletes_existing_document(self):
        table = Mock()
        db = SimpleNamespace(table_names=lambda: [self.module.TABLE_NAME], open_table=lambda _: table)
        with tempfile.TemporaryDirectory() as temp, \
                patch.object(self.module, '_docs_dir', return_value=Path(temp)), \
                patch.object(self.module, 'parse_document_to_chunks', return_value=self.chunks), \
                patch.object(self.module, '_has_scoped_schema', return_value=True), \
                patch.object(self.module.lancedb, 'connect', return_value=db), \
                patch.object(self.module, 'CustomEmbeddings', return_value=SimpleNamespace(
                    embed_documents=Mock(side_effect=RuntimeError('embedding failed')))):
            with self.assertRaises(RuntimeError):
                self.module.upsert_document_chunks(Path('facts.md'), 'facts.md', doc_id='42')
        table.delete.assert_not_called()
        table.merge_insert.assert_not_called()

    def test_rebuild_prepares_vectors_before_atomic_overwrite(self):
        db = Mock()
        events = []
        def embed(texts):
            events.append('embed')
            return [[0.1, 0.2]]
        def create(*args, **kwargs):
            events.append('commit')
            self.assertEqual(kwargs['mode'], 'overwrite')
            raise RuntimeError('commit failed')
        db.create_table.side_effect = create
        with tempfile.TemporaryDirectory() as temp, \
                patch.object(self.module, '_docs_dir', return_value=Path(temp)), \
                patch.object(self.module, '_load_builtin_chunks', return_value=(1, self.chunks)), \
                patch.object(self.module, '_load_db_document_chunks', return_value=(0, [])), \
                patch.object(self.module.lancedb, 'connect', return_value=db), \
                patch.object(self.module, 'CustomEmbeddings', return_value=SimpleNamespace(embed_documents=embed)):
            with self.assertRaises(RuntimeError):
                self.module.insert_documents()
        self.assertEqual(events, ['embed', 'commit'])
        db.drop_table.assert_not_called()


class KnowledgePreviewReadOnlyTests(TestCase):
    def test_owner_can_read_only_preview_uploaded_text_document_and_outsider_blocked(self):
        from django.core.files.base import ContentFile

        owner_user = User.objects.create_user(username='kb_preview_owner', password='pw')
        owner_profile = UserProfile.objects.create(user=owner_user)
        outsider_user = User.objects.create_user(username='kb_preview_outsider', password='pw')
        UserProfile.objects.create(user=outsider_user)

        with tempfile.TemporaryDirectory() as media_tmp, self.settings(MEDIA_ROOT=media_tmp):
            doc = KnowledgeDocument.objects.create(
                owner=owner_profile,
                title='大肥鱼说话示例集',
                source_name='大肥鱼_说话示例集.md',
                file=ContentFile('# 示例\n\n- 胡说，这是流畅流线型！'.encode('utf-8'), name='feiyu_preview.md'),
                file_type='md',
                file_size=48,
                version_group='global:feiyu_preview.md',
                version=1,
                is_active=True,
                status='indexed',
                chunk_count=1,
            )

            owner_client = APIClient()
            owner_client.force_authenticate(user=owner_user)
            res = owner_client.get(f'/api/knowledge/documents/{doc.id}/content/')
            self.assertEqual(res.status_code, 200)
            self.assertTrue(res.data['read_only'])
            self.assertEqual(res.data['preview_mode'], 'text')
            self.assertIn('流畅流线型', res.data['content'])
            # 严格只读：不允许通过预览接口提交写操作
            self.assertEqual(owner_client.post(f'/api/knowledge/documents/{doc.id}/content/', {'content': 'bad'}).status_code, 405)

            outsider_client = APIClient()
            outsider_client.force_authenticate(user=outsider_user)
            self.assertEqual(outsider_client.get(f'/api/knowledge/documents/{doc.id}/content/').status_code, 404)
