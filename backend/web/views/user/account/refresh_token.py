from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken
from web.views.utils.cookie import clear_legacy_refresh_cookie

_ROTATION_GRACE_SECONDS = 120


def _refresh_payload_without_blacklist(token_str):
    """校验签名与过期时间，但不因为旧 token 已拉黑就直接拒绝，供 grace 重放判断。"""
    try:
        unverified = RefreshToken(token_str, verify=False)
        payload = unverified.get_token_backend().decode(token_str, verify=True)
    except Exception:
        return None
    if payload.get(api_settings.TOKEN_TYPE_CLAIM) != 'refresh':
        return None
    return payload


def _grace_key(jti):
    return 'refresh-rotation-grace:' + str(jti)


def _replay_rotated_token(refresh_token):
    payload = _refresh_payload_without_blacklist(refresh_token)
    if not payload or not payload.get(api_settings.JTI_CLAIM):
        return None
    new_refresh = cache.get(_grace_key(payload[api_settings.JTI_CLAIM]))
    if not new_refresh:
        return None
    try:
        token = RefreshToken(new_refresh)
    except TokenError:
        return None
    user_id = token.payload.get(api_settings.USER_ID_CLAIM)
    if user_id:
        user = get_user_model().objects.filter(
            **{api_settings.USER_ID_FIELD: user_id}
        ).first()
        if not user or not api_settings.USER_AUTHENTICATION_RULE(user):
            return None
    return new_refresh, str(token.access_token)


def _refresh_success_response(request, access, refresh_token):
    response = Response({
        'result': 'success',
        'access': access,
    })
    response.set_cookie(
        key='refresh_token',
        value=refresh_token,
        httponly=True,
        samesite='Lax',
        secure=request.is_secure() or getattr(settings, 'COOKIE_SECURE', not settings.DEBUG),
        max_age=int(settings.SIMPLE_JWT['REFRESH_TOKEN_LIFETIME'].total_seconds()),
        path='/api/',
    )
    return clear_legacy_refresh_cookie(response)


class RefreshTokenViews(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        refresh_token = request.COOKIES.get('refresh_token')
        if not refresh_token:
            return Response({
                'result': 'refresh token不存在'
            }, status=status.HTTP_401_UNAUTHORIZED)

        # 沿用 SimpleJWT 的轮换和黑名单设置，不仅手动修改 jti。
        serializer = TokenRefreshSerializer(data={'refresh': refresh_token})
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError:
            replay = _replay_rotated_token(refresh_token)
            if replay is not None:
                new_refresh, access = replay
                return _refresh_success_response(request, access, new_refresh)
            return Response({
                'result': 'refresh token无效或已过期'
            }, status=status.HTTP_401_UNAUTHORIZED)

        data = serializer.validated_data
        new_refresh = data.get('refresh', refresh_token)
        if new_refresh != refresh_token:
            payload = _refresh_payload_without_blacklist(refresh_token)
            if payload and payload.get(api_settings.JTI_CLAIM):
                cache.set(_grace_key(payload[api_settings.JTI_CLAIM]), new_refresh, timeout=_ROTATION_GRACE_SECONDS)
        return _refresh_success_response(request, data['access'], new_refresh)
