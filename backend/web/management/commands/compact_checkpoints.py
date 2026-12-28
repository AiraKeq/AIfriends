"""裁剪并瘦身 LangGraph 检查点库 checkpoints.sqlite3。

清理已删除好友残留的孤儿会话，并将现存会话仅保留最近 N 份快照，最后按需执行 VACUUM 回收磁盘空间。

用法：
  python manage.py compact_checkpoints --dry-run
  python manage.py compact_checkpoints --keep-last 5
"""
from django.core.management.base import BaseCommand, CommandError

from web.models.friend import Friend
from web.views.friend.message.chat.graph import compact_checkpoints


class Command(BaseCommand):
    help = '清理孤儿会话并裁剪旧检查点快照以瘦身 checkpoints.sqlite3'

    def add_arguments(self, parser):
        parser.add_argument(
            '--keep-last',
            type=int,
            default=5,
            help='每个会话保留最近 N 份检查点快照（默认 5）',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='仅统计可裁剪条目数量，不修改数据库',
        )
        parser.add_argument(
            '--no-vacuum',
            action='store_true',
            help='跳过 VACUUM 空间压缩（仅删除旧行并执行 WAL checkpoint）',
        )
        parser.add_argument(
            '--keep-orphans',
            action='store_true',
            help='不清理已删除好友对应的 friend-* 孤儿会话',
        )

    def handle(self, *args, **options):
        keep_last = options['keep_last']
        if keep_last < 1:
            raise CommandError('--keep-last 必须 >= 1')

        valid_friend_ids = None
        if not options['keep_orphans']:
            valid_friend_ids = set(Friend.objects.values_list('id', flat=True))

        result = compact_checkpoints(
            keep_last=keep_last,
            valid_friend_ids=valid_friend_ids,
            vacuum=not options['no_vacuum'],
            dry_run=options['dry_run'],
        )
        if not result['exists']:
            self.stdout.write(self.style.WARNING(f'未找到检查点库：{result["db_path"]}'))
            return

        before_mb = result['size_before'] / (1024 * 1024)
        after_mb = result['size_after'] / (1024 * 1024)
        prefix = '[演练] ' if result['dry_run'] else ''
        msg = (
            f'{prefix}检查点库清理完成：扫描会话 {result["threads_scanned"]} 个，'
            f'孤儿会话 {result["orphan_threads"]} 个，'
            f'删除检查点 {result["deleted_checkpoints"]} 条 / writes {result["deleted_writes"]} 条；'
            f'体积 {before_mb:.2f} MB -> {after_mb:.2f} MB'
        )
        if result['vacuum_skipped']:
            msg += '（当前存在并发写入锁，已跳过 VACUUM）'
        self.stdout.write(self.style.SUCCESS(msg))
