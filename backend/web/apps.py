import logging
import sys

from django.apps import AppConfig
from django.db.backends.signals import connection_created

logger = logging.getLogger(__name__)


def _is_serving_argv(argv=None) -> bool:
    """判断命令行参数是否对应真实 Web 服务进程，避免管理命令误伤运行中的后台入库线程。"""
    args = list(sys.argv if argv is None else argv)
    if 'test' in args:
        return False
    prog = (args[0] if args else '').replace('\\', '/').lower()
    if prog.endswith('manage.py'):
        return len(args) > 1 and args[1] == 'runserver'
    return 'gunicorn' in prog or 'uwsgi' in prog or 'daphne' in prog or 'uvicorn' in prog


def configure_sqlite_wal(sender, connection, **kwargs):
    """对磁盘 SQLite 主库连接开启 WAL 模式与 30s 忙等待，缓解聊天/摘要/知识库并发写锁。"""
    if getattr(connection, 'vendor', '') != 'sqlite':
        return
    db_name = str(connection.settings_dict.get('NAME') or '').strip()
    if not db_name or db_name == ':memory:' or db_name.startswith('file::memory:'):
        return
    with connection.cursor() as cursor:
        cursor.execute('PRAGMA journal_mode=WAL;')
        cursor.execute('PRAGMA synchronous=NORMAL;')
        cursor.execute('PRAGMA busy_timeout=30000;')


def recover_runtime_state() -> bool:
    """服务启动后恢复 Redis 中断队列与消费线程；未启用或不可达时回退清理本地残留 pending 文档。"""
    from web.documents.utils.publication import reconcile_stale_pending_documents
    from web.redis_client import get_redis_client, get_redis_error_types

    client = get_redis_client()
    if client is not None:
        try:
            client.ping()
            from web.redis_queue import recover_and_start_kb_queue, recover_and_start_summary_queue

            recover_and_start_kb_queue()
            recover_and_start_summary_queue()
            return True
        except get_redis_error_types() as exc:
            logger.warning('Redis 队列恢复失败，回退清理中断文档: %s', exc)

    reconcile_stale_pending_documents(
        max_age_seconds=0,
        reason='服务重启导致后台入库中断，请删除后重新上传',
    )
    return False


class WebConfig(AppConfig):
    name = 'web'

    def ready(self):
        connection_created.connect(
            configure_sqlite_wal,
            dispatch_uid='web.configure_sqlite_wal',
        )
        if 'unittest' not in sys.modules and 'pytest' not in sys.modules and _is_serving_argv():
            recover_runtime_state()
