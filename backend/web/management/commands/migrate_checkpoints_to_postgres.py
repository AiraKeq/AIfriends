"""将历史 checkpoints.sqlite3 中的全部 LangGraph 会话快照无损迁移至 PostgreSQL（幂等）。"""
from __future__ import annotations

import sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from web.checkpoint_pg import create_pg_checkpointer, get_checkpoint_dsn
from web.views.friend.message.chat import graph as graph_mod


class Command(BaseCommand):
    help = '将 checkpoints.sqlite3 无损迁移至 PostgreSQL LangGraph 检查点表'

    def add_arguments(self, parser):
        parser.add_argument(
            '--source',
            default=str(graph_mod.CHECKPOINT_DB),
            help='源 checkpoints.sqlite3 路径',
        )
        parser.add_argument(
            '--target',
            default='',
            help='目标 PostgreSQL DSN（默认读取 CHECKPOINT_DATABASE_URL / DATABASE_URL）',
        )

    def handle(self, *args, **options):
        source_path = Path(options['source'])
        if not source_path.exists():
            self.stdout.write(self.style.WARNING(f'未找到源检查点文件：{source_path}，跳过迁移'))
            return

        dsn = (options['target'] or get_checkpoint_dsn()).strip()
        if not dsn:
            raise CommandError('未检测到 PostgreSQL DSN，请设置 CHECKPOINT_DATABASE_URL / DATABASE_URL 或传入 --target')

        from langgraph.checkpoint.sqlite import SqliteSaver

        with closing(sqlite3.connect(str(source_path), timeout=30.0)) as sq_conn:
            sqlite_saver = SqliteSaver(sq_conn)
            all_tuples = list(sqlite_saver.list(None))

        saver, pool = create_pg_checkpointer(dsn)
        try:
            existing_keys: set[tuple[str, str, str]] = set()
            with pool.connection() as pg_conn, pg_conn.cursor() as cur:
                cur.execute('SELECT thread_id, checkpoint_ns, checkpoint_id FROM checkpoints')
                for row in cur.fetchall():
                    existing_keys.add((row['thread_id'], row['checkpoint_ns'], row['checkpoint_id']))

            # 按 (thread_id, checkpoint_ns) 分组并按 checkpoint_id 升序（先父后子）写入
            grouped: dict[tuple[str, str], list] = defaultdict(list)
            for item in all_tuples:
                cfg = item.config['configurable']
                grouped[(str(cfg['thread_id']), str(cfg.get('checkpoint_ns') or ''))].append(item)

            migrated = 0
            skipped = 0
            for (tid, ns), items in grouped.items():
                items.sort(key=lambda t: str(t.config['configurable']['checkpoint_id']))
                for item in items:
                    cid = str(item.config['configurable']['checkpoint_id'])
                    if (tid, ns, cid) in existing_keys:
                        skipped += 1
                        continue
                    put_cfg = (
                        item.parent_config
                        if item.parent_config is not None
                        else {'configurable': {'thread_id': tid, 'checkpoint_ns': ns}}
                    )
                    new_versions = dict(item.checkpoint.get('channel_versions') or {})
                    saver.put(put_cfg, item.checkpoint, item.metadata or {}, new_versions)

                    if item.pending_writes:
                        by_task: dict[str, list[tuple[str, object]]] = defaultdict(list)
                        for task_id, channel, value in item.pending_writes:
                            by_task[str(task_id)].append((channel, value))
                        for task_id, task_writes in by_task.items():
                            saver.put_writes(item.config, task_writes, task_id)
                    existing_keys.add((tid, ns, cid))
                    migrated += 1
        finally:
            pool.close()

        self.stdout.write(
            self.style.SUCCESS(f'检查点迁移完成：共扫描 {len(all_tuples)} 条，新写入 {migrated} 条，已存在跳过 {skipped} 条。')
        )
