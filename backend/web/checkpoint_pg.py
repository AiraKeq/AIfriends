"""LangGraph PostgreSQL 检查点后端适配、连接池初始化、按会话裁剪与运维瘦身。

当 CHECKPOINT_DATABASE_URL（或 DATABASE_URL）为 postgres:// / postgresql:// 时启用
langgraph-checkpoint-postgres（PostgresSaver + psycopg_pool）；否则零依赖降级到 SQLite WAL。
"""
from __future__ import annotations

import logging
import os

from django.conf import settings

logger = logging.getLogger(__name__)


def is_postgres_dsn(dsn: str | None) -> bool:
    return bool(dsn and str(dsn).strip().lower().startswith(('postgres://', 'postgresql://')))


def get_checkpoint_dsn() -> str:
    dsn = str(getattr(settings, 'CHECKPOINT_DATABASE_URL', '') or '').strip()
    if is_postgres_dsn(dsn):
        return dsn
    return ''


def create_pg_checkpointer(dsn: str):
    """构建带连接池与 autocommit 兼容参数的 PostgresSaver，并初始化官方四张迁移表。"""
    from langgraph.checkpoint.postgres import PostgresSaver
    from psycopg.rows import dict_row
    from psycopg_pool import ConnectionPool

    max_size = max(2, int(os.getenv('PG_CHECKPOINT_POOL_MAX', '10')))
    pool = ConnectionPool(
        conninfo=dsn,
        min_size=1,
        max_size=max_size,
        open=True,
        kwargs={
            'autocommit': True,
            'prepare_threshold': 0,
            'row_factory': dict_row,
        },
    )
    saver = PostgresSaver(pool)
    saver.setup()
    return saver, pool


def _pg_existing_tables(cur) -> set[str]:
    names = ('checkpoints', 'checkpoint_blobs', 'checkpoint_writes')
    existing: set[str] = set()
    for name in names:
        cur.execute('SELECT to_regclass(%s)', (f'public.{name}',))
        row = cur.fetchone()
        if row and row[0] is not None:
            existing.add(name)
    return existing


def _pg_tables_total_bytes(cur, tables: set[str]) -> int:
    total = 0
    for name in sorted(tables):
        cur.execute('SELECT pg_total_relation_size(%s)', (name,))
        row = cur.fetchone()
        if row and row[0] is not None:
            total += int(row[0])
    return total


def _prune_pg_thread_ns(
    cur,
    thread_id: str,
    checkpoint_ns: str,
    *,
    keep_last: int,
    has_writes: bool,
    dry_run: bool,
) -> tuple[int, int]:
    cur.execute(
        'SELECT checkpoint_id FROM checkpoints '
        'WHERE thread_id = %s AND checkpoint_ns = %s '
        'ORDER BY checkpoint_id DESC LIMIT %s',
        (thread_id, checkpoint_ns, keep_last),
    )
    kept_ids = [row[0] for row in cur.fetchall()]
    if not kept_ids:
        return 0, 0

    if dry_run:
        cur.execute(
            'SELECT count(*) FROM checkpoints '
            'WHERE thread_id = %s AND checkpoint_ns = %s AND NOT (checkpoint_id = ANY(%s))',
            (thread_id, checkpoint_ns, kept_ids),
        )
        del_ckpts = int(cur.fetchone()[0])
        del_writes = 0
        if has_writes:
            cur.execute(
                'SELECT count(*) FROM checkpoint_writes '
                'WHERE thread_id = %s AND checkpoint_ns = %s AND NOT (checkpoint_id = ANY(%s))',
                (thread_id, checkpoint_ns, kept_ids),
            )
            del_writes = int(cur.fetchone()[0])
        return del_ckpts, del_writes

    cur.execute(
        'DELETE FROM checkpoints '
        'WHERE thread_id = %s AND checkpoint_ns = %s AND NOT (checkpoint_id = ANY(%s))',
        (thread_id, checkpoint_ns, kept_ids),
    )
    del_ckpts = max(0, cur.rowcount or 0)
    del_writes = 0
    if has_writes:
        cur.execute(
            'DELETE FROM checkpoint_writes '
            'WHERE thread_id = %s AND checkpoint_ns = %s AND NOT (checkpoint_id = ANY(%s))',
            (thread_id, checkpoint_ns, kept_ids),
        )
        del_writes = max(0, cur.rowcount or 0)
    return del_ckpts, del_writes


def _delete_unreferenced_pg_blobs(cur, thread_id: str | None = None) -> int:
    if thread_id is not None:
        cur.execute(
            "DELETE FROM checkpoint_blobs b "
            "WHERE b.thread_id = %s AND NOT EXISTS ("
            "  SELECT 1 FROM checkpoints c, LATERAL jsonb_each_text(c.checkpoint -> 'channel_versions') kv "
            "  WHERE c.thread_id = b.thread_id AND c.checkpoint_ns = b.checkpoint_ns "
            "    AND kv.key = b.channel AND kv.value = b.version"
            ")",
            (thread_id,),
        )
    else:
        cur.execute(
            "DELETE FROM checkpoint_blobs b "
            "WHERE NOT EXISTS ("
            "  SELECT 1 FROM checkpoints c, LATERAL jsonb_each_text(c.checkpoint -> 'channel_versions') kv "
            "  WHERE c.thread_id = b.thread_id AND c.checkpoint_ns = b.checkpoint_ns "
            "    AND kv.key = b.channel AND kv.value = b.version"
            ")"
        )
    return max(0, cur.rowcount or 0)


def _prune_pg_thread(
    cur,
    thread_id: str,
    *,
    keep_last: int,
    has_writes: bool,
    has_blobs: bool,
    dry_run: bool = False,
) -> tuple[int, int]:
    cur.execute('SELECT DISTINCT checkpoint_ns FROM checkpoints WHERE thread_id = %s', (thread_id,))
    namespaces = [row[0] for row in cur.fetchall()]
    total_ckpts, total_writes = 0, 0
    for ns in namespaces:
        c_del, w_del = _prune_pg_thread_ns(
            cur,
            thread_id,
            ns,
            keep_last=keep_last,
            has_writes=has_writes,
            dry_run=dry_run,
        )
        total_ckpts += c_del
        total_writes += w_del
    if has_blobs and not dry_run and (total_ckpts > 0 or total_writes > 0):
        _delete_unreferenced_pg_blobs(cur, thread_id=thread_id)
    return total_ckpts, total_writes


def delete_pg_friend_checkpoints(dsn: str, thread_ids: list[str]) -> int:
    if not thread_ids:
        return 0
    import psycopg

    total_deleted = 0
    with psycopg.connect(dsn, autocommit=False) as conn:
        with conn.cursor() as cur:
            tables = _pg_existing_tables(cur)
            if 'checkpoints' in tables:
                cur.execute('DELETE FROM checkpoints WHERE thread_id = ANY(%s)', (thread_ids,))
                total_deleted += max(0, cur.rowcount or 0)
            if 'checkpoint_blobs' in tables:
                cur.execute('DELETE FROM checkpoint_blobs WHERE thread_id = ANY(%s)', (thread_ids,))
            if 'checkpoint_writes' in tables:
                cur.execute('DELETE FROM checkpoint_writes WHERE thread_id = ANY(%s)', (thread_ids,))
        conn.commit()
    return total_deleted


def prune_pg_friend_checkpoints(dsn: str, friend_id: int, *, keep_last: int = 10) -> tuple[int, int]:
    import psycopg

    thread_id = f'friend-{int(friend_id)}'
    with psycopg.connect(dsn, autocommit=False) as conn:
        with conn.cursor() as cur:
            tables = _pg_existing_tables(cur)
            if 'checkpoints' not in tables:
                return 0, 0
            c_del, w_del = _prune_pg_thread(
                cur,
                thread_id,
                keep_last=keep_last,
                has_writes=('checkpoint_writes' in tables),
                has_blobs=('checkpoint_blobs' in tables),
                dry_run=False,
            )
        if c_del or w_del:
            conn.commit()
        return c_del, w_del


def compact_pg_checkpoints(
    dsn: str,
    *,
    keep_last: int = 5,
    valid_friend_ids: set[int] | None = None,
    vacuum: bool = True,
    dry_run: bool = False,
) -> dict:
    """全面瘦身 PostgreSQL LangGraph 检查点表：清理孤儿好友、裁剪旧快照并按需执行 VACUUM。"""
    import psycopg

    summary = {
        'exists': True,
        'backend': 'postgresql',
        'db_path': 'postgresql',
        'size_before': 0,
        'size_after': 0,
        'threads_scanned': 0,
        'orphan_threads': 0,
        'deleted_checkpoints': 0,
        'deleted_writes': 0,
        'vacuumed': False,
        'vacuum_skipped': False,
        'dry_run': dry_run,
    }
    with psycopg.connect(dsn, autocommit=False) as conn:
        with conn.cursor() as cur:
            tables = _pg_existing_tables(cur)
            if 'checkpoints' not in tables:
                summary['exists'] = False
                return summary
            has_writes = 'checkpoint_writes' in tables
            has_blobs = 'checkpoint_blobs' in tables
            summary['size_before'] = _pg_tables_total_bytes(cur, tables)

            cur.execute('SELECT DISTINCT thread_id FROM checkpoints')
            thread_ids = [str(row[0]) for row in cur.fetchall()]
            summary['threads_scanned'] = len(thread_ids)

            orphan_ids: list[str] = []
            live_ids: list[str] = []
            for tid in thread_ids:
                if valid_friend_ids is not None and tid.startswith('friend-'):
                    raw_fid = tid[len('friend-'):]
                    if raw_fid.isdigit() and int(raw_fid) not in valid_friend_ids:
                        orphan_ids.append(tid)
                        continue
                live_ids.append(tid)
            summary['orphan_threads'] = len(orphan_ids)

            del_ckpts = 0
            del_writes = 0
            if orphan_ids:
                if dry_run:
                    cur.execute('SELECT count(*) FROM checkpoints WHERE thread_id = ANY(%s)', (orphan_ids,))
                    del_ckpts += int(cur.fetchone()[0])
                    if has_writes:
                        cur.execute('SELECT count(*) FROM checkpoint_writes WHERE thread_id = ANY(%s)', (orphan_ids,))
                        del_writes += int(cur.fetchone()[0])
                else:
                    cur.execute('DELETE FROM checkpoints WHERE thread_id = ANY(%s)', (orphan_ids,))
                    del_ckpts += max(0, cur.rowcount or 0)
                    if has_writes:
                        cur.execute('DELETE FROM checkpoint_writes WHERE thread_id = ANY(%s)', (orphan_ids,))
                        del_writes += max(0, cur.rowcount or 0)
                    if has_blobs:
                        cur.execute('DELETE FROM checkpoint_blobs WHERE thread_id = ANY(%s)', (orphan_ids,))

            for tid in live_ids:
                c_del, w_del = _prune_pg_thread(
                    cur,
                    tid,
                    keep_last=keep_last,
                    has_writes=has_writes,
                    has_blobs=has_blobs,
                    dry_run=dry_run,
                )
                del_ckpts += c_del
                del_writes += w_del

            if has_writes:
                orphan_writes_cond = (
                    'WHERE NOT EXISTS ('
                    '  SELECT 1 FROM checkpoints c WHERE c.thread_id = checkpoint_writes.thread_id '
                    '  AND c.checkpoint_ns = checkpoint_writes.checkpoint_ns '
                    '  AND c.checkpoint_id = checkpoint_writes.checkpoint_id'
                    ')'
                )
                if dry_run:
                    cur.execute(f'SELECT count(*) FROM checkpoint_writes {orphan_writes_cond}')
                    del_writes += int(cur.fetchone()[0])
                else:
                    cur.execute(f'DELETE FROM checkpoint_writes {orphan_writes_cond}')
                    del_writes += max(0, cur.rowcount or 0)

            if has_blobs and not dry_run:
                _delete_unreferenced_pg_blobs(cur)

            summary['deleted_checkpoints'] = del_ckpts
            summary['deleted_writes'] = del_writes
        if not dry_run:
            conn.commit()

    if vacuum and not dry_run:
        try:
            with psycopg.connect(dsn, autocommit=True) as vconn, vconn.cursor() as vcur:
                for tbl in sorted(tables):
                    vcur.execute(f'VACUUM (ANALYZE) {tbl}')
                summary['vacuumed'] = True
        except psycopg.Error as exc:
            logger.warning('PostgreSQL 检查点 VACUUM 跳过: %s', exc)
            summary['vacuum_skipped'] = True

    with psycopg.connect(dsn, autocommit=True) as sconn, sconn.cursor() as scur:
        summary['size_after'] = _pg_tables_total_bytes(scur, tables)
    return summary
