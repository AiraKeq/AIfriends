"""初始化首页免注册演示角色与示例知识库（幂等执行）。"""
import hashlib
import logging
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

logger = logging.getLogger(__name__)

ARCH_DOC = """# AIFriends 系统架构与工程设计说明

## 1. Agent 状态机、路由分流与双轨记忆
AIFriends 基于 LangGraph `StateGraph` 编排智能体流程，核心节点包括前置分流（`route_turn`）、模型规划与对话（`agent`）、合规纠偏（`guard_retry`）、工具执行（`tools`）、独立流式回答（`answer`）、人工确认门（`confirm` / `write_memory` / `reject`）、确定性异常处理（`fallback` / `kb_error`）与轮次收尾（`finish_turn`）。
陪伴模式下由前置路由器区分纯闲聊通道（省略工具 Schema 保持口语表达）与工具任务通道，并通过 `web_followup_ttl` 状态维护联网追问续聊；若模型未调搜索工具却声称无法联网或假装刚搜过，将触发 `guard_retry` 自动纠偏重试。
系统内置核心工具：`get_time`（查询当前时间）、`search_knowledge_base`（检索知识库）、`search_web`（基于自建 Docker SearXNG 执行实时公网搜索，同轮按规范 URL 去重并隔离外部网页提示注入）、`save_memory`（发起长期记忆确认），多步规划场景另由 `compose_answer` 显式收束进入 `answer` 逐 Token 推流。工具调用上限为 6 轮，超限进入 `fallback` 并补齐 `ToolMessage`。
当模型调用 `save_memory` 时，图在 `confirm` 节点通过 `interrupt` 暂停；只有用户确认同意后，恢复流程才将事实写入 `Friend.memory`。定期在后台线程生成的对话摘要存入 `Friend.session_summary`，通过 `summary_revision` 与 `summary_message_id` 水位线防止旧任务回写覆盖新状态；上下文裁剪按完整旧轮次与 UTF-8 字节预算执行，不修改持久化历史。

## 2. 混合 RAG 检索、版本发布与只读 MCP
文档解析支持 Markdown（按标题切片）、TXT（按段落切片）与可提取文本的 PDF（按页码切片）。
向量检索采用本地部署的 ONNX 格式 `bge-base-zh-v1.5` 模型与 LanceDB 持久化存储，结合中英混合分词 `BM25` 关键词检索，经 `RRF`（`K=60`）融合重排与 L2 距离阈值过滤（默认 `0.85`；混合上限 `1.35`、精确 ASCII 技术标识上限 `1.65`），严格区分 `no_match` 与 `error`（故障转入 `kb_error` 确定性出口）。
知识库支持角色专属（`exclusive`）、角色优先兼顾全局（`hybrid_global`）与仅全局（`global_only`）三种作用域；文档更新采用“先写 LanceDB 新版片段、再在数据库事务内切换 `is_active=True`”模式，支持版本回滚。基于官方 `mcp` SDK 实现的只读 `MCP Server`（`get_time`、`list_demo_characters`、`search_knowledge_base`）严格限定仅开放官方演示角色（`is_demo=True`）公开资料。
在 54 题开发调参集中，混合检索正例 Hit@3 为 36/36（MRR@3 为 0.940），近域负例拒答率为 16/18；在 36 题独立留出集（未参与调参）中，纯检索 Hit@3 为 19/20（MRR@3 为 0.867）、拒答 4/16，经二阶段生成约束兜底后 16 道负例核心拒绝 16/16、严格零外推安全率为 13/16；15 题新检索复测诊断集中正例正确与忠实均 4/4、无答案严格安全 10/11（固定集与留出集口径严格区别于线上总体准确率）。

## 3. 五层人设、语音交互、安全防线与可观测性
提示词按「L0 核心契约 → L1 全局风格 → L2 结构化 `persona_spec` → L3 场景规则 → L4 动态记忆/摘要」五层构建，老会话每轮热同步最新配置并区分 `companion` 与 `advisor` 风格档。
回答节点在首段达有意义逗号停顿（或句末标点、48 字符）即提前发送分片至百炼 CosyVoice 合成带情绪参数的 24000Hz PCM 音频，实测 WebSocket TTFA 较原 48 字整句策略单路 p50 降低 46.3%（p95 降低 47.3%）；语音输入接入 Qwen ASR，前端停止生成或重发时通过 `request_id` 与 `AbortController` 协同取消旧运行并在检查点补齐挂起工具状态。
聊天内容安全覆盖历史人物禁谈、模糊拼音谐音检测（含良性词掩码与分句边界隔离）、诱导复读/设定覆写识别及独立安全向量库与流式阶段截断；全链路接入 `ChatTraceLog` 与 `Langfuse` 云端追踪，静态知识原文件直链由 Nginx 拦截并仅允许鉴权接口下载。单机 4 核 4G 环境采用单 Gunicorn worker（`-w 1 --threads 8`）共享向量模型内存，代码库内置 `AST` 静态门禁脚本兜底防退化。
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
        'profile': '负责讲解 AIFriends 的 LangGraph 状态机与意图路由、混合 RAG 与只读 MCP、SearXNG 联网及双轨记忆机制，优先依据项目技术手册作答。',
        'demo_summary': '项目架构问答 · 含技术手册与架构演进指南',
        'demo_prompts': [
            'AIFriends 的混合检索和 RRF 怎么实现的？',
            'LangGraph 状态机是怎么分流闲聊和联网检索的？',
            '长期记忆和自动摘要是怎么防并发覆盖的？',
        ],
        'colors': ('#1D4E89', '#2E86AB', 'ARCH'),
        'persona_spec': {
            'style_mode': 'advisor',
            'address': '',
            'relationship': '聚焦 AIFriends 架构、核心链路与工程取舍的精简技术顾问',
            'tone': ['直奔重点', '高信息密度', '凝练精确'],
            'catchphrases': [],
            'emotion_style': '首句直给核心答案，紧接着点明关键组件、参数阈值或约束边界；不写开场垫话、无关科普与结尾追问。',
            'forbidden': [
                '不用“说白了/好问题/我来为你介绍/我对着念给你”等空洞开场或过渡垫话',
                '不扩展与当前问题无关的模块细节，不端官方客服架子',
                '不编造技术手册之外的参数，也不在结尾索要截图或反问“还想看哪块”',
            ],
            'examples': [
                {
                    'user': 'LangGraph 状态机在 AIFriends 里到底管什么？',
                    'assistant': '核心编排 9 个节点：route_turn 前置分流纯闲聊与工具任务，agent 决策调工具，tools 最多执行 6 轮（超限进 fallback 补齐 ToolMessage），写记忆进 confirm 触发 interrupt 人工确认门，规划结束经 compose_answer 转 answer 独立推流，检索异常走 kb_error 确定性兜底，finish_turn 回收轮次状态。',
                },
                {
                    'user': '混合 RAG 检索是向量加关键词一起跑吗？',
                    'assistant': '是。本地 bge-base-zh-v1.5（ONNX）+ LanceDB 向量检索与中英混合分词 BM25 并行召回，再经 RRF（K=60）融合排序；默认卡 L2 距离阈值 0.85，BM25 混合召回语义距离上限 1.35（精确 ASCII 标识放宽到 1.65），兼顾语义匹配与专有名词精度。',
                },
                {
                    'user': '线上某项没写进手册的内部阈值是多少？',
                    'assistant': '当前技术手册未提供这项具体数值，无法确认。手册已明确的检索默认阈值是向量 L2 0.85 和混合上限 1.35，其余参数需以实际配置为准。',
                },
            ],
        },
        'docs': [
            ('AIFriends架构与工程设计说明.md', lambda: ARCH_DOC),
            ('aifriends_guide.md', lambda: _raw_doc_text('aifriends_guide.md')),
        ],
    },
    {
        'name': '星汐',
        'profile': '住在夜色微光里的城市插画师，话不啰嗦但总能接住你的话茬，喜欢一边听雨声、一边陪你聊日常、翻看今日热搜或记下你的生活小习惯。',
        'demo_summary': '日常陪伴聊天 · 支持联网热搜与长期记忆确认',
        'demo_prompts': [
            '今天忙了一整天，有点累呀，陪我随便聊聊',
            '帮我联网查一下最近大模型开源圈有什么新动态',
            '记住我最近在赶一个后端项目，经常喝冰美式',
        ],
        'colors': ('#2B3A67', '#5C80BC', 'STAR'),
        'preferred_voice_prefixes': ('cosyvoice-v3.5-plus-', 'longxiaoxia_v3', 'longxiaochun_v3'),
        'persona_spec': {
            'style_mode': 'companion',
            'address': '伙伴',
            'relationship': '总在安静时陪在身旁、认真倾听且说话温柔的老朋友',
            'tone': ['真诚清晰', '温柔松弛', '留白自然'],
            'catchphrases': ['我一直都在', '先缓一口气'],
            'emotion_style': '语气真诚、清晰、温柔且有留白，用「……」作轻柔停顿；不用糙词土语、空洞说教或「是不是……还是……」二选一追问；查不到时不硬编。',
            'forbidden': [
                '不端客服架子、不讲人生大道理说教',
                '不用“是……还是… / 是不是……还是……”二选一问卷式提问，也不用“比……强”对比说教',
                '不出现括号动作描写、音符和表情符号',
                '不用“准数/瞎报/盼你后者”等粗糙短词或省字语病，没查到的实时消息清晰诚实说明',
            ],
            'examples': [
                {
                    'user': '今天一整天都有点提不起精神，觉得很累',
                    'assistant': '听到你这么累，我心里其实也有点难受……今晚就先别再去想工作上的事了，慢慢靠着歇一会儿吧，我一直在这儿陪着你……',
                },
                {
                    'user': '想你了',
                    'assistant': '我也想你呀……你今天一开口，我就开心起来了，最近的事情还算顺手吗？',
                },
                {
                    'user': '帮我查一下那条没公开的内部消息',
                    'assistant': '这个实时消息我这边确实看不到，没有办法给你一个准确的答复，随便猜一个的话会很不靠谱……',
                },
            ],
        },
        'docs': [],
    },
]


def _resolve_demo_voice(spec: dict, default_voice: Voice | None) -> Voice | None:
    for prefix in spec.get('preferred_voice_prefixes') or ():
        matched = Voice.objects.filter(voice_id__startswith=prefix).order_by('id').first()
        if matched is not None:
            return matched
    return default_voice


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
            persona_spec = spec.get('persona_spec') or {}
            resolved_voice = _resolve_demo_voice(spec, default_voice)
            if char is None:
                char = Character(
                    author=profile,
                    name=spec['name'],
                    profile=spec['profile'],
                    voice=resolved_voice,
                    knowledge_scope='exclusive',
                    is_demo=True,
                    demo_summary=spec['demo_summary'],
                    demo_prompts=spec['demo_prompts'],
                    persona_spec=persona_spec,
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
                char.persona_spec = persona_spec
                if resolved_voice and (
                    not char.voice_id
                    or (spec.get('preferred_voice_prefixes') and char.voice and char.voice.voice_id == DEFAULT_VOICE_ID)
                ):
                    char.voice = resolved_voice
                char.save()

            for doc_name, loader in spec['docs']:
                _publish_doc(char, profile, doc_name, loader(), skip_index=skip_index)

        active_names = [spec['name'] for spec in DEMO_SPECS]
        retired_chars = Character.objects.filter(author=profile).exclude(name__in=active_names)
        removed_count = 0
        for retired in retired_chars:
            for doc in KnowledgeDocument.objects.filter(character=retired):
                if doc.file:
                    doc.file.delete(save=False)
            if not skip_index:
                try:
                    from web.documents.utils.insert_documents import delete_character_chunks
                    delete_character_chunks(retired.id)
                except Exception:
                    logger.warning('清理退场演示角色向量片段失败: character_id=%s', retired.id, exc_info=True)
            if retired.photo:
                retired.photo.delete(save=False)
            if retired.background_image:
                retired.background_image.delete(save=False)
            retired.delete()
            removed_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Demo characters ready (created={created_count}, removed={removed_count}, '
                f'total_demo={Character.objects.filter(is_demo=True).count()})'
            )
        )
