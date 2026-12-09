"""初始化首页免注册演示角色与示例知识库（幂等执行）。"""
import hashlib
import uuid
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from PIL import Image, ImageDraw

from web.models.character import Character, DEFAULT_VOICE_ID, Voice
from web.models.knowledge import KnowledgeDocument, KnowledgePublishLog
from web.models.user import UserProfile

ARCH_DOC = """# AIFriends 系统架构与工程设计说明

## 1. Agent 状态机与双轨记忆
AIFriends 基于 LangGraph 编排聊天智能体，将工具规划节点（model_call / tools）与最终回答节点（answer）分离，支持最多 6 轮工具调用与步数超限兜底（fallback）。
系统内置三个工具：get_time（查询当前时间）、search_knowledge_base（检索知识库）、save_memory（发起长期记忆确认）。
当模型调用 save_memory 时，图在 confirm 节点通过 interrupt 暂停并弹出确认门；只有用户点击确认后，resume 流程才将事实写入 Friend.memory。
此外，每 10 轮对话会在后台线程触发一次对话摘要，存入独立字段 Friend.session_summary，并通过 summary_revision 修订号与 summary_message_id 水位线防止旧任务回写覆盖用户清空或更新后的状态。

## 2. 混合 RAG 检索与版本发布
文档解析支持 Markdown（按标题切片）、TXT（按段落切片）与可提取文本的 PDF（按页码切片）。
向量检索采用本地部署的 ONNX 格式 bge-base-zh-v1.5 模型与 LanceDB 持久化存储，同时结合中英混合分词的 BM25 关键词检索，经 RRF（倒数排名融合）重排与 L2 距离阈值（默认 0.85）过滤。
知识库支持角色专属（exclusive）、角色优先兼顾全局（hybrid_global）与仅全局（global_only）三种作用域；文档更新采用“先写入 LanceDB 新版本片段、再在数据库事务内切换激活版本 is_active=True”的发布模式，支持版本回滚与旧版向量清理。
在 54 题固定检索评测集中，混合检索正例 Hit@3 为 35/36（MRR@3 为 0.912），近域负例拒答率为 9/18；团队明确区分固定集合检索指标与真实问答准确率。

## 3. 流式输出、并发取消与可观测性
最终回答由 answer 节点逐 Token 通过 SSE 流式推送给前端，并按句末标点或 48 字符聚合送入百炼 CosyVoice TTS 合成 PCM 音频。
前端停止或再次发送消息时携带 request_id 与 AbortController 通知后端取消对应运行实例，主动关闭模型等待与语音任务，并在 LangGraph 检查点中补齐未执行工具的响应消息，避免下一轮报协议错误。
全链路接入本地 ChatTraceLog 分阶段耗时/Token 日志（以 turn_id 关联 chat、resume 与 summary）以及 Langfuse 云端 Trace 追踪；静态知识原文件直链在 Nginx 层直接拦截返回 404，仅允许通过 JWT 与所有者鉴权下载接口访问。
"""

INTERVIEW_DOC = """# Agent 应用开发高频面试参考

## 1. 为什么将工具规划节点与最终流式回答节点拆开？
在传统单节点循环中，模型在决定调工具前的过渡文本很容易误推到流式前端。拆分成规划节点与独立 answer 节点后，工具调用阶段完整收集结构化 tool_calls 并校验参数，待调用 compose_answer 结束规划后，answer 节点再逐 Token 开启 SSE 流式输出，既避免输出半截工具参数，又保证前端流式顺滑。

## 2. Hit@3、MRR@3 与近域负例拒答率有什么区别？
Hit@3 衡量正例问题在前 3 个召回片段中至少命中 1 次的比例；MRR@3 衡量首个相关片段排名越靠前得分越高（第 1 名记 1 分、第 2 名记 0.5 分、第 3 名记 1/3 分）。但仅看正例容易忽略“语义相近但知识库实际没有答案”的误召回风险，因此必须单独统计近域负例拒答率（Rejection Accuracy），并将固定检索集的表现与端到端回答准确率区分汇报。

## 3. 单 Gunicorn Worker + 多线程的部署边界是什么？
AIFriends 当前部署在 4 核 4G 云主机，采用单 Gunicorn worker（-w 1 --threads 8）共享唯一一份 ONNX 向量模型内存，避免多进程重复加载导致 OOM，也规避 SQLite 多进程写锁竞争。同时会话锁、取消注册表、限流缓存和图片验证码均位于进程内存中；若未来横向扩展多 worker 或多实例，需迁移至外部共享缓存（如 Redis）、独立向量服务与数据库队列。
"""


def _render_avatar_png(primary_hex: str, secondary_hex: str, monogram: str) -> bytes:
    size = 320
    img = Image.new('RGB', (size, size), primary_hex)
    draw = ImageDraw.Draw(img)
    for y in range(size):
        ratio = y / (size - 1)
        r1, g1, b1 = int(primary_hex[1:3], 16), int(primary_hex[3:5], 16), int(primary_hex[5:7], 16)
        r2, g2, b2 = int(secondary_hex[1:3], 16), int(secondary_hex[3:5], 16), int(secondary_hex[5:7], 16)
        color = (int(r1 + (r2 - r1) * ratio), int(g1 + (g2 - g1) * ratio), int(b1 + (b2 - b1) * ratio))
        draw.line([(0, y), (size, y)], fill=color)
    draw.ellipse((44, 44, size - 44, size - 44), outline='#FFFFFF', width=6)
    draw.text((size // 2 - 22, size // 2 - 18), monogram, fill='#FFFFFF')
    buf = BytesIO()
    img.save(buf, format='PNG')
    return buf.getvalue()


def _render_bg_png(top_hex: str, bottom_hex: str) -> bytes:
    w, h = 480, 720
    img = Image.new('RGB', (w, h), top_hex)
    draw = ImageDraw.Draw(img)
    r1, g1, b1 = int(top_hex[1:3], 16), int(top_hex[3:5], 16), int(top_hex[5:7], 16)
    r2, g2, b2 = int(bottom_hex[1:3], 16), int(bottom_hex[3:5], 16), int(bottom_hex[5:7], 16)
    for y in range(h):
        ratio = y / (h - 1)
        color = (int(r1 + (r2 - r1) * ratio), int(g1 + (g2 - g1) * ratio), int(b1 + (b2 - b1) * ratio))
        draw.line([(0, y), (w, y)], fill=color)
    draw.ellipse((-60, 80, 260, 400), outline='#FFFFFF28', width=2)
    draw.ellipse((240, 260, 540, 560), outline='#FFFFFF22', width=2)
    buf = BytesIO()
    img.save(buf, format='PNG')
    return buf.getvalue()


def _raw_doc_text(filename: str) -> str:
    path = Path(settings.BASE_DIR) / 'web' / 'documents' / 'raw' / filename
    if path.exists():
        return path.read_text(encoding='utf-8')
    return ''


def _publish_doc(character: Character, owner: UserProfile, source_name: str, text_content: str, *, skip_index: bool):
    if not text_content.strip():
        return
    content_bytes = text_content.encode('utf-8')
    digest = hashlib.sha256(content_bytes).hexdigest()[:16]
    existing_active = KnowledgeDocument.objects.filter(
        character=character,
        source_name=source_name,
        is_active=True,
        status='indexed',
    ).first()
    if existing_active and existing_active.title.endswith(f'[{digest}]') and existing_active.file:
        try:
            if Path(existing_active.file.path).exists():
                return
        except Exception:
            pass

    latest = KnowledgeDocument.objects.filter(character=character, source_name=source_name).order_by('-version').first()
    version = (latest.version + 1) if latest else 1
    version_group = latest.version_group if latest else f'char-{character.id}-{uuid.uuid4().hex[:8]}'
    doc = KnowledgeDocument(
        owner=owner,
        character=character,
        title=f'{Path(source_name).stem} [{digest}]',
        source_name=source_name,
        file_type='md',
        file_size=len(content_bytes),
        version_group=version_group,
        version=version,
        is_active=False,
        status='pending',
    )
    doc.file.save(source_name, ContentFile(content_bytes), save=False)
    doc.save()

    chunk_count = 1
    if not skip_index:
        from web.documents.utils.insert_documents import upsert_document_chunks
        chunk_count = upsert_document_chunks(
            file_path=Path(doc.file.path),
            source_name=source_name,
            character_id=str(character.id),
            doc_id=str(doc.id),
        )

    with transaction.atomic():
        KnowledgeDocument.objects.filter(version_group=version_group).exclude(pk=doc.pk).update(is_active=False)
        doc.is_active = True
        doc.chunk_count = chunk_count
        doc.status = 'indexed'
        doc.save(update_fields=['is_active', 'chunk_count', 'status', 'update_time'])
        KnowledgePublishLog.objects.create(
            operator=owner,
            character=character,
            action='upload',
            source_name=source_name,
            version=version,
            chunk_count=chunk_count,
            detail=f'演示初始化发布 v{version}',
        )


DEMO_SPECS = [
    {
        'name': 'AIFriends 架构助手',
        'profile': '负责讲解 AIFriends 的 LangGraph 状态机、混合 RAG 检索、双轨记忆治理与请求取消机制，回答优先依据项目技术手册。',
        'demo_summary': '项目架构问答 · 含技术手册与白皮书',
        'demo_prompts': [
            'AIFriends 的混合检索和 RRF 怎么实现的？',
            '长期记忆和自动摘要是怎么防并发覆盖的？',
            '前端点停止时服务端如何取消生成？',
        ],
        'colors': ('#1D4E89', '#2E86AB', 'ARCH'),
        'docs': [
            ('AIFriends架构与工程设计说明.md', lambda: ARCH_DOC),
            ('aifriends_guide.md', lambda: _raw_doc_text('aifriends_guide.md')),
        ],
    },
    {
        'name': '百炼语音技术顾问',
        'profile': '熟悉阿里云百炼 Qwen ASR 与 CosyVoice 语音合成、声音复刻规范和常见 WebSocket 排障，基于官方说明文档严谨作答。',
        'demo_summary': '语音接入顾问 · 含阿里云百炼文档',
        'demo_prompts': [
            'CosyVoice 声音复刻对参考音频有什么要求？',
            '百炼语音合成默认使用什么采样率和格式？',
            'TTS 出现 WebSocket 401 常见原因是什么？',
        ],
        'colors': ('#16697A', '#489FB5', 'TTS'),
        'docs': [
            ('阿里云百炼.md', lambda: _raw_doc_text('阿里云百炼.md')),
        ],
    },
    {
        'name': 'Agent 面试陪练官',
        'profile': '模拟大模型应用开发实习面试官，围绕状态机编排、RAG 评测指标与工程取舍提问追问，也支持演示长期记忆确认门。',
        'demo_summary': 'Agent 面试模拟 · 含高频考点与记忆演示',
        'demo_prompts': [
            '为什么把规划节点和最终流式回答节点拆开？',
            'Hit@3、MRR@3 和近域拒答率怎么配合看？',
            '记住我叫罗瑞，正在准备 Agent 实习面试',
        ],
        'colors': ('#3C4F76', '#6B81A8', 'QA'),
        'docs': [
            ('Agent工程面试高频考点参考.md', lambda: INTERVIEW_DOC),
        ],
    },
]


class Command(BaseCommand):
    help = '创建或更新首页免注册演示角色与示例知识库'

    def add_arguments(self, parser):
        parser.add_argument('--skip-index', action='store_true', help='仅写库不调用本地 BGE 构建向量索引（测试用）')

    def handle(self, *args, **options):
        skip_index = bool(options.get('skip_index'))
        user = User.objects.filter(username='aifriends_official').first()
        if user is None:
            user = User(username='aifriends_official')
            user.set_unusable_password()
            user.save()
        profile, _ = UserProfile.objects.get_or_create(
            user=user,
            defaults={'is_guest': False, 'profile': 'AIFriends 官方演示账号'},
        )
        default_voice = Voice.objects.filter(voice_id=DEFAULT_VOICE_ID).first()

        created_count = 0
        for spec in DEMO_SPECS:
            char = Character.objects.filter(author=profile, name=spec['name']).first()
            c1, c2, mono = spec['colors']
            if char is None:
                char = Character(
                    author=profile,
                    name=spec['name'],
                    profile=spec['profile'],
                    voice=default_voice,
                    knowledge_scope='exclusive',
                    is_demo=True,
                    demo_summary=spec['demo_summary'],
                    demo_prompts=spec['demo_prompts'],
                )
                char.photo.save(f'demo_{mono.lower()}_avatar.png', ContentFile(_render_avatar_png(c1, c2, mono)), save=False)
                char.background_image.save(f'demo_{mono.lower()}_bg.png', ContentFile(_render_bg_png(c1, c2)), save=False)
                char.save()
                created_count += 1
            else:
                char.profile = spec['profile']
                char.knowledge_scope = 'exclusive'
                char.is_demo = True
                char.demo_summary = spec['demo_summary']
                char.demo_prompts = spec['demo_prompts']
                if default_voice and not char.voice_id:
                    char.voice = default_voice
                char.save()

            for doc_name, loader in spec['docs']:
                _publish_doc(char, profile, doc_name, loader(), skip_index=skip_index)

        self.stdout.write(self.style.SUCCESS(f'Demo characters ready (created={created_count}, total_demo={Character.objects.filter(is_demo=True).count()})'))
