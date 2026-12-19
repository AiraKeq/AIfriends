from rest_framework import status
from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from web.models.user import UserProfile
from web.views.user.profile.backgrounds import serialize_user_backgrounds
from web.views.utils.cookie import clear_legacy_refresh_cookie
from django.contrib.auth.models import User
from web.views.user.account.captcha import validate_captcha


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    def post(self, request,):
        try:
            username = str(request.data.get('username') or '').strip()
            password = request.data.get('password') or ''
            if not isinstance(password, str) or len(password) > 128:
                return Response({'result': '密码长度不合法'}, status=400)
            if settings.REGISTRATION_CAPTCHA_REQUIRED and not validate_captcha(request.data.get('challenge_id'), request.data.get('captcha')):
                return Response({'result': '验证码无效或已过期，请刷新后重试'}, status=400)
            if not username or not password:
                return Response({
                    'result':'用户名和密码不能为空'
                })
            if User.objects.filter(username=username).exists():
                return Response({
                    'result':'用户名已存在'
                })
            draft = User(username=username)
            draft._meta.get_field('username').clean(username, draft)
            validate_password(password, user=draft)
            with transaction.atomic():
                user = User.objects.create_user(username=username, password=password)
                user_profile = UserProfile.objects.create(user=user)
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
        except ValidationError as exc:
            return Response({'result': '；'.join(exc.messages)}, status=400)
        except IntegrityError:
            return Response({'result': '用户名已存在'}, status=400)
        except Exception:
            return Response({
                'result':'系统异常，请稍后重试'
            })
