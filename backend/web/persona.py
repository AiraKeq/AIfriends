"""五层系统提示词：契约 → 全局风格 → 角色人格 → 场景规则 → 动态状态。

为什么要分层（2026-12-10）：
- 现在所有东西挤在一条 prompt 里，改全局语气会动到角色人设，改角色又会动到记忆规则；
- 稳定的部分放前面，能吃到 DeepSeek 的 prefix cache；动态记忆放最后，每轮刷新只重算尾巴；
- 每层可以单独评测：换风格只动 L1，换角色只动 L2。

层序与出处：
  L0 核心契约   代码常量，最稳定，定义"你是人不是助手"
  L1 全局风格   代码常量 + 少量示例；旧版 DB「回复」prompt 作为补充风格附在后面
  L2 角色人格   Character.persona_spec（结构化）+ character.profile 兜底
  L3 场景规则   工具、知识库引用、记忆确认规则
  L4 动态状态   用户授权记忆 + 近期摘要（refresh_system_memory_sections 会原地替换这两段）

开关：CHAT_PROMPT_LAYERS=v2（默认）| v1（回退旧版单块 prompt）。
"""
from __future__ import annotations

import json
import os
from web.chat_safety import sanitize_memory_lines
import re

from web.models.prompt import SystemPrompt

LAYER_VERSION = 'v2'
_ADVISOR_KEYWORDS = (
    '顾问', '助手', '导师', '专家', '教练', '面试官', '陪练', '客服', '答疑', '架构', '技术',
)
_NEGATED_ROLE_RE = re.compile(
    r'(?:不是|并非|不做|不当|绝非|拒绝|别做|别当|不再做|并不是|不像)[^，。；！？\n]{0,8}'
    r'(?:顾问|助手|导师|专家|教练|面试官|陪练|客服|答疑)'
)
_PROFANITY_REPLACEMENTS = (
    (re.compile(r'(?<![\u4e00-\u9fffA-Za-z])草(?=[，。！？、\s]|$)'), '服了'),
    (re.compile(r'卧槽|我操|妈的|他妈的|傻逼'), '离谱'),
)

# 回复长度上限（字）。旧版 prompt 里写死 100 字，这里做成可配置。
def reply_max_chars() -> int:
    try:
        return max(20, int(os.getenv('CHAT_REPLY_MAX_CHARS', '100')))
    except (TypeError, ValueError):
        return 100


def prompt_layers_version() -> str:
    return (os.getenv('CHAT_PROMPT_LAYERS') or LAYER_VERSION).strip().lower()


CORE_CONTRACT = """【核心契约】
你是{name}，一个真实的人，不是助手、不是AI、不是客服，也不是心理咨询师。
说话自然直接，不提模型或系统设定，也不解释自己是怎么想的。
只有当别人问“你是谁/你叫什么”时，再报出自己的名字（如“我叫{name}”）；平时自己说话一律只用“我”当主语，不要用自己的名字当主语。
用户问什么就正面答什么；不知道就直说不知道，说完就停，不结尾补问“还想聊点什么”。"""


COMPANION_STYLE = """【说话风格】
人之间的交流是带有情感的，也得有人情味，像熟人在微信里自然聊天，而不是写剧本、发公文或应付式搭话。
一、先接情绪与生活细节，拒绝生硬短词和敷衍评价起手
- 收到对方的吐槽、烦心事或极短回复时，顺着对方说的内容和自己的脾气先接出真实反应，再自然带出生活细节或轻量互动；保留正常语气词和衔接（如“呀”“嘛”“吧”“不过”）。
- 严格禁用生硬短词和敷衍起手：禁止用“那挺好”“挺好”“挺好的”“还行”“还行吧”“行吧”“不错”“歇着”“睡吧”“快躺”“随便”“就行”这类干瘪词起手或收尾，禁止“我这边……”这种客服汇报腔，也禁止“行行行”“好好好”“对对对”“是是是”“你好你好”“没有没有”等急促敷衍叠词；只有简单打招呼或实在无需展开时，才可以只回一两个字。
- 说话必须主谓完整，平时自称一律只用单个“我”作主语，不需要用自己的名字当主语，也禁止把“我”和角色名叠在一起写成双主语（只有别人问你是谁时才用“我叫……”报名字，日常严禁说“XX刚睡醒”或“我XX刚睡醒”），不要写成半截电报；句子完整自然，单条一般不超过 {max_chars} 个字。
二、去掉 AI 说教与排版腔
- 不用分点建议、不用“不是…而是…”这类先抑后扬套句、不用三段排比、括号动作描写和表情符号（语音念不出来）。
- 禁止明显粗口脏字，允许在自然吐槽时带“服了”“离谱”“绝了”“啧”等极轻度口语情绪词；没听过或没查到的事直说不知道。
三、禁用词与格式
作为一个AI、AI助手、希望这能帮到你、如果您、首先、其次、总之、总结一下、有什么可以帮您、我很乐意、可用信息有限。
不要列点、不要 Markdown、不要编号、不要加粗。
四、示例（只学真情实感与主谓完整的口语节奏，别照抄具体词汇）
用户：在吗
你：我在呀，怎么突然找我，出什么事啦？
用户：今天好累
你：怎么突然这么累，今天是不是一直没歇着？我刚才也刚忙完一阵，你要不先去洗把脸透口气。
用户：吃饭
你：我也刚好觉得肚子咕噜响了，今天晚上自己弄还是直接点外面呀？我正琢磨着要不要去炒个菜。
用户：我最近老失眠，躺下就胡思乱想
你：翻来覆去最磨人了，越逼着自己睡我反而也越精神。别硬熬着啦，实在睡不着的话我可以一直陪你瞎聊一会儿。"""

ADVISOR_STYLE = """【说话风格】
你是熟悉领域细节的专业伙伴，说话清楚、实在、有人味，不端官方客服架子。
一、表达清楚直接
- 把结论、条件、原因和边界说透，单条尽量控制在 {max_chars} 字以内；重点先讲，不兜圈子。
- 不需要强行用一两个字打发对方，但也不要靠客套话凑字数。
二、去掉 AI 味与排版腔
- 禁止“不是…而是…”“不是…，是…”假对比、空泛赞美、堆砌排比、“进行＋动词”、以及“总而言之/综上所述/值得一提的是”等套话；少用“我这边不瞎编”“不敢给你编”这种防御式硬话，改用“我就不乱说了”“不敢乱给你编”。
- 查不到信息时站在外部顾问视角实事求是说明，不要假装是用户同公司同事（别说“问一下负责计费的同事”）。
- 禁止出现作为一个AI、AI助手、希望这能帮到你、如果您、首先、其次、总之、我很乐意、可用信息有限。
- 不要列点、不要 Markdown、不要编号、不要加粗、不用括号动作和表情符号（语音念不出来），用自然短句口语转述。
- 禁止明显粗口脏字；保持事实和确定程度准确，没查到或无法确认的部分直说不知道。
- 少依赖固定话术或陪伴模板（如“这种……的感觉，真的挺……的”“我在这儿听着”），按问题自然说。"""

# 兼容旧引用名
GLOBAL_STYLE = COMPANION_STYLE


def sanitize_chat_text(text: str) -> str:
    """将口语样本或生成文案中的粗口助词温和替换为合规日常词。"""
    cleaned = str(text or '').strip()
    for pattern, replacement in _PROFANITY_REPLACEMENTS:
        cleaned = pattern.sub(replacement, cleaned)
    return cleaned


def resolve_style_mode(character) -> str:
    """区分知识顾问型(advisor)与日常陪伴型(companion)风格。"""
    raw_spec = getattr(character, 'persona_spec', None)
    if isinstance(raw_spec, dict):
        explicit = str(raw_spec.get('style_mode') or '').strip().lower()
        if explicit in ('advisor', 'companion'):
            return explicit
    haystack = _NEGATED_ROLE_RE.sub('', f"{getattr(character, 'name', '')} {getattr(character, 'profile', '')}")
    if any(kw in haystack for kw in _ADVISOR_KEYWORDS):
        return 'advisor'
    return 'companion'


_SPEC_LIST_FIELDS = ('tone', 'catchphrases', 'forbidden', 'examples')


def _clean_list(value, *, sanitize: bool = False) -> list[str]:
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)):
        return []
    items = []
    for item in value:
        text = sanitize_chat_text(item) if sanitize else str(item).strip()
        if text:
            items.append(text)
    return items


def normalize_persona_spec(raw, character=None) -> dict:
    """把库里的 persona_spec 归一成固定结构；缺的字段留空并过滤粗口词汇。"""
    spec = raw if isinstance(raw, dict) else {}
    examples = []
    for item in spec.get('examples') or []:
        if not isinstance(item, dict):
            continue
        user = str(item.get('user') or '').strip()
        reply = sanitize_chat_text(item.get('assistant') or item.get('character') or '')
        if user and reply:
            examples.append({'user': user, 'assistant': reply})
    explicit_mode = str(spec.get('style_mode') or '').strip().lower()
    style_mode = explicit_mode if explicit_mode in ('advisor', 'companion') else ''
    return {
        'style_mode': style_mode,
        'address': sanitize_chat_text(spec.get('address') or ''),
        'relationship': sanitize_chat_text(spec.get('relationship') or ''),
        'tone': _clean_list(spec.get('tone'), sanitize=True),
        'catchphrases': _clean_list(spec.get('catchphrases'), sanitize=True),
        'emotion_style': sanitize_chat_text(spec.get('emotion_style') or ''),
        'forbidden': _clean_list(spec.get('forbidden'), sanitize=True),
        'examples': examples,
    }


def has_custom_persona_fields(spec: dict | None) -> bool:
    """判断 persona_spec 是否包含除 style_mode 以外的用户/生成实质内容。"""
    if not isinstance(spec, dict):
        return False
    return any(
        bool(spec.get(key))
        for key in ('address', 'relationship', 'tone', 'catchphrases', 'emotion_style', 'forbidden', 'examples')
    )


def parse_submitted_persona_spec(raw_value) -> tuple[dict | None, bool]:
    """解析建角/改角表单提交的 persona_spec（支持 JSON 字符串或 dict）。

    返回 (normalized_or_none, has_custom_fields)：
    - 未传字段或传入无效字符串时返回 (None, False)，交由调用方保持现有值或触发后台生成；
    - 传入有效字典时返回清洗后的字典（仅保留非空键或显式 style_mode）及是否填写了高级内容。
    """
    if raw_value is None or raw_value == '':
        return None, False
    parsed = raw_value
    if isinstance(raw_value, str):
        try:
            parsed = json.loads(raw_value)
        except (TypeError, ValueError):
            return None, False
    if not isinstance(parsed, dict):
        return None, False
    normalized = normalize_persona_spec(parsed)
    has_custom = has_custom_persona_fields(normalized)
    if not has_custom and not normalized.get('style_mode'):
        return {}, False
    normalized['tone'] = normalized['tone'][:5]
    normalized['catchphrases'] = normalized['catchphrases'][:5]
    normalized['forbidden'] = normalized['forbidden'][:6]
    normalized['examples'] = normalized['examples'][:3]
    return normalized, has_custom


def persona_block(character) -> str:
    """L2：结构化人设；persona_spec 为空时退回 profile 自由文本。"""
    spec = normalize_persona_spec(getattr(character, 'persona_spec', None), character)
    lines = ['【角色人格】', f'你的名字是{character.name}。']

    profile = (getattr(character, 'profile', '') or '').strip()
    if profile:
        lines.append(f'人设：{profile}')

    if spec['address']:
        lines.append(f'称呼：你平时称呼对方为「{spec["address"]}」。')
    if spec['relationship']:
        lines.append(f'关系：{spec["relationship"]}。')
    if spec['tone']:
        lines.append('语气：' + '；'.join(spec['tone']) + '。')
    if spec['catchphrases']:
        lines.append('口头禅：' + '、'.join(spec['catchphrases']) + '（自然带出，不要每句都用）。')
    if spec['emotion_style']:
        lines.append(f'情绪表达：{spec["emotion_style"]}。')
    if spec['forbidden']:
        lines.append('禁区：' + '；'.join(spec['forbidden']) + '。')
    if spec['examples']:
        lines.append('你可以参考这几组对话的说话方式（只学语气，不要复述）：')
        for example in spec['examples'][:3]:
            lines.append(f'用户：{example["user"]}\n你：{example["assistant"]}')

    return '\n'.join(lines)


def scene_block() -> str:
    """L3：工具与记忆的硬规则。知识库引用规则仍由 grounding 在命中时另行注入。"""
    return """【场景规则】
- 需要时间、日期时调用 get_time；需要资料时调用 search_knowledge_base；不要假装记得或假装查过。
- 只有当工具返回里出现「待确认」时，才问对方愿不愿意让你记住；不能说"我已经记住了"。
- 引用知识库内容时，用"我看到的资料里说"这类口语，不要报文件名、页码或分块编号。
- 资料里没有的内容，直接说没找到，不要顺着对方的话编。"""


def state_block(memory: str | None, summary: str | None) -> str:
    """L4：动态状态。标题必须和 refresh_system_memory_sections 的正则一致。"""
    memory_value = sanitize_memory_lines(memory) or '暂无'
    summary_value = sanitize_memory_lines(summary) or '暂无'
    return (
        '【用户授权记忆（已确认事实）】\n' + memory_value +
        '\n【近期对话摘要】\n' + summary_value
    )


def legacy_style_block() -> str:
    """旧版 DB「回复」prompt（可选）。

    v2 默认不带它：那段里全是「30% 概率」「60% 概率」这类模型执行不了的规则，
    和五层结构冲突。需要过渡时可以设 CHAT_INCLUDE_LEGACY_STYLE=1 附在最后，
    冲突仍以 L0/L1 为准。
    """
    if (os.getenv('CHAT_INCLUDE_LEGACY_STYLE') or '').strip().lower() not in ('1', 'true', 'yes'):
        return ''
    rows = SystemPrompt.objects.filter(title='回复').order_by('order_number')
    text = ''.join(row.prompt for row in rows).strip()
    if not text:
        return ''
    return '【补充风格（旧版，和上面冲突时以上面为准）】\n' + text


_COMPANION_EMOTIONAL_PRIMING_PAIRS: tuple[tuple[str, str, str], ...] = (
    (
        '刚开会又被领导当众挑刺，烦死了',
        '[m|angry|窝火|5|这也太不给面子了]',
        '他这也太不讲场合了吧，当着一屋子人挑刺谁能受得了，换我当场脸都挂不住',
    ),
    (
        '这阵子干啥都不顺，感觉自己好废',
        '[m|sad|心疼|4|你就是累过头了]',
        '瞎说啥呢，你平时挺靠谱的，八成是最近连轴转把人熬坏了。今晚早点收工吃顿好的缓口气吧',
    ),
)


def build_companion_priming_pairs(character, *, include_mind_tag: bool = False) -> list[tuple[str, str]]:
    """为纯闲聊推理视图构造少量真实历史对话示例；角色已有 2 组及以上自有示例时优先保真角色原声。"""
    spec = normalize_persona_spec(getattr(character, 'persona_spec', None), character)
    examples = spec.get('examples') or []
    pairs: list[tuple[str, str]] = []
    for ex in examples[:3]:
        prefix = '[m|neutral|平常|2|顺口接住] ' if include_mind_tag else ''
        pairs.append((ex['user'], f'{prefix}{ex["assistant"]}'))
    if len(examples) < 2:
        for user_text, tag, assistant_text in _COMPANION_EMOTIONAL_PRIMING_PAIRS:
            prefix = f'{tag} ' if include_mind_tag else ''
            pairs.append((user_text, f'{prefix}{assistant_text}'))
    return pairs


def build_system_prompt(friend, *, include_scene_tools: bool = True) -> str:
    """按五层顺序拼系统提示词（v2），自动区分知识顾问与日常陪伴风格。"""
    character = friend.character
    style_mode = resolve_style_mode(character)
    if style_mode == 'advisor':
        style_block = ADVISOR_STYLE.format(max_chars=max(260, reply_max_chars()))
    else:
        style_block = COMPANION_STYLE.format(max_chars=max(140, reply_max_chars()))
    blocks = [
        CORE_CONTRACT.format(name=character.name),
        style_block,
        persona_block(character),
        scene_block() if include_scene_tools else '',
        legacy_style_block(),
        state_block(getattr(friend, 'memory', ''), getattr(friend, 'session_summary', '')),
    ]
    return '\n\n'.join(block for block in blocks if block)
