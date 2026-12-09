"""带游客演示作用域隔离的 JWT 认证。"""
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication

GUEST_ALLOWED_PATHS = frozenset({
    '/api/homepage/index/',
    '/api/friend/get_or_create/',
    '/api/friend/memory/',
    '/api/friend/message/chat/',
    '/api/friend/message/chat/resume/',
    '/api/friend/message/chat/cancel/',
    '/api/friend/message/asr/asr/',
    '/api/friend/message/get_history/',
})


def is_guest_user(user) -> bool:
    if not user or not getattr(user, 'is_authenticated', False):
        return False
    profile = getattr(user, 'userprofile', None)
    return bool(profile and getattr(profile, 'is_guest', False))


class ScopedJWTAuthentication(JWTAuthentication):
    """限制游客演示令牌只能访问首页演示与聊天/语音试玩接口。"""

    def authenticate(self, request):
        result = super().authenticate(request)
        if result is None:
            return None
        user, validated_token = result
        is_guest_token = bool(validated_token.get('guest_demo')) if hasattr(validated_token, 'get') else False
        if is_guest_token or is_guest_user(user):
            if request.path not in GUEST_ALLOWED_PATHS:
                raise AuthenticationFailed('游客试玩权限仅限首页演示对话，请登录后使用完整功能')
        return user, validated_token
