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
