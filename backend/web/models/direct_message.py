from django.db import models
from django.utils.timezone import now

from web.models.follow import UserFollow
from web.models.user import UserProfile


def is_mutual_follow(profile_a: UserProfile, profile_b: UserProfile) -> bool:
    """判断两名用户是否互相关注。"""
    if not profile_a or not profile_b or profile_a.id == profile_b.id:
        return False
    a_follows_b = UserFollow.objects.filter(follower=profile_a, following=profile_b).exists()
    if not a_follows_b:
        return False
    return UserFollow.objects.filter(follower=profile_b, following=profile_a).exists()


class DirectMessage(models.Model):
    """用户之间的私信消息；非互相关注时单向最多发送 1 条，互相关注后不限次数。"""

    sender = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='sent_direct_messages',
    )
    receiver = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='received_direct_messages',
    )
    content = models.TextField(max_length=2000)
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    create_time = models.DateTimeField(default=now, db_index=True)

    class Meta:
        ordering = ['create_time', 'id']

    def __str__(self):
        return f'{self.sender.user.username} -> {self.receiver.user.username}: {self.content[:24]}'


class DirectMessageConversationSetting(models.Model):
    """单个私信会话的个人设置：免打扰、置顶、仅对自己生效的清空时间。"""

    owner = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='dm_conversation_settings',
    )
    peer = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='dm_peer_conversation_settings',
    )
    is_muted = models.BooleanField(default=False)
    is_pinned = models.BooleanField(default=False)
    pinned_time = models.DateTimeField(null=True, blank=True)
    cleared_at = models.DateTimeField(null=True, blank=True)
    update_time = models.DateTimeField(default=now)

    class Meta:
        unique_together = ('owner', 'peer')

    def __str__(self):
        return f'{self.owner.user.username} <-> {self.peer.user.username} (muted={self.is_muted}, pinned={self.is_pinned})'


class DirectMessageReport(models.Model):
    """私信会话举报记录。"""

    STATUS_PENDING = 'pending'
    STATUS_REVIEWED = 'reviewed'
    STATUS_DISMISSED = 'dismissed'
    STATUS_CHOICES = [
        (STATUS_PENDING, '待处理'),
        (STATUS_REVIEWED, '已处理'),
        (STATUS_DISMISSED, '已忽略'),
    ]

    reporter = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='dm_reports_filed',
    )
    reported_user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='dm_reports_received',
    )
    reason = models.CharField(max_length=100)
    detail = models.TextField(max_length=500, blank=True, default='')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    create_time = models.DateTimeField(default=now)

    class Meta:
        ordering = ['-create_time', '-id']

    def __str__(self):
        return f'{self.reporter.user.username} 举报 {self.reported_user.user.username}: {self.reason}'
