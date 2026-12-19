import logging

from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.conf import settings

from web.account_security import blacklist_outstanding_refresh_tokens, is_trivial_weak_password
from web.models.user import UserProfile
from web.views.user.profile.backgrounds import serialize_user_backgrounds
from web.views.utils.cookie import clear_legacy_refresh_cookie

logger = logging.getLogger(__name__)


class LoginViews(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request, *args, **kwargs):
        username = request.data.get("username")
        password = request.data.get("password")
        if not isinstance(username, str) or not isinstance(password, str):
            return Response({'result': '用户名和密码格式不合法'}, status=400)
        username = username.strip()
        if not username or not password:
            return Response({'result': '用户名和密码不能为空'}, status=400)
        if len(username) > 150 or len(password) > 128:
            return Response({'result': '用户名或密码长度不合法'}, status=400)
        try:
            from django.contrib.auth import authenticate
            user = authenticate(username=username, password=password)
            if user:
                if is_trivial_weak_password(user, password):
                    logger.warning('blocked legacy weak-password login (username=%r)', username)
                    blacklist_outstanding_refresh_tokens(user)
                    return Response({
                        'result': '检测到弱密码，该账号已暂不允许登录，请联系管理员重置密码',
                    })
                user_profile = UserProfile.objects.get(user=user)
                refresh = RefreshToken.for_user(user)
                response = Response({
                    'result': 'success',
                    'access': str(refresh.access_token),
                    'user_id': user.id,
                    'username': user.username,
                    'photo': request.build_absolute_uri(user_profile.photo.url),
                    'profile': user_profile.profile,
                    'backgrounds': serialize_user_backgrounds(user_profile, request),
                    'show_following': user_profile.show_following,
                    'show_followers': user_profile.show_followers,
                })
                response.set_cookie(
                    key='refresh_token',
                    value=str(refresh),
                    httponly=True,
                    samesite='Lax',
                    secure=request.is_secure() or getattr(settings, 'COOKIE_SECURE', not settings.DEBUG),
                    max_age=86400 * 7,
                    path='/api/',
                )
                return clear_legacy_refresh_cookie(response)
            return Response({
                'result': '用户名或密码错误',
            })
        except Exception:
            # 这里以前是裸 except，会把「数据库只读」「表缺失」这类致命错误
            # 悄悄吞成一句「系统异常，请稍后重试」，排查时无从下手。
            # 现在把完整 traceback 打进日志，对外返回仍是同一句兜底文案。
            logger.exception('login failed (username=%r)', username)
            return Response({
                'result': '系统异常，请稍后重试'
            })
