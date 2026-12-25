
from django.db import models
from django.utils.timezone import now, localtime

from web.models.character import Character
from web.models.user import UserProfile

class Friend(models.Model):
    me = models.ForeignKey(UserProfile,on_delete=models.CASCADE)
    character = models.ForeignKey(Character,on_delete=models.CASCADE)
    # 严格只存放用户经确认门授权保存的长期个人事实（或用户手动编辑/清空）
    memory = models.TextField(default="",max_length=5000,blank=True,null=True)
    # 专门存放每 10 轮自动生成的客观对话摘要，与授权事实隔离、永不互相覆盖
    session_summary = models.TextField(default="",max_length=5000,blank=True)
    summary_revision = models.PositiveBigIntegerField(default=0)
    summary_message_id = models.PositiveBigIntegerField(default=0)
    create_time = models.DateTimeField(default=now)
    update_time = models.DateTimeField(default=now)

    def __str__(self):
        return f"{self.character.name} - {self.me.user.username} - {localtime(self.create_time).strftime('%Y-%m-%d %H:%M:%S')}"



class FriendMessage(models.Model):
    turn_id = models.UUIDField(null=True, blank=True, db_index=True)
    friend = models.ForeignKey(Friend,on_delete=models.CASCADE)
    user_message = models.TextField(max_length=2000)
    input = models.TextField(max_length=20000)
    output = models.TextField(max_length=10000)
    input_token = models.IntegerField(default=0)
    output_token = models.IntegerField(default=0)
    total_tokens = models.IntegerField(default=0)
    create_time = models.DateTimeField(default=now)

    class Meta:
        db_table = 'web_friend_message'      # 和 chat.Message 的表分开，别混

    def __str__(self):
        return f"{self.friend.character.name} - {self.friend.me.user.username} - {self.user_message[:50]} - {localtime(self.create_time).strftime('%Y-%m-%d %H:%M:%S')}"


class FriendMemoryItem(models.Model):
    """海量长期记忆池条目：独立存储无限条用户授权事实（fact）与周期对话片段（episode）。"""

    KIND_FACT = 'fact'
    KIND_EPISODE = 'episode'
    KIND_CHOICES = (
        (KIND_FACT, '用户授权事实'),
        (KIND_EPISODE, '历史对话片段'),
    )

    friend = models.ForeignKey(Friend, on_delete=models.CASCADE, related_name='memory_items')
    kind = models.CharField(max_length=16, choices=KIND_CHOICES, default=KIND_FACT, db_index=True)
    content = models.TextField(max_length=2000)
    content_hash = models.CharField(max_length=64, db_index=True)
    pinned = models.BooleanField(default=False)
    salience = models.FloatField(default=1.0)
    source_message_id = models.PositiveBigIntegerField(default=0)
    create_time = models.DateTimeField(default=now)
    update_time = models.DateTimeField(default=now)

    class Meta:
        db_table = 'web_friend_memory_item'
        constraints = [
            models.UniqueConstraint(
                fields=['friend', 'kind', 'content_hash'],
                name='uniq_friend_memory_item',
            ),
        ]
        indexes = [
            models.Index(fields=['friend', 'kind', '-create_time']),
        ]

    def __str__(self):
        return f"[{self.kind}] friend={self.friend_id} pinned={self.pinned}: {self.content[:40]}"
