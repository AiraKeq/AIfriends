"""按 IP、用户和入口执行滑动窗口限流；启用 Redis 时采用 Lua + ZSET 原子多维度限流，未配置时自动降级到单机 cache。"""
import hashlib
import ipaddress
import logging
import threading
import time
import uuid

from django.conf import settings
from django.core.cache import cache
from rest_framework.throttling import BaseThrottle, SimpleRateThrottle

from web.redis_client import get_redis_client, get_redis_error_types, redis_key

logger = logging.getLogger(__name__)
_LOCK = threading.Lock()

# KEYS: 各维度限流 ZSET key
# ARGV: [now_ms, unique_member, limit_1, window_ms_1, limit_2, window_ms_2, ...]
# 所有维度均通过后才统一 ZADD，避免任一维度拒绝对其他维度造成误扣配额。
_SLIDING_WINDOW_LUA = """
local now_ms = tonumber(ARGV[1])
local member = ARGV[2]
local max_wait_ms = 0

for i = 1, #KEYS do
    local limit = tonumber(ARGV[2 * i + 1])
    local window_ms = tonumber(ARGV[2 * i + 2])
    local cutoff = now_ms - window_ms
    redis.call('ZREMRANGEBYSCORE', KEYS[i], '-inf', cutoff)
    local current = tonumber(redis.call('ZCARD', KEYS[i])) or 0
    if current >= limit then
        local oldest = redis.call('ZRANGE', KEYS[i], 0, 0, 'WITHSCORES')
        local wait_ms = window_ms
        if oldest and oldest[2] then
            wait_ms = (tonumber(oldest[2]) + window_ms) - now_ms
        end
        if wait_ms <= 0 then
            wait_ms = 1
        end
        if wait_ms > max_wait_ms then
            max_wait_ms = wait_ms
        end
    end
end

if max_wait_ms > 0 then
    return {0, max_wait_ms}
end

for i = 1, #KEYS do
    local window_ms = tonumber(ARGV[2 * i + 2])
    redis.call('ZADD', KEYS[i], now_ms, member)
    redis.call('PEXPIRE', KEYS[i], window_ms)
end

return {1, 0}
"""


def client_ip(request):
    remote = request.META.get('REMOTE_ADDR', '')
    if remote in getattr(settings, 'TRUSTED_PROXY_IPS', ()):
        try:
            return str(ipaddress.ip_address(request.META.get('HTTP_X_REAL_IP', '')))
        except ValueError:
            pass
    return remote or 'unknown'


class EndpointThrottle(BaseThrottle):
    def allow_request(self, request, view):
        if not getattr(settings, 'API_THROTTLE_ENABLED', True):
            return True
        path = request.path
        user = str(request.user.pk) if request.user and request.user.is_authenticated else None
        ip = client_ip(request)
        scopes = [('user' if user else 'anon', user or ip)]
        if path == '/api/user/account/login/':
            data = request.data if isinstance(request.data, dict) else {}
            account = str(data.get('username') or '').strip().casefold()
            scopes += [('login_ip', ip), ('login_account', hashlib.sha256(account.encode()).hexdigest())]
        elif path == '/api/user/account/register/':
            scopes += [('register_ip', ip)]
        elif path.endswith('/captcha/'):
            scopes += [('captcha_ip', ip)]
        elif path == '/api/demo/start/':
            scopes += [('demo_start_ip', ip)]
        elif path in ('/api/user/follow/list/', '/api/create/character/get_list/'):
            scopes += [('lookup_ip', ip)] + ([('lookup_user', user)] if user else [])
        elif path == '/api/message/history/':
            scopes += [('dm_lookup_ip', ip)] + ([('dm_lookup_user', user)] if user else [])
        elif path == '/api/user/qq_binding/code/':
            scopes += [('bind_code_ip', ip)] + ([('bind_code_user', user)] if user else [])
        elif (path.startswith('/api/friend/message/chat/') and not path.endswith('/cancel/')) or path in (
            '/api/bot/chat/',
            '/api/bot/chat/resume/',
        ):
            scopes += [('chat_ip', ip), ('chat_user', user or ip)]
        elif '/asr/' in path or '/voice/custom/' in path:
            scopes += [('voice_ip', ip), ('voice_user', user or ip)]
        elif path.startswith('/api/knowledge/documents/') and request.method == 'POST':
            scopes += [('upload_ip', ip), ('upload_user', user or ip)]
        self.wait_seconds = 0
        now = time.time()
        parsed_scopes = []
        for scope, identity in scopes:
            count, duration = SimpleRateThrottle.parse_rate(None, settings.API_THROTTLE_RATES[scope])
            base_key = 'api-limit:' + scope + ':' + hashlib.sha256(identity.encode()).hexdigest()
            parsed_scopes.append((base_key, count, duration))

        client = get_redis_client()
        if client is not None and parsed_scopes:
            try:
                now_ms = int(now * 1000)
                member = f'{now_ms}:{uuid.uuid4().hex[:12]}'
                keys = [redis_key(base_key) for base_key, _, _ in parsed_scopes]
                argv = [now_ms, member]
                for _, count, duration in parsed_scopes:
                    argv.extend([int(count), max(1, int(duration * 1000))])
                result = client.eval(_SLIDING_WINDOW_LUA, len(keys), *keys, *argv)
                allowed = int(result[0]) if result else 1
                wait_ms = int(result[1]) if result and len(result) > 1 else 0
                if not allowed:
                    self.wait_seconds = max(0.001, wait_ms / 1000.0)
                    return False
                return True
            except get_redis_error_types() as exc:
                logger.warning('Redis 限流执行异常，降级到本地 cache: %s', exc)

        with _LOCK:
            histories = []
            for key, count, duration in parsed_scopes:
                history = [t for t in cache.get(key, []) if t > now - duration]
                if len(history) >= count:
                    self.wait_seconds = max(self.wait_seconds, duration - (now - history[-1]))
                histories.append((key, history, duration))
            if self.wait_seconds:
                return False
            for key, history, duration in histories:
                cache.set(key, [now, *history], timeout=duration)
        return True

    def wait(self):
        return self.wait_seconds
