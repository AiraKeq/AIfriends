import secrets
import string
from datetime import timedelta

from django.db import models
from django.utils.timezone import localtime, now

from web.models.friend import Friend
from web.models.user import UserProfile

_CODE_ALPHABET = string.ascii_uppercase + string.digits


class QQBindCode(models.Model):
    """一次性 QQ 绑定验证码，由用户在网站个人资料页生成。"""

    user_profile = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='qq_bind_codes',
    )
    code = models.CharField(max_length=16, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    create_time = models.DateTimeField(default=now)

    class Meta:
        ordering = ['-create_time']

    def is_valid(self) -> bool:
        return self.used_at is None and self.expires_at > now()

    @classmethod
    def generate_for_user(cls, user_profile: UserProfile, ttl_minutes: int = 10):
        """作废该用户此前未使用的绑定码，并生成一条新的 8 位一次性绑定码。"""
        current_time = now()
        cls.objects.filter(
            user_profile=user_profile,
            used_at__isnull=True,
        ).update(used_at=current_time)

        for _ in range(10):
            code = ''.join(secrets.choice(_CODE_ALPHABET) for _ in range(8))
            if not cls.objects.filter(code=code).exists():
                return cls.objects.create(
                    user_profile=user_profile,
                    code=code,
                    expires_at=current_time + timedelta(minutes=ttl_minutes),
                    create_time=current_time,
                )
        raise RuntimeError('生成绑定码失败，请重试')

    def __str__(self):
        return f'{self.user_profile.user.username} - {self.code}'


class QQBinding(models.Model):
    """QQ 号与 AIFriends 用户账号的绑定及审批状态。"""

    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'
    STATUS_REVOKED = 'revoked'

    STATUS_CHOICES = [
        (STATUS_PENDING, '待审核'),
        (STATUS_APPROVED, '已通过'),
        (STATUS_REJECTED, '已拒绝'),
        (STATUS_REVOKED, '已停用'),
    ]

    VERIFY_CODE = 'code'
    VERIFY_PASSWORD = 'password'
    VERIFY_CHOICES = [
        (VERIFY_CODE, '绑定码校验'),
        (VERIFY_PASSWORD, '密码校验'),
    ]

    qq_id = models.CharField(max_length=32, unique=True)
    user_profile = models.OneToOneField(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='qq_binding',
    )
    status = models.CharField(
        max_length=16,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
    )
    verify_method = models.CharField(
        max_length=16,
        choices=VERIFY_CHOICES,
        default=VERIFY_CODE,
    )
    active_friend = models.ForeignKey(
        Friend,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='qq_bindings',
    )
    tts_enabled = models.BooleanField(default=False)
    review_note = models.CharField(max_length=255, blank=True, default='')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    create_time = models.DateTimeField(default=now)
    update_time = models.DateTimeField(default=now)

    class Meta:
        ordering = ['-update_time']

    def __str__(self):
        return (
            f'QQ:{self.qq_id} -> {self.user_profile.user.username} '
            f'({self.get_status_display()}) [{localtime(self.update_time).strftime("%Y-%m-%d %H:%M")}]'
        )
