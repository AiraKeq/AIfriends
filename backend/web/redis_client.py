"""统一的 Redis 客户端入口与零依赖降级辅助工具。

未配置 REDIS_URL 或未安装 redis 包时统一返回 None，所有业务模块自动回退到本地内存/文件实现。
"""
from __future__ import annotations

import logging
import os
import threading

from django.conf import settings

logger = logging.getLogger(__name__)

_CLIENT_LOCK = threading.Lock()
_CLIENT_CACHE: dict[str, object] = {
    'url': '',
    'client': None,
}

try:
    import redis as _redis_pkg
    from redis.exceptions import RedisError as _RedisError
except ImportError:  # pragma: no cover - 无 redis 依赖时无缝降级
    _redis_pkg = None
    _RedisError = OSError


def redis_url() -> str:
    """获取当前生效的 REDIS_URL（优先读 Django settings，便于测试动态覆写）。"""
    return str(getattr(settings, 'REDIS_URL', '') or '').strip()


def redis_key(suffix: str) -> str:
    """拼接带全局前缀的 Redis 键名，避免同实例多环境键冲突。"""
    prefix = str(getattr(settings, 'REDIS_KEY_PREFIX', 'aifriends') or 'aifriends').strip() or 'aifriends'
    clean = str(suffix or '').lstrip(':')
    return f'{prefix}:{clean}'


def get_redis_error_types() -> tuple[type[BaseException], ...]:
    """返回需要捕获降级的 Redis/网络异常类型元组，避免裸 except。"""
    if _RedisError is OSError:
        return (OSError,)
    return (_RedisError, OSError)


def clear_redis_client_cache() -> None:
    """清空进程内 Redis 客户端连接池缓存（供测试隔离或重载使用）。"""
    with _CLIENT_LOCK:
        old = _CLIENT_CACHE.get('client')
        _CLIENT_CACHE['url'] = ''
        _CLIENT_CACHE['client'] = None
        if old is not None and hasattr(old, 'close'):
            try:
                old.close()
            except OSError:
                pass


def get_redis_client():
    """获取带短超时保护的 Redis 客户端；未启用或不可用时返回 None。"""
    url = redis_url()
    if not url or _redis_pkg is None:
        return None
    with _CLIENT_LOCK:
        if _CLIENT_CACHE.get('url') == url and _CLIENT_CACHE.get('client') is not None:
            return _CLIENT_CACHE['client']
        try:
            client = _redis_pkg.Redis.from_url(
                url,
                decode_responses=True,
                socket_connect_timeout=float(os.getenv('REDIS_CONNECT_TIMEOUT', '2.0')),
                socket_timeout=float(os.getenv('REDIS_SOCKET_TIMEOUT', '3.0')),
                health_check_interval=30,
            )
        except Exception as exc:
            logger.warning('初始化 Redis 客户端失败，已降级为本地内存：%s', exc)
            return None
        _CLIENT_CACHE['url'] = url
        _CLIENT_CACHE['client'] = client
        return client
