import uuid

from django.db import models
from django.utils.timezone import now

from web.models.character import Character
from web.models.friend import Friend
from web.models.user import UserProfile


def knowledge_doc_upload_to(instance, filename):
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else 'txt'
    scope = f'char_{instance.character_id}' if instance.character_id else 'global'
    return f'knowledge/{scope}/{uuid.uuid4().hex[:12]}.{ext}'


class KnowledgeDocument(models.Model):
    """网页端上传的知识库文档（支持全局与角色专属隔离）。"""

    STATUS_CHOICES = (
        ('pending', '待入库'),
        ('indexed', '已入库'),
        ('failed', '入库失败'),
    )

    owner = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='knowledge_documents',
    )
    character = models.ForeignKey(
        Character,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='knowledge_documents',
    )
    title = models.CharField(max_length=200)
    source_name = models.CharField(max_length=200)
    file = models.FileField(upload_to=knowledge_doc_upload_to)
    file_type = models.CharField(max_length=16, default='md')
    file_size = models.IntegerField(default=0)
    chunk_count = models.IntegerField(default=0)
    version_group = models.CharField(max_length=255, blank=True, default='', db_index=True)
    version = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True, db_index=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default='pending')
    error_message = models.TextField(blank=True, default='')
    create_time = models.DateTimeField(default=now)
    update_time = models.DateTimeField(default=now)

    class Meta:
        ordering = ['-update_time', '-id']
        constraints = [
            models.UniqueConstraint(fields=['version_group', 'version'], condition=~models.Q(version_group=''), name='kb_group_version_unique'),
            models.UniqueConstraint(fields=['version_group'], condition=models.Q(is_active=True) & ~models.Q(version_group=''), name='kb_group_active_unique'),
        ]

    def __str__(self):
        scope = self.character.name if self.character_id else '全局公共'
        state = '生效' if self.is_active else '历史'
        return f'[{scope}] {self.title} v{self.version}({state}, {self.chunk_count} chunks)'


class KnowledgePublishLog(models.Model):
    """知识库发布、版本回滚与全量重建审计记录。"""

    ACTION_CHOICES = (
        ('upload', '上传新版本'),
        ('rollback', '回滚历史版本'),
        ('delete', '删除文档'),
        ('rebuild', '全量重建索引'),
    )

    operator = models.ForeignKey(
        UserProfile,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='knowledge_publish_logs',
    )
    character = models.ForeignKey(
        Character,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='knowledge_publish_logs',
    )
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    source_name = models.CharField(max_length=200, blank=True, default='')
    version = models.PositiveIntegerField(default=1)
    chunk_count = models.IntegerField(default=0)
    detail = models.CharField(max_length=500, blank=True, default='')
    create_time = models.DateTimeField(default=now)

    class Meta:
        ordering = ['-create_time', '-id']

    def __str__(self):
        return f'{self.action} {self.source_name} v{self.version} ({self.chunk_count} chunks)'


class ChatTraceLog(models.Model):
    """站内对话观测记录：记录工具调用、知识库命中与耗时/Token 消耗，并可选关联 Langfuse Trace ID。"""

    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='chat_trace_logs',
    )
    friend = models.ForeignKey(
        Friend,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='trace_logs',
    )
    character = models.ForeignKey(
        Character,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='trace_logs',
    )
    channel = models.CharField(max_length=16, default='web')
    turn_id = models.UUIDField(null=True, blank=True, db_index=True)
    stage = models.CharField(max_length=16, default='chat')
    status = models.CharField(max_length=16, default='completed')
    usage_complete = models.BooleanField(null=True, default=None)
    model_responses = models.PositiveIntegerField(default=0)
    responses_with_usage = models.PositiveIntegerField(default=0)
    timings = models.JSONField(default=dict, blank=True)
    kb_references = models.JSONField(default=list, blank=True)
    user_query = models.CharField(max_length=500)
    tool_calls = models.JSONField(default=list, blank=True)
    kb_status = models.CharField(max_length=20, blank=True, default='')
    kb_scope = models.CharField(max_length=32, blank=True, default='')
    kb_sources = models.JSONField(default=list, blank=True)
    latency_ms = models.IntegerField(default=0)
    input_tokens = models.IntegerField(default=0)
    output_tokens = models.IntegerField(default=0)
    total_tokens = models.IntegerField(default=0)
    interrupted = models.BooleanField(default=False)
    langfuse_trace_id = models.CharField(max_length=128, blank=True, default='')
    create_time = models.DateTimeField(default=now)

    class Meta:
        ordering = ['-create_time', '-id']

    def __str__(self):
        return f'{self.user.user.username} -> {self.character.name if self.character_id else "-"} ({self.latency_ms}ms)'
