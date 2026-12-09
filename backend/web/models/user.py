import uuid

from django.contrib.auth.models import User
from django.db import models
from django.utils.timezone import now, localtime


def photo_path(instance, filename):
    ext = filename.split('.')[-1]
    filename = f'{uuid.uuid4().hex[:10]}.{ext}'
    return f'user/photos/{instance.user_id}_{filename}'


def space_background_path(instance, filename):
    ext = filename.split('.')[-1]
    filename = f'{uuid.uuid4().hex[:10]}.{ext}'
    return f'user/backgrounds/{instance.user_id}_{filename}'


def page_background_path(instance, filename):
    ext = filename.split('.')[-1]
    filename = f'{uuid.uuid4().hex[:10]}.{ext}'
    return f'user/page_backgrounds/{instance.user_profile.user_id}_{filename}'


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    photo = models.ImageField(default='user/photos/default.png', upload_to=photo_path)
    space_background = models.ImageField(null=True, blank=True, upload_to=space_background_path)
    space_bg_mode = models.CharField(max_length=16, default='cover')
    space_bg_pos_y = models.PositiveSmallIntegerField(default=50)
    space_bg_opacity = models.PositiveSmallIntegerField(default=30)
    profile = models.TextField(default='谢谢你的关注',max_length=500)
    qq_email = models.EmailField(max_length=254, blank=True, default='')
    show_following = models.BooleanField(default=True)
    show_followers = models.BooleanField(default=True)
    is_guest = models.BooleanField(default=False, db_index=True)
    create_time = models.DateTimeField(default=now)
    update_time = models.DateTimeField(default=now)

    def __str__(self):
        return f'{self.user.username} - {localtime(self.create_time).strftime('%Y-%m-%d %H:%M:%S')}'


class UserBackground(models.Model):
    """用户自定义网页背景：支持全局背景（page_key='global'）与各界面独立背景。"""

    SCOPE_GLOBAL = 'global'

    user_profile = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='page_backgrounds',
    )
    page_key = models.CharField(max_length=64)
    image = models.ImageField(upload_to=page_background_path)
    pos_y = models.PositiveSmallIntegerField(default=50)
    opacity = models.PositiveSmallIntegerField(default=30)
    update_time = models.DateTimeField(default=now)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user_profile', 'page_key'],
                name='unique_user_page_background',
            ),
        ]
        ordering = ['page_key']

    def __str__(self):
        return f'{self.user_profile.user.username} [{self.page_key}]'


class EmailVerificationCode(models.Model):
    """QQ 邮箱验证码（用于绑定 QQ 邮箱、修改密码等安全验证）。"""

    PURPOSE_BIND_EMAIL = 'bind_email'
    PURPOSE_CHANGE_PASSWORD = 'change_password'
    PURPOSE_RESET_PASSWORD = 'reset_password'
    PURPOSE_CHOICES = [
        (PURPOSE_BIND_EMAIL, '关联 QQ 邮箱'),
        (PURPOSE_CHANGE_PASSWORD, '修改密码'),
        (PURPOSE_RESET_PASSWORD, '忘记密码重置'),
    ]

    user_profile = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='email_verification_codes',
    )
    email = models.EmailField(max_length=254)
    purpose = models.CharField(max_length=32, choices=PURPOSE_CHOICES)
    code = models.CharField(max_length=6)
    attempts = models.PositiveSmallIntegerField(default=0)
    is_used = models.BooleanField(default=False)
    expires_at = models.DateTimeField()
    create_time = models.DateTimeField(default=now)

    class Meta:
        ordering = ['-create_time', '-id']

    def __str__(self):
        return f'{self.user_profile.user.username} [{self.purpose}] -> {self.email}'
