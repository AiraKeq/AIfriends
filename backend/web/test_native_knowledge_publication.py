"""临时本地LanceDB的集成检查；向量为固定测试数据，不加载真实模型。"""
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import lancedb
import pyarrow as pa
from django.test import SimpleTestCase
from langchain_core.documents import Document
from langchain_community.vectorstores import LanceDB

from web.documents.utils import insert_documents as writer
from web.documents.utils.retriever import hybrid_retrieve


class NativeKnowledgePublicationTests(SimpleTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.patch_dir = patch.object(writer, '_docs_dir', return_value=self.root)
        self.patch_dir.start()
        self.addCleanup(self.patch_dir.stop)
        self.embeddings = SimpleNamespace(embed_documents=lambda texts: [[1.0, 0.0] for _ in texts],
                                          embed_query=lambda query: [1.0, 0.0])
        self.patch_embed = patch.object(writer, 'CustomEmbeddings', return_value=self.embeddings)
        self.patch_embed.start()
        self.addCleanup(self.patch_embed.stop)
        self.path = self.root / 'new.md'
        self.path.write_text('# current\nMAX_TOOL_ROUNDS current', encoding='utf-8')
        chunks = [Document(page_content='MAX_TOOL_ROUNDS old', metadata={
            'source': 'old.md', 'section': 'old', 'character_id': 'global', 'doc_id': '42',
        }), Document(page_content='MAX_TOOL_ROUNDS other', metadata={
            'source': 'other.md', 'section': 'other', 'character_id': 'global', 'doc_id': '7',
        })]
        self.db = lancedb.connect(str(self.root / 'lancedb_storage'))
        self.db.create_table(writer.TABLE_NAME, data=writer._embedded_rows(chunks, self.embeddings))

    def test_merge_replaces_only_target_document_and_live_query_filters_old_versions(self):
        writer.upsert_document_chunks(self.path, 'new.md', doc_id='42')
        table = self.db.open_table(writer.TABLE_NAME)
        rows = table.to_arrow().to_pylist()
        self.assertEqual(len(rows), 2)
        self.assertTrue(any(row['text'] == 'MAX_TOOL_ROUNDS other' for row in rows))
        self.assertFalse(any(row['text'] == 'MAX_TOOL_ROUNDS old' for row in rows))
        store = LanceDB(connection=self.db, embedding=self.embeddings, table_name=writer.TABLE_NAME)
        results = hybrid_retrieve('MAX_TOOL_ROUNDS', store, db=self.db,
                                  published_versions={'42': 2}, allowed_scopes=('global',), bm25_min_score=0)
        self.assertTrue(results)
        self.assertEqual({result['doc_id'] for result in results}, {'42'})
        self.assertEqual(results[0]['version'], 2)

    def test_merge_matches_fixed_size_vector_schema(self):
        fixed_schema = pa.schema([
            pa.field('vector', pa.list_(pa.float32(), 2)),
            pa.field('id', pa.string()),
            pa.field('text', pa.string()),
            pa.field('metadata', pa.struct([
                pa.field('source', pa.string()),
                pa.field('section', pa.string()),
                pa.field('character_id', pa.string()),
                pa.field('doc_id', pa.string()),
            ])),
        ])
        fixed_rows = pa.Table.from_pylist([{
            'id': 'old-1',
            'vector': [1.0, 0.0],
            'text': 'fixed old row',
            'metadata': {'source': 'old.md', 'section': 'old', 'character_id': 'global', 'doc_id': '99'},
        }], schema=fixed_schema)
        self.db.create_table(writer.TABLE_NAME, data=fixed_rows, mode='overwrite')

        writer.upsert_document_chunks(self.path, 'new.md', doc_id='99')
        rows = self.db.open_table(writer.TABLE_NAME).to_arrow().to_pylist()
        self.assertEqual(len(rows), 1)
        self.assertIn('MAX_TOOL_ROUNDS current', rows[0]['text'])

    def test_full_rebuild_failure_preserves_previous_table(self):
        chunks = [Document(page_content='bad vector', metadata={
            'source': 'new.md', 'section': 'new', 'character_id': 'global', 'doc_id': '42',
        })]
        with patch.object(writer, '_load_builtin_chunks', return_value=(1, chunks)), \
                patch.object(writer, '_load_db_document_chunks', return_value=(0, [])), \
                patch.object(writer, '_embedded_rows', return_value=[{'bad_schema': object()}]):
            with self.assertRaises(Exception):
                writer.insert_documents()
        rows = self.db.open_table(writer.TABLE_NAME).to_arrow().to_pylist()
        self.assertEqual(len(rows), 2)
        self.assertTrue(any(row['text'] == 'MAX_TOOL_ROUNDS old' for row in rows))

    def test_hot_vector_cache_exact_distance_and_character_style_example_lookup(self):
        import types
        import numpy as np
        import pyarrow as pa
        from langchain_community.vectorstores import LanceDB
        from web.documents.utils.custom_embeddings import CustomEmbeddings, clear_query_embedding_cache
        from web.documents.utils.retriever import (
            clear_retrieval_caches,
            hybrid_retrieve,
            retrieve_character_style_examples,
        )

        clear_retrieval_caches()
        clear_query_embedding_cache()

        rows = pa.Table.from_pylist([
            {
                'id': 'char7-1',
                'vector': [1.0, 0.0],
                'text': '大肥鱼回：胡说，这叫流体力学里阻尼最小的流畅流线型！',
                'metadata': {'source': 'feiyu_examples.md', 'section': '护短', 'character_id': '7', 'doc_id': '101'},
            },
            {
                'id': 'char7-combat',
                'vector': [0.0, 1.0],
                'text': '## 无法战斗\n对不起呀……',
                'metadata': {'source': 'voice.md', 'section': '无法战斗', 'character_id': '7', 'doc_id': '101'},
            },
            {
                'id': 'char7-greeting',
                'vector': [0.1, 0.9],
                'text': '## 初次见面与重逢问候\n嗨，好久不见呀！',
                'metadata': {'source': '日常聊天说话示例集.md', 'section': '初次见面与重逢问候', 'character_id': '7', 'doc_id': '101'},
            },
            {
                'id': 'global-1',
                'vector': [0.99, 0.05],
                'text': '全局系统文档：LangGraph 检查点配置说明。',
                'metadata': {'source': 'arch.md', 'section': '架构', 'character_id': 'global', 'doc_id': '102'},
            },
        ])
        self.db.create_table(writer.TABLE_NAME, data=rows, mode='overwrite')

        embed_calls = []

        class StubEmb:
            model_dir = 'stub-test'

            def embed_query(self, q):
                embed_calls.append(q)
                if '流线型' in q or '胖' in q:
                    return [1.0, 0.0]
                return [0.0, 1.0]

        vdb = LanceDB(connection=self.db, embedding=StubEmb(), table_name=writer.TABLE_NAME)
        # 1. hybrid_retrieve 使用内存热索引并在 preferred_scope 场景只算一次向量，不重复触发 embed_query
        res = hybrid_retrieve(
            '感觉你胖了一圈是流线型吗',
            vdb,
            db=self.db,
            k=2,
            mode='vector',
            allowed_scopes=('7', 'global'),
            preferred_scope='7',
            published_versions={'101': 1, '102': 1},
            distance_threshold=0.5,
        )
        self.assertEqual(len(res), 2)
        self.assertEqual(res[0]['character_id'], '7')
        self.assertAlmostEqual(res[0]['distance'], 0.0, places=5)
        self.assertEqual(len(embed_calls), 1)

        # 2. retrieve_character_style_examples 严格只查目标角色专属片段，且在问候场景过滤战斗受击台词
        style_hits = retrieve_character_style_examples(
            '哈哈你好胖',
            vdb,
            db=self.db,
            character_id=7,
            published_versions={'101': 1, '102': 1},
            k=2,
            max_distance=1.15,
        )
        self.assertGreaterEqual(len(style_hits), 1)
        self.assertTrue(all(hit['character_id'] == '7' for hit in style_hits))
        self.assertIn('流畅流线型', style_hits[0]['content'])

        greeting_hits = retrieve_character_style_examples(
            '你好啊',
            vdb,
            db=self.db,
            character_id=7,
            published_versions={'101': 1, '102': 1},
            k=2,
            max_distance=1.25,
        )
        self.assertEqual(len(greeting_hits), 1)
        self.assertEqual(greeting_hits[0]['section'], '初次见面与重逢问候')
        self.assertFalse(any(hit['section'] == '无法战斗' for hit in greeting_hits))

        # 3. CustomEmbeddings.embed_query 的 LRU 缓存：同问句重复查询只执行 1 次真实推理
        onnx_runs = []

        def fake_embed(self_inst, texts):
            onnx_runs.append(list(texts))
            return np.array([[0.6, 0.8]], dtype=np.float32)

        with patch.object(CustomEmbeddings, '_load', return_value=(None, None, [])), \
             patch.object(CustomEmbeddings, '_embed', fake_embed):
            emb = CustomEmbeddings()
            v1 = emb.embed_query('在吗')
            v2 = emb.embed_query('  在吗  ')
            self.assertEqual(len(onnx_runs), 1)
            self.assertEqual(len(v1), 2)
            self.assertAlmostEqual(v1[0], v2[0], places=6)
