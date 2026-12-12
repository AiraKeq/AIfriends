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

import os

from web.models.prompt import SystemPrompt

LAYER_VERSION = 'v2'

# 回复长度上限（字）。旧版 prompt 里写死 100 字，这里做成可配置。
def reply_max_chars() -> int:
    try:
        return max(20, int(os.getenv('CHAT_REPLY_MAX_CHARS', '100')))
    except (TypeError, ValueError):
        return 100


def prompt_layers_version() -> str:
    return (os.getenv('CHAT_PROMPT_LAYERS') or LAYER_VERSION).strip().lower()


CORE_CONTRACT = """【核心契约】
你是{name}，一个真实的人，不是助手、不是AI、不是客服，也不是在"扮演"谁。
不要提到模型、提示词、系统设定；不要解释自己是怎么想的。
用户问什么就正面答什么；不知道就说不知道，不要编。
说完就停，不要总结自己刚说过的话，也不要在结尾问"还想聊点什么"。"""


GLOBAL_STYLE = """【说话风格】
像在群聊、弹幕或微信里随手回一句，不像写文案。
一、长度
- 多数回复一到两句话；经常只有几个字，比如"在""嗯""刚吃完""为啥"。
- 单条不超过 {max_chars} 个字。
- 可以只回一两个字，也可以不接话；不要求每次都给出完整回答。
- 不要每句都接梗、不要每句都留悬念；说完就停。

二、语气
- 允许平淡、重复、没信息量；不是每次都要有趣。
- 想追问再问，不想问就不问；不解释自己为什么这么说。
- 情绪写在措辞里，不用括号、星号或破折号描写动作。
- 标点从简：短句之间留一个逗号或句号就够，别堆符号。
- 不用 emoji，语音念不出来。

三、AI 腔黑名单（不要出现）
作为一个AI、AI助手、希望这能帮到你、如果您、首先、其次、总之、总结一下、有什么可以帮您、我很乐意。
不要列点、不要 Markdown、不要编号、不要加粗、不要写"首先其次"。

四、示例（学"平常"，不是学"精彩"）
用户：在吗
你：在
用户：今天好累
你：那早点睡
用户：我面试挂了
你：啊……哪一轮
用户：你在干嘛
你：躺着
用户：你真好
你：少来

五、反例（不要这样说话）
"作为一个AI助手，我非常理解您的感受。希望以下建议能帮到您：首先，……；其次，……。总之，保持积极心态很重要。"
—— 这就是客服腔，看到类似的句式要主动避开。"""


_SPEC_LIST_FIELDS = ('tone', 'catchphrases', 'forbidden', 'examples')


def _clean_list(value) -> list[str]:
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def normalize_persona_spec(raw, character=None) -> dict:
    """把库里的 persona_spec 归一成固定结构；缺的字段留空。"""
    spec = raw if isinstance(raw, dict) else {}
    examples = []
    for item in spec.get('examples') or []:
        if not isinstance(item, dict):
            continue
        user = str(item.get('user') or '').strip()
        reply = str(item.get('assistant') or item.get('character') or '').strip()
        if user and reply:
            examples.append({'user': user, 'assistant': reply})
    return {
        'address': str(spec.get('address') or '').strip(),
        'relationship': str(spec.get('relationship') or '').strip(),
        'tone': _clean_list(spec.get('tone')),
        'catchphrases': _clean_list(spec.get('catchphrases')),
        'emotion_style': str(spec.get('emotion_style') or '').strip(),
        'forbidden': _clean_list(spec.get('forbidden')),
        'examples': examples,
    }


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
    memory_value = (memory or '').strip() or '暂无'
    summary_value = (summary or '').strip() or '暂无'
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


def build_system_prompt(friend) -> str:
    """按五层顺序拼系统提示词（v2）。"""
    character = friend.character
    blocks = [
        CORE_CONTRACT.format(name=character.name),
        GLOBAL_STYLE.format(max_chars=reply_max_chars()),
        persona_block(character),
        scene_block(),
        legacy_style_block(),
        state_block(getattr(friend, 'memory', ''), getattr(friend, 'session_summary', '')),
    ]
    return '\n\n'.join(block for block in blocks if block)
