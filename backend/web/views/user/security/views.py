import hashlib
import logging
import re
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.utils.timezone import now
from rest_framework import status as http_status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from web.models.user import EmailVerificationCode, UserProfile
from web.redis_client import get_redis_client, get_redis_error_types, redis_key
from web.views.utils.cookie import clear_legacy_refresh_cookie

logger = logging.getLogger(__name__)

_QQ_EMAIL_RE = re.compile(r'^[A-Za-z0-9._%+-]+@(?:qq\.com|vip\.qq\.com|foxmail\.com)$', re.IGNORECASE)
_CODE_TTL_MINUTES = 10
_SEND_COOLDOWN_SECONDS = 60
_MAX_ATTEMPTS = 5


def _email_cooldown_key(purpose: str, user_profile_id: int) -> str:
    return redis_key(f'email_cd:{purpose}:{int(user_profile_id)}')


def _email_attempts_key(record_id: int) -> str:
    return redis_key(f'email_attempts:{int(record_id)}')


def _check_email_cooldown_redis(purpose: str, user_profile_id: int) -> int:
    client = get_redis_client()
    if client is None:
        return 0
    try:
        ttl = int(client.ttl(_email_cooldown_key(purpose, user_profile_id)))
        return ttl if ttl > 0 else 0
    except get_redis_error_types() as exc:
        logger.warning('Redis 邮箱冷却检查异常，降级为数据库检查: %s', exc)
        return 0


def _set_email_cooldown_redis(purpose: str, user_profile_id: int, seconds: int) -> None:
    client = get_redis_client()
    if client is None:
        return
    try:
        client.setex(_email_cooldown_key(purpose, user_profile_id), max(1, int(seconds)), '1')
    except get_redis_error_types() as exc:
        logger.warning('Redis 邮箱冷却写入异常: %s', exc)


def _get_email_fail_attempts_redis(record_id: int) -> int:
    client = get_redis_client()
    if client is None:
        return 0
    try:
        raw = client.get(_email_attempts_key(record_id))
        if raw is None:
            return 0
        return int(raw.decode('utf-8') if isinstance(raw, bytes) else raw)
    except (ValueError, TypeError, *get_redis_error_types()) as exc:
        logger.warning('Redis 邮箱错误计数读取异常: %s', exc)
        return 0


def _incr_email_fail_attempts_redis(record_id: int, ttl_seconds: int) -> int:
    client = get_redis_client()
    if client is None:
        return 0
    key = _email_attempts_key(record_id)
    try:
        count = int(client.incr(key))
        if count == 1:
            client.expire(key, max(1, int(ttl_seconds)))
        return count
    except get_redis_error_types() as exc:
        logger.warning('Redis 邮箱错误计数自增异常: %s', exc)
        return 0


def _clear_email_fail_attempts_redis(record_id: int) -> None:
    client = get_redis_client()
    if client is None:
        return
    try:
        client.delete(_email_attempts_key(record_id))
    except get_redis_error_types() as exc:
        logger.warning('Redis 邮箱错误计数清理异常: %s', exc)


def _normalize_email(raw: str) -> str:
    return (raw or '').strip().lower()


def _is_valid_qq_email(email: str) -> bool:
    return bool(email and len(email) <= 254 and _QQ_EMAIL_RE.fullmatch(email))


def _mask_email(email: str) -> str:
    if not email or '@' not in email:
        return ''
    local, domain = email.split('@', 1)
    if len(local) <= 2:
        masked_local = local[0] + '*' * max(1, len(local) - 1)
    elif len(local) <= 5:
        masked_local = local[:1] + '***' + local[-1:]
    else:
        masked_local = local[:3] + '***' + local[-2:]
    return f'{masked_local}@{domain}'


def _smtp_configured() -> bool:
    return bool(getattr(settings, 'EMAIL_HOST_USER', '') and getattr(settings, 'EMAIL_HOST_PASSWORD', ''))


def _send_verification_email(target_email: str, code: str, purpose_label: str) -> tuple[bool, bool, str]:
    """发送 QQ 邮箱验证码。返回 (ok, is_dev_fallback, error_msg)。"""
    subject = f'【AIFriends】{purpose_label}验证码'
    body = (
        f'您好，您正在进行「{purpose_label}」操作。\n\n'
        f'您的邮箱验证码为：{code}\n'
        f'验证码有效期为 {_CODE_TTL_MINUTES} 分钟，请勿泄露给他人。'
    )

    if _smtp_configured():
        try:
            send_mail(
                subject=subject,
                message=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[target_email],
                fail_silently=False,
            )
            return True, False, ''
        except Exception:
            logger.exception('failed to send verification email to %s', target_email)
            return False, False, '验证码邮件发送失败，请稍后重试或检查 SMTP 配置'

    if settings.DEBUG:
        logger.warning('[DEV EMAIL] purpose=%s to=%s code=%s', purpose_label, target_email, code)
        return True, True, ''

    return False, False, '邮件服务未配置，请联系管理员配置 QQ 邮箱 SMTP 授权码'


def _verify_and_consume_code(user_profile: UserProfile, email: str, purpose: str, code: str) -> str | None:
    """校验并消费验证码；通过返回 None，失败返回中文提示。"""
    clean_code = (code or '').strip()
    if not clean_code or not clean_code.isdigit() or len(clean_code) != 6:
        return '请输入 6 位数字验证码'

    record = EmailVerificationCode.objects.filter(
        user_profile=user_profile,
        email=email,
        purpose=purpose,
        is_used=False,
    ).order_by('-create_time', '-id').first()

    if not record:
        return '请先获取邮箱验证码'

    if record.expires_at < now():
        record.is_used = True
        record.save(update_fields=['is_used'])
        return '验证码已过期，请重新发送'

    if record.attempts >= _MAX_ATTEMPTS or _get_email_fail_attempts_redis(record.pk) >= _MAX_ATTEMPTS:
        if record.attempts < _MAX_ATTEMPTS:
            record.attempts = _MAX_ATTEMPTS
        record.is_used = True
        record.save(update_fields=['attempts', 'is_used'])
        return '验证码错误次数过多，请重新获取'

    if record.code != clean_code:
        ttl_remaining = max(60, int((record.expires_at - now()).total_seconds()))
        redis_attempts = _incr_email_fail_attempts_redis(record.pk, ttl_remaining)
        record.attempts = max(record.attempts + 1, redis_attempts)
        update_fields = ['attempts']
        if record.attempts >= _MAX_ATTEMPTS:
            record.is_used = True
            update_fields.append('is_used')
        record.save(update_fields=update_fields)
        return '验证码不正确'

    _clear_email_fail_attempts_redis(record.pk)
    record.is_used = True
    record.save(update_fields=['is_used'])
    return None


class AccountSecurityStatusView(APIView):
    """查询当前账号的关联 QQ 邮箱与安全配置状态。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
        qq_email = _normalize_email(user_profile.qq_email or request.user.email)
        return Response({
            'result': 'success',
            'username': request.user.username,
            'qq_email': qq_email,
            'masked_qq_email': _mask_email(qq_email),
            'has_qq_email': bool(qq_email),
            'smtp_configured': _smtp_configured(),
        })


class SendEmailVerificationCodeView(APIView):
    """发送 QQ 邮箱验证码（用于关联 QQ 邮箱或修改密码前验证）。"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
        purpose = (request.data.get('purpose') or '').strip()

        if purpose == EmailVerificationCode.PURPOSE_BIND_EMAIL:
            target_email = _normalize_email(request.data.get('email'))
            if _normalize_email(user_profile.qq_email):
                current_password = (request.data.get('current_password') or '').strip()
                if not current_password or not request.user.check_password(current_password):
                    return Response(
                        {'result': '更换绑定邮箱需先正确输入当前登录密码'},
                        status=http_status.HTTP_400_BAD_REQUEST,
                    )
            if not _is_valid_qq_email(target_email):
                return Response(
                    {'result': '请输入有效的 QQ 邮箱地址（如 123456@qq.com）'},
                    status=http_status.HTTP_400_BAD_REQUEST,
                )
            if target_email == _normalize_email(user_profile.qq_email):
                return Response(
                    {'result': '该 QQ 邮箱已与当前账号关联'},
                    status=http_status.HTTP_400_BAD_REQUEST,
                )
            if UserProfile.objects.filter(qq_email=target_email).exclude(pk=user_profile.pk).exists():
                return Response(
                    {'result': '该 QQ 邮箱已被其他账号关联'},
                    status=http_status.HTTP_400_BAD_REQUEST,
                )
            purpose_label = '关联 QQ 邮箱'
        elif purpose == EmailVerificationCode.PURPOSE_CHANGE_PASSWORD:
            target_email = _normalize_email(user_profile.qq_email or request.user.email)
            if not _is_valid_qq_email(target_email):
                return Response(
                    {'result': '请先在「账号关联」中绑定 QQ 邮箱后再修改密码'},
                    status=http_status.HTTP_400_BAD_REQUEST,
                )
            purpose_label = '修改密码验证'
        else:
            return Response(
                {'result': '无效的验证码用途'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        ts = now()
        redis_wait = _check_email_cooldown_redis(purpose, user_profile.pk)
        if redis_wait > 0:
            return Response(
                {'result': f'发送过于频繁，请 {redis_wait} 秒后再试'},
                status=http_status.HTTP_429_TOO_MANY_REQUESTS,
            )
        recent = EmailVerificationCode.objects.filter(
            user_profile=user_profile,
            purpose=purpose,
            is_used=False,
            create_time__gt=ts - timedelta(seconds=_SEND_COOLDOWN_SECONDS),
        ).order_by('-create_time').first()
        if recent:
            wait_sec = max(1, int(_SEND_COOLDOWN_SECONDS - (ts - recent.create_time).total_seconds()))
            _set_email_cooldown_redis(purpose, user_profile.pk, wait_sec)
            return Response(
                {'result': f'发送过于频繁，请 {wait_sec} 秒后再试'},
                status=http_status.HTTP_429_TOO_MANY_REQUESTS,
            )

        # 将此前同用途未使用的旧验证码置失效，防止旧码混用
        EmailVerificationCode.objects.filter(
            user_profile=user_profile,
            purpose=purpose,
            is_used=False,
        ).update(is_used=True)

        code = f'{secrets.randbelow(1000000):06d}'
        EmailVerificationCode.objects.create(
            user_profile=user_profile,
            email=target_email,
            purpose=purpose,
            code=code,
            expires_at=ts + timedelta(minutes=_CODE_TTL_MINUTES),
            create_time=ts,
        )

        ok, is_dev_fallback, err_msg = _send_verification_email(target_email, code, purpose_label)
        if not ok:
            EmailVerificationCode.objects.filter(
                user_profile=user_profile,
                purpose=purpose,
                code=code,
                is_used=False,
            ).update(is_used=True)
            return Response({'result': err_msg}, status=http_status.HTTP_500_INTERNAL_SERVER_ERROR)

        _set_email_cooldown_redis(purpose, user_profile.pk, _SEND_COOLDOWN_SECONDS)
        payload = {
            'result': 'success',
            'masked_email': _mask_email(target_email),
            'cooldown': _SEND_COOLDOWN_SECONDS,
        }
        if is_dev_fallback:
            payload['dev_code'] = code
        return Response(payload)


class BindQQEmailView(APIView):
    """校验验证码并关联 / 换绑 QQ 邮箱（换绑时需同时验证当前登录密码）。"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
        qq_email = _normalize_email(request.data.get('qq_email'))
        code = request.data.get('code') or ''

        if _normalize_email(user_profile.qq_email):
            current_password = (request.data.get('current_password') or '').strip()
            if not current_password or not request.user.check_password(current_password):
                return Response(
                    {'result': '更换绑定邮箱需先正确输入当前登录密码'},
                    status=http_status.HTTP_400_BAD_REQUEST,
                )

        if not _is_valid_qq_email(qq_email):
            return Response(
                {'result': '请输入有效的 QQ 邮箱地址（如 123456@qq.com）'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        if UserProfile.objects.filter(qq_email=qq_email).exclude(pk=user_profile.pk).exists():
            return Response(
                {'result': '该 QQ 邮箱已被其他账号关联'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        err = _verify_and_consume_code(
            user_profile,
            qq_email,
            EmailVerificationCode.PURPOSE_BIND_EMAIL,
            code,
        )
        if err:
            return Response({'result': err}, status=http_status.HTTP_400_BAD_REQUEST)

        user_profile.qq_email = qq_email
        user_profile.update_time = now()
        user_profile.save(update_fields=['qq_email', 'update_time'])

        request.user.email = qq_email
        request.user.save(update_fields=['email'])

        return Response({
            'result': 'success',
            'qq_email': qq_email,
            'masked_qq_email': _mask_email(qq_email),
            'has_qq_email': True,
        })


class ChangePasswordView(APIView):
    """通过已关联 QQ 邮箱验证码验证后修改登录密码，并吊销旧 Refresh Token。"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
        qq_email = _normalize_email(user_profile.qq_email or request.user.email)
        if not _is_valid_qq_email(qq_email):
            return Response(
                {'result': '请先在「账号关联」中绑定 QQ 邮箱后再修改密码'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        code = request.data.get('code') or ''
        new_password = (request.data.get('new_password') or '').strip()
        confirm_password = (request.data.get('confirm_password') or '').strip()

        if not new_password:
            return Response({'result': '新密码不能为空'}, status=http_status.HTTP_400_BAD_REQUEST)
        if new_password != confirm_password:
            return Response({'result': '两次输入的新密码不一致'}, status=http_status.HTTP_400_BAD_REQUEST)
        if request.user.check_password(new_password):
            return Response({'result': '新密码不能与当前密码相同'}, status=http_status.HTTP_400_BAD_REQUEST)

        try:
            validate_password(new_password, user=request.user)
        except ValidationError as exc:
            return Response(
                {'result': exc.messages[0] if exc.messages else '新密码不符合安全要求'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        err = _verify_and_consume_code(
            user_profile,
            qq_email,
            EmailVerificationCode.PURPOSE_CHANGE_PASSWORD,
            code,
        )
        if err:
            return Response({'result': err}, status=http_status.HTTP_400_BAD_REQUEST)

        request.user.set_password(new_password)
        request.user.save(update_fields=['password'])

        # 吊销该用户所有已签发的 Refresh Token，防止旧会话继续刷新
        for token in OutstandingToken.objects.filter(user=request.user):
            BlacklistedToken.objects.get_or_create(token=token)

        response = Response({
            'result': 'success',
            'relogin_required': True,
        })
        response.delete_cookie('refresh_token', path='/api/', samesite='Lax')
        return clear_legacy_refresh_cookie(response)


class SendResetPasswordCodeView(APIView):
    """未登录忘记密码：向已关联的 QQ 邮箱发送重置密码验证码（防账号枚举，响应与限频保持一致）。"""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        qq_email = _normalize_email(request.data.get('qq_email'))
        if not _is_valid_qq_email(qq_email):
            return Response(
                {'result': '请输入有效的 QQ 邮箱地址（如 123456@qq.com）'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        ts = now()
        cd_key = f'forgot_pwd_cd:{hashlib.sha256(qq_email.encode("utf-8")).hexdigest()[:24]}'
        expires_ts = cache.get(cd_key)
        if expires_ts and expires_ts > ts.timestamp():
            wait_sec = max(1, int(expires_ts - ts.timestamp()))
            return Response(
                {'result': f'发送过于频繁，请 {wait_sec} 秒后再试'},
                status=http_status.HTTP_429_TOO_MANY_REQUESTS,
            )

        user_profile = (
            UserProfile.objects.filter(qq_email=qq_email)
            .select_related('user')
            .first()
        )
        if user_profile and user_profile.user.is_active:
            recent = EmailVerificationCode.objects.filter(
                user_profile=user_profile,
                purpose=EmailVerificationCode.PURPOSE_RESET_PASSWORD,
                is_used=False,
                create_time__gt=ts - timedelta(seconds=_SEND_COOLDOWN_SECONDS),
            ).order_by('-create_time').first()
            if recent:
                wait_sec = max(1, int(_SEND_COOLDOWN_SECONDS - (ts - recent.create_time).total_seconds()))
                cache.set(cd_key, ts.timestamp() + wait_sec, timeout=wait_sec)
                return Response(
                    {'result': f'发送过于频繁，请 {wait_sec} 秒后再试'},
                    status=http_status.HTTP_429_TOO_MANY_REQUESTS,
                )

            EmailVerificationCode.objects.filter(
                user_profile=user_profile,
                purpose=EmailVerificationCode.PURPOSE_RESET_PASSWORD,
                is_used=False,
            ).update(is_used=True)

            code = f'{secrets.randbelow(1000000):06d}'
            EmailVerificationCode.objects.create(
                user_profile=user_profile,
                email=qq_email,
                purpose=EmailVerificationCode.PURPOSE_RESET_PASSWORD,
                code=code,
                expires_at=ts + timedelta(minutes=_CODE_TTL_MINUTES),
                create_time=ts,
            )

            ok, _is_dev_fallback, err_msg = _send_verification_email(qq_email, code, '找回并重置密码')
            if not ok:
                EmailVerificationCode.objects.filter(
                    user_profile=user_profile,
                    purpose=EmailVerificationCode.PURPOSE_RESET_PASSWORD,
                    code=code,
                    is_used=False,
                ).update(is_used=True)
                logger.warning('forgot_password email delivery failed: %s', err_msg)

        # 不管邮箱是否已绑定账号，均写入一致冷却并统一返回相同 200 结构，杜绝账号存在性探测
        cache.set(cd_key, ts.timestamp() + _SEND_COOLDOWN_SECONDS, timeout=_SEND_COOLDOWN_SECONDS)
        masked = _mask_email(qq_email)
        return Response({
            'result': 'success',
            'message': f'若该 QQ 邮箱已绑定有效账号，验证码已发送至 {masked}，请注意查收',
            'masked_email': masked,
            'cooldown': _SEND_COOLDOWN_SECONDS,
        })


class ResetPasswordByEmailView(APIView):
    """未登录忘记密码：验证 QQ 邮箱验证码后重置登录密码并吊销旧 Refresh Token（统一错误文案防枚举）。"""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        qq_email = _normalize_email(request.data.get('qq_email'))
        code = (request.data.get('code') or '').strip()
        new_password = (request.data.get('new_password') or '').strip()
        confirm_password = (request.data.get('confirm_password') or '').strip()

        if not _is_valid_qq_email(qq_email):
            return Response(
                {'result': '请输入有效的 QQ 邮箱地址（如 123456@qq.com）'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )
        if not code or not code.isdigit() or len(code) != 6:
            return Response(
                {'result': '请输入 6 位数字验证码'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )
        if not new_password:
            return Response({'result': '新密码不能为空'}, status=http_status.HTTP_400_BAD_REQUEST)
        if new_password != confirm_password:
            return Response({'result': '两次输入的新密码不一致'}, status=http_status.HTTP_400_BAD_REQUEST)

        try:
            validate_password(new_password)
        except ValidationError as exc:
            return Response(
                {'result': exc.messages[0] if exc.messages else '新密码不符合安全要求'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        generic_invalid = '邮箱或验证码无效，请核对后重试'
        user_profile = (
            UserProfile.objects.filter(qq_email=qq_email)
            .select_related('user')
            .first()
        )
        if not user_profile or not user_profile.user.is_active:
            return Response({'result': generic_invalid}, status=http_status.HTTP_400_BAD_REQUEST)

        err = _verify_and_consume_code(
            user_profile,
            qq_email,
            EmailVerificationCode.PURPOSE_RESET_PASSWORD,
            code,
        )
        if err:
            return Response({'result': generic_invalid}, status=http_status.HTTP_400_BAD_REQUEST)

        try:
            validate_password(new_password, user=user_profile.user)
        except ValidationError as exc:
            return Response(
                {'result': exc.messages[0] if exc.messages else '新密码不符合安全要求'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        user_profile.user.set_password(new_password)
        user_profile.user.save(update_fields=['password'])

        for token in OutstandingToken.objects.filter(user=user_profile.user):
            BlacklistedToken.objects.get_or_create(token=token)

        response = Response({'result': 'success'})
        response.delete_cookie('refresh_token', path='/api/', samesite='Lax')
        return clear_legacy_refresh_cookie(response)
