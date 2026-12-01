from django.db import models
from django.utils.timezone import now

from web.models.user import UserProfile


class Notification(models.Model):
    """站内通知记录（按接收用户存储，支持个人业务通知与系统公告）。"""

    CATEGORY_SYSTEM = 'system'
    CATEGORY_QQ_BIND = 'qq_bind'

    CATEGORY_CHOICES = [
        (CATEGORY_SYSTEM, '系统公告'),
        (CATEGORY_QQ_BIND, 'QQ 绑定审核'),
    ]

    recipient = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='notifications',
    )
    category = models.CharField(
        max_length=24,
        choices=CATEGORY_CHOICES,
        default=CATEGORY_SYSTEM,
    )
    title = models.CharField(max_length=120)
    content = models.TextField(blank=True, default='')
    link = models.CharField(max_length=255, blank=True, default='')
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    create_time = models.DateTimeField(default=now, db_index=True)

    class Meta:
        ordering = ['-create_time', '-id']

    def __str__(self):
        state = '已读' if self.is_read else '未读'
        return f'[{state}] {self.recipient.user.username} - {self.title}'

    @classmethod
    def notify_user(
        cls,
        user_profile: UserProfile,
        title: str,
        content: str = '',
        category: str = CATEGORY_SYSTEM,
        link: str = '',
    ):
        """为指定用户创建一条未读站内通知。"""
        return cls.objects.create(
            recipient=user_profile,
            category=category,
            title=title[:120],
            content=content,
            link=link[:255],
            create_time=now(),
        )

    @classmethod
    def broadcast(cls, title: str, content: str = '', link: str = '') -> int:
        """向全体用户群发一条系统公告通知，返回创建的通知条数。"""
        current = now()
        profiles = UserProfile.objects.all()
        items = [
            cls(
                recipient=profile,
                category=cls.CATEGORY_SYSTEM,
                title=title[:120],
                content=content,
                link=link[:255],
                create_time=current,
            )
            for profile in profiles
        ]
        if not items:
            return 0
        cls.objects.bulk_create(items, batch_size=500)
        return len(items)


class SystemAnnouncement(models.Model):
    """管理员发布的系统公告；发布后自动向全体用户派发站内通知。"""

    title = models.CharField(max_length=120)
    content = models.TextField(blank=True, default='')
    link = models.CharField(max_length=255, blank=True, default='')
    is_published = models.BooleanField(default=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    create_time = models.DateTimeField(default=now)

    class Meta:
        ordering = ['-create_time', '-id']

    def __str__(self):
        status = '已发送' if self.sent_at else '未发送'
        return f'{self.title} ({status})'

    def publish_to_all_users(self, force: bool = False) -> int:
        """将当前公告派发给所有用户；默认避免重复发送。"""
        if not self.is_published:
            return 0
        if self.sent_at is not None and not force:
            return 0
        count = Notification.broadcast(
            title=self.title,
            content=self.content,
            link=self.link,
        )
        self.sent_at = now()
        self.save(update_fields=['sent_at'])
        return count


def notify_qq_binding_review(binding, status: str | None = None, note: str = ''):
    """根据 QQ 绑定审核结果向绑定用户发送站内通知。"""
    target_status = status or binding.status
    review_note = (note if note != '' else binding.review_note) or ''

    if target_status == 'approved':
        title = 'QQ 绑定审核已通过'
        content = f'你的 QQ（{binding.qq_id}）绑定申请已通过管理员审核，现在可以通过 QQ 私聊与角色对话。'
    elif target_status == 'rejected':
        title = 'QQ 绑定审核未通过'
        content = f'你的 QQ（{binding.qq_id}）绑定申请已被管理员拒绝。'
        if review_note:
            content += f' 原因：{review_note}'
    elif target_status == 'revoked':
        title = 'QQ 绑定已被停用'
        content = f'你的 QQ（{binding.qq_id}）绑定权限已被管理员停用。'
        if review_note:
            content += f' 说明：{review_note}'
    else:
        return None

    return Notification.notify_user(
        user_profile=binding.user_profile,
        category=Notification.CATEGORY_QQ_BIND,
        title=title,
        content=content,
        link='/user/profile/',
    )
