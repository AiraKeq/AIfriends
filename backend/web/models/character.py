import uuid

from django.db import models
from django.utils.timezone import now, localtime

from web.models.user import UserProfile

# 前端新建角色、以及角色没设音色时用的默认音色（阿里云 CosyVoice 系统音色）
DEFAULT_VOICE_ID = 'longanyang'


def photo_upload_to(instance, filename):
    ext = filename.split('.')[-1]
    filename = f'{uuid.uuid4().hex[:10]}.{ext}'
    return f'character/photos/{instance.author.user_id}_{filename}'


def background_image_upload_to(instance, filename):
    ext = filename.split('.')[-1]
    filename = f'{uuid.uuid4().hex[:10]}.{ext}'
    return f'character/background_image/{instance.author.user_id}_{filename}'


class Voice(models.Model):
    """音色。

    voice_id 是供应商那边的标识，name 是给人看的。
    预置的是阿里云 CosyVoice 的系统音色（longanyang 等），
    声音复刻生成的 voice_id（cosyvoice-v3-flash-xxx）也走同一张表。
    """

    name = models.CharField(max_length=100)
    voice_id = models.CharField(max_length=100)
    create_time = models.DateTimeField(default=now)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.name} - {self.voice_id}'


class Character(models.Model):
    """一个可聊天的角色。

    注意:这里存的是「人设文本」,不是模型。聊天时由 llm.py 把 profile
    拼进 system prompt —— 角色不是微调出来的,是提示词塑造的。
    """

    author = models.ForeignKey(UserProfile, on_delete=models.CASCADE)
    name = models.CharField(max_length=50)
    photo = models.ImageField(upload_to=photo_upload_to)
    profile = models.TextField(max_length=100000)
    # 角色详细提示词：专用于编辑页专用文本框与 L2 对话提示词注入，不在首页/空间卡片露出。
    persona_prompt = models.TextField(max_length=100000, blank=True, default='')
    # 背景图之前错写成 photo_upload_to,导致存进 photos 目录
    background_image = models.ImageField(upload_to=background_image_upload_to)
    # 删音色不该把角色一起删掉，所以用 SET_NULL
    voice = models.ForeignKey(
        Voice,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='characters',
    )
    KNOWLEDGE_SCOPE_CHOICES = (
        ('exclusive', '仅角色专属知识库'),
        ('hybrid_global', '角色专属 + 全局知识库'),
        ('global_only', '仅全局知识库'),
    )
    knowledge_scope = models.CharField(
        max_length=24,
        choices=KNOWLEDGE_SCOPE_CHOICES,
        default='hybrid_global',
    )
    is_demo = models.BooleanField(default=False, db_index=True)
    demo_summary = models.CharField(max_length=120, blank=True, default='')
    demo_prompts = models.JSONField(default=list, blank=True)
    # 结构化人设（五层提示词的 L2）：称呼/关系/语气/口头禅/情绪表达/禁区/示例对话。
    # 留空时退回用 profile 自由文本，见 web/persona.py。
    persona_spec = models.JSONField(default=dict, blank=True)
    create_time = models.DateTimeField(default=now)

    def __str__(self):
        return f"{self.author.user.username} - {self.name} - {localtime(self.create_time).strftime('%Y-%m-%d %H:%M:%S')}"
