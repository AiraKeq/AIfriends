"""PostgreSQL 主库与 LangGraph 检查点双引擎配置、裁剪瘦身、级联清理及 SQLite 迁移回归测试。"""

import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from typing import Annotated, TypedDict
from unittest.mock import MagicMock, patch

from django.core.management import call_command
from django.test import TestCase, override_settings
from langchain_core.messages import HumanMessage
from langgraph.graph import add_messages

from backend import settings as project_settings
from web import checkpoint_pg
from web.views.friend.message.chat import graph as graph_mod


class FakePgCursor:
    """模拟 psycopg cursor，记录执行过的 SQL 与参数并按预设规则返回行。"""

    def __init__(self):
        self.executed: list[tuple[str, object]] = []
        self._next_results: list[list[tuple]] = []
        self.rowcount = 1

    def queue_result(self, rows: list[tuple]) -> None:
        self._next_results.append(rows)

    def execute(self, sql: str, params=None):
        self.executed.append((' '.join(sql.split()), params))

    def fetchone(self):
        if not self._next_results:
            return None
        rows = self._next_results.pop(0)
        return rows[0] if rows else None

    def fetchall(self):
        if not self._next_results:
            return []
        return self._next_results.pop(0)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakePgConnection:
    def __init__(self, cursor: FakePgCursor):
        self._cursor = cursor
        self.committed = False

    def cursor(self):
        return self._cursor

    def commit(self):
        self.committed = True

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class PostgresIntegrationTests(TestCase):
    def tearDown(self):
        graph_mod.reset_checkpointer()

    def test_settings_builds_sqlite_by_default_and_postgresql_from_database_url(self):
        sqlite_cfg = project_settings._build_databases('')
        self.assertEqual(sqlite_cfg['default']['ENGINE'], 'django.db.backends.sqlite3')

        pg_cfg = project_settings._build_databases(
            'postgresql://aifriends:p%40ss%231@127.0.0.1:5433/aifriends_prod?sslmode=require&connect_timeout=8'
        )
        default = pg_cfg['default']
        self.assertEqual(default['ENGINE'], 'django.db.backends.postgresql')
        self.assertEqual(default['NAME'], 'aifriends_prod')
        self.assertEqual(default['USER'], 'aifriends')
        self.assertEqual(default['PASSWORD'], 'p@ss#1')
        self.assertEqual(default['HOST'], '127.0.0.1')
        self.assertEqual(default['PORT'], '5433')
        self.assertEqual(default['CONN_MAX_AGE'], 60)
        self.assertTrue(default['CONN_HEALTH_CHECKS'])
        self.assertEqual(default['OPTIONS']['sslmode'], 'require')
        self.assertEqual(default['OPTIONS']['connect_timeout'], 8)

    def test_checkpoint_dsn_detection_and_pool_setup(self):
        with override_settings(CHECKPOINT_DATABASE_URL=''):
            self.assertEqual(checkpoint_pg.get_checkpoint_dsn(), '')

        dsn = 'postgresql://aifriends:secret@127.0.0.1:5432/aifriends'
        with override_settings(CHECKPOINT_DATABASE_URL=dsn):
            self.assertEqual(checkpoint_pg.get_checkpoint_dsn(), dsn)
            mock_pool = MagicMock()
            mock_saver = MagicMock()
            with patch('psycopg_pool.ConnectionPool', return_value=mock_pool) as pool_cls, \
                    patch('langgraph.checkpoint.postgres.PostgresSaver', return_value=mock_saver) as saver_cls:
                saver = graph_mod.get_checkpointer()
            self.assertIs(saver, mock_saver)
            pool_cls.assert_called_once()
            call_kwargs = pool_cls.call_args.kwargs
            self.assertEqual(call_kwargs['conninfo'], dsn)
            self.assertTrue(call_kwargs['kwargs']['autocommit'])
            self.assertEqual(call_kwargs['kwargs']['prepare_threshold'], 0)
            saver_cls.assert_called_once_with(mock_pool)
            mock_saver.setup.assert_called_once()

    def test_delete_prune_and_compact_dispatch_to_postgres_when_dsn_enabled(self):
        dsn = 'postgresql://aifriends:secret@127.0.0.1:5432/aifriends'
        fake_cur = FakePgCursor()
        # _pg_existing_tables(checkpoints, checkpoint_blobs, checkpoint_writes)
        fake_cur.queue_result([('checkpoints',)])
        fake_cur.queue_result([('checkpoint_blobs',)])
        fake_cur.queue_result([('checkpoint_writes',)])
        fake_cur.rowcount = 3
        fake_conn = FakePgConnection(fake_cur)

        with override_settings(CHECKPOINT_DATABASE_URL=dsn), \
                patch('psycopg.connect', return_value=fake_conn):
            deleted = graph_mod.delete_friend_checkpoints([7, 8])
        self.assertEqual(deleted, 3)
        self.assertTrue(fake_conn.committed)
        sql_texts = [sql for sql, _ in fake_cur.executed]
        self.assertTrue(any('DELETE FROM checkpoints WHERE thread_id = ANY' in s for s in sql_texts))
        self.assertTrue(any('DELETE FROM checkpoint_blobs WHERE thread_id = ANY' in s for s in sql_texts))
        self.assertTrue(any('DELETE FROM checkpoint_writes WHERE thread_id = ANY' in s for s in sql_texts))

        # compact_checkpoints 正常走 PG 裁剪 + VACUUM 分支
        compact_cur = FakePgCursor()
        # _pg_existing_tables (3 次) + _pg_tables_total_bytes (3 次)
        compact_cur.queue_result([('checkpoints',)])
        compact_cur.queue_result([('checkpoint_blobs',)])
        compact_cur.queue_result([('checkpoint_writes',)])
        compact_cur.queue_result([(4096,)])
        compact_cur.queue_result([(8192,)])
        compact_cur.queue_result([(2048,)])
        # DISTINCT thread_id -> 1 个孤儿 + 1 个活好友
        compact_cur.queue_result([('friend-999',), ('friend-1',)])
        # prune friend-1 namespaces -> ['']
        compact_cur.queue_result([('',)])
        # top keep_last checkpoint_ids -> ['ck-3', 'ck-2']
        compact_cur.queue_result([('ck-3',), ('ck-2',)])
        # final size_after total_bytes (3 次)
        compact_cur.queue_result([(1024,)])
        compact_cur.queue_result([(1024,)])
        compact_cur.queue_result([(512,)])
        compact_cur.rowcount = 2
        compact_conn = FakePgConnection(compact_cur)

        with override_settings(CHECKPOINT_DATABASE_URL=dsn), \
                patch('psycopg.connect', return_value=compact_conn):
            summary = graph_mod.compact_checkpoints(keep_last=2, valid_friend_ids={1}, vacuum=True)

        self.assertEqual(summary['backend'], 'postgresql')
        self.assertEqual(summary['threads_scanned'], 2)
        self.assertEqual(summary['orphan_threads'], 1)
        self.assertTrue(summary['vacuumed'])
        self.assertEqual(summary['size_before'], 14336)
        self.assertEqual(summary['size_after'], 2560)
        compact_sql = [sql for sql, _ in compact_cur.executed]
        self.assertTrue(any('VACUUM (ANALYZE) checkpoints' in s for s in compact_sql))

    def test_migrate_checkpoints_to_postgres_preserves_interrupt_writes_and_is_idempotent(self):
        from langgraph.checkpoint.sqlite import SqliteSaver
        from langgraph.graph import END, START, StateGraph
        from langgraph.types import interrupt

        class MiniState(TypedDict):
            messages: Annotated[list, add_messages]

        def gate_node(_state: MiniState):
            approved = interrupt({'fact': '用户喝无糖美式'})
            return {'messages': [HumanMessage(content=f'ok={approved}')]}

        builder = StateGraph(MiniState)
        builder.add_node('gate', gate_node)
        builder.add_edge(START, 'gate')
        builder.add_edge('gate', END)

        with tempfile.TemporaryDirectory() as tmpdir:
            ckpt_db = Path(tmpdir) / 'checkpoints.sqlite3'
            with closing(sqlite3.connect(str(ckpt_db), check_same_thread=False)) as conn:
                sq_saver = SqliteSaver(conn)
                sq_saver.setup()
                app = builder.compile(checkpointer=sq_saver)
                app.invoke({'messages': [HumanMessage('hi')]}, {'configurable': {'thread_id': 'friend-12'}})

            stored_rows: list[dict] = []
            stored_writes: list[tuple] = []

            class FakeTargetSaver:
                def setup(self):
                    return None

                def put(self, config, checkpoint, metadata, new_versions):
                    stored_rows.append({
                        'thread_id': config['configurable']['thread_id'],
                        'checkpoint_ns': config['configurable'].get('checkpoint_ns', ''),
                        'parent_id': config['configurable'].get('checkpoint_id'),
                        'checkpoint_id': checkpoint['id'],
                        'new_versions': new_versions,
                    })
                    return config

                def put_writes(self, config, writes, task_id):
                    stored_writes.append((config['configurable']['checkpoint_id'], task_id, list(writes)))

            class FakePool:
                def __init__(self):
                    self.existing = []

                def connection(self):
                    cur = FakePgCursor()
                    cur.fetchall = lambda: list(self.existing)
                    return FakePgConnection(cur)

                def close(self):
                    return None

            fake_pool = FakePool()
            fake_saver = FakeTargetSaver()

            with patch(
                'web.management.commands.migrate_checkpoints_to_postgres.get_checkpoint_dsn',
                return_value='postgresql://aifriends:pw@127.0.0.1:5432/aifriends',
            ), patch(
                'web.management.commands.migrate_checkpoints_to_postgres.create_pg_checkpointer',
                return_value=(fake_saver, fake_pool),
            ):
                call_command('migrate_checkpoints_to_postgres', source=str(ckpt_db))
                first_count = len(stored_rows)
                self.assertGreaterEqual(first_count, 2)
                self.assertTrue(stored_writes, 'interrupt 产生的 pending_writes 应同步迁移到 PG')

                # 模拟再次执行（已有记录应被幂等跳过）
                fake_pool.existing = [
                    {
                        'thread_id': r['thread_id'],
                        'checkpoint_ns': r['checkpoint_ns'],
                        'checkpoint_id': r['checkpoint_id'],
                    }
                    for r in stored_rows
                ]
                call_command('migrate_checkpoints_to_postgres', source=str(ckpt_db))
                self.assertEqual(len(stored_rows), first_count)
