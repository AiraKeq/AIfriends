from django.apps import AppConfig
from django.db.backends.signals import connection_created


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


class WebConfig(AppConfig):
    name = 'web'

    def ready(self):
        connection_created.connect(
            configure_sqlite_wal,
            dispatch_uid='web.configure_sqlite_wal',
        )
