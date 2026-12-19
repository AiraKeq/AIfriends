"""单worker按IP、用户和入口限流；cache读改写由进程锁保护。"""
import hashlib
import ipaddress
import threading
import time
from django.conf import settings
from django.core.cache import cache
from rest_framework.throttling import BaseThrottle, SimpleRateThrottle

_LOCK = threading.Lock()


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
        if path in ('/api/auth/login/', '/api/user/account/login/'):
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
        elif (path.startswith('/api/friend/message/chat/') and not path.endswith('/cancel/')) or path == '/api/bot/chat/' or (
            path.startswith('/api/conversations/') and request.method == 'POST'
        ) or path == '/api/bot/chat/resume/':
            scopes += [('chat_ip', ip), ('chat_user', user or ip)]
        elif '/asr/' in path or '/voice/custom/' in path:
            scopes += [('voice_ip', ip), ('voice_user', user or ip)]
        elif path.startswith('/api/knowledge/documents/') and request.method == 'POST':
            scopes += [('upload_ip', ip), ('upload_user', user or ip)]
        self.wait_seconds = 0
        now = time.time()
        with _LOCK:
            histories = []
            for scope, identity in scopes:
                count, duration = SimpleRateThrottle.parse_rate(None, settings.API_THROTTLE_RATES[scope])
                key = 'api-limit:' + scope + ':' + hashlib.sha256(identity.encode()).hexdigest()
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
