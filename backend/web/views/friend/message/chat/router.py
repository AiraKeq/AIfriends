"""LangGraph 轮次任务编排路由与代码级工具规范校验模块。"""
from __future__ import annotations

from dataclasses import dataclass
import re

from langchain_core.messages import HumanMessage

from web.chat_runtime import visible_answer
from web.persona import prompt_layers_version


@dataclass(frozen=True)
class RouteDecision:
    """单轮对话的任务编排判定结果。"""

    route: str  # 'casual_plain' | 'tool_task'
    reason: str
    web_followup_turn: bool = False


_SELF_IDENTITY_STRIP_RE = re.compile(r'(?:你|我)(?:到底|究竟|到底是)?(?:是谁|是啥|叫啥|叫什么)')

_COMPANION_CUE_GROUPS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        'time_query',
        re.compile(
            r'现在几点|几点了|钟点|几月几[日号]?|今天几[号日]|明天几[号日]|星期几|周几|礼拜几|哪一天|哪一年|'
            r'当前(?:时间|日期)|(?:查|看|问)(?:一?[下遍])?(?:时间|日期|日历)|日期是多少|日期',
            re.IGNORECASE,
        ),
    ),
    (
        'memory_intent',
        re.compile(
            r'记住|别忘|帮我记|我叫|我喜欢|我讨厌|我住|生日|过敏|忌口',
            re.IGNORECASE,
        ),
    ),
    (
        'explicit_search_or_url',
        re.compile(
            r'查(?:一|查|看|下|清|找|明|到|过)|搜(?:一|搜|索|看|下|查|到)|再(?:查|搜|翻|找)|'
            r'(?:^|[\s，,。！？!?.])(?:你|请|帮我)?(?:搜|查)(?:$|[\s，,。！？!?.])|'
            r'(?:调用|使用|用)工具|看看(?:日期|时间|日历|天气|新闻)|'
            r'上网|网上|网页|全网|外网|联网|百度|必应|谷歌|google|https?://|www\.',
            re.IGNORECASE,
        ),
    ),
    (
        'kb_or_tech_doc',
        re.compile(
            r'文档|资料|手册|官网|报错|错误码|401|500|怎么实现|实现架构|程序架构|代码架构|怎么配置|什么原因|什么原理|多少钱|收费|价格',
            re.IGNORECASE,
        ),
    ),
    (
        'public_fact_or_version',
        re.compile(
            r'新闻|热搜|天气|预报|气温|下雨|台风|最新|最近(?:发生|很火|爆火|流行|刚出|新出)|很火|爆火|刚刚|'
            r'版本|发布|什么时候(?:上线|发布|出)|股价|市值|票房|冠军|评测|攻略|'
            r'是什么|是啥|啥意思|什么来头|怎么回事|干啥的|是谁|哪位|科普|真的假的|听说|网红|主播|博主|职业选手|'
            r'接口|api|sdk|rag|websocket|wsgi|asgi|mcp|cosyvoice|langgraph|aifriends|百炼|部署|'
            r'claude|gpt|gemini|openai|deepseek|qwen|bilibili|b站',
            re.IGNORECASE,
        ),
    ),
)

_ALPHANUM_CODE_RE = re.compile(r'[a-z]{2,}[\d._-]*\d', re.IGNORECASE)
_INQUIRY_CUE_RE = re.compile(
    r'[?？]|是啥|什么|怎么|怎样|如何|哪[个种台款]|多少|多久|几[个号年]|'
    r'发布|上市|更新|升级|参数|配置|支持|兼容|区别|对比|教程|攻略|评测|好用|值得|行不行|能不能|可以吗|对不对|有谁|听过',
    re.IGNORECASE,
)

_CLAIMED_INABILITY_RE = re.compile(
    r'(?:联网搜索|网上搜|全网搜|外网搜索|search_web).{0,14}(?:做不到|办不到|不支持|用不了|查不了|没法用|没有这个功能|没有权限|真做不了)'
    r'|(?:我|本鱼|人家)(?:这边)?(?:目前|暂时|真)?(?:没法|无法|不能|做不到)(?:直接)?(?:联网搜索|上网搜|实时联网|检索网页)',
    re.IGNORECASE,
)

_CLAIMED_TIME_INABILITY_RE = re.compile(
    r'(?:看不到|查不到|拿不到|没有|没法获取|缺少)(?:准确的?)?(?:实时|当前)?(?:日期|时间|钟点|日历|实时时钟)'
    r'|没有(?:个)?靠谱的?(?:实时)?时钟',
    re.IGNORECASE,
)

_CLAIMED_FRESH_SEARCH_RE = re.compile(
    r'(?:我|本鱼|人家)(?:这边)?(?:刚(?:刚)?|刚刚?|又|这(?:趟|回|次|边)又?)(?:去)?(?:联网)?(?:搜|翻|查)了(?:一下|一圈|一遍|几轮)?'
    r'|(?:我|本鱼|人家)(?:这边)?(?:新)?(?:搜|翻|查)(?:到|出来)的(?:还是|只有|依旧|全是)'
    r'|(?:这(?:趟|回)|目前)(?:我这边)?(?:新)?(?:搜|翻)出来的还是'
    r'|(?:搜|翻)了(?:几轮|半天|一圈).{0,18}(?:还是|依然|依旧)(?:只有|没(?:找到|翻着|对上))',
    re.IGNORECASE,
)


def _extract_last_human_text(state) -> str:
    msgs = state.get('messages') or []
    if not msgs or not isinstance(msgs[-1], HumanMessage):
        return ''
    last_content = msgs[-1].content
    if isinstance(last_content, str):
        return last_content
    return ''.join(b.get('text', '') for b in last_content if isinstance(b, dict))


def decide_turn_route(
    state,
    char_obj,
    style_mode: str,
    *,
    single_pass_tools: bool,
) -> RouteDecision:
    """结合 LangGraph 会话状态与结构化线索表决定本轮走纯闲聊还是工具任务通道。"""
    web_followup = bool((state.get('web_followup_ttl') or 0) > 0) or bool(state.get('web_searched_this_turn'))
    if not single_pass_tools or prompt_layers_version() == 'v1':
        return RouteDecision('tool_task', 'planner_mode', web_followup)
    if style_mode != 'companion' or char_obj is None:
        return RouteDecision('tool_task', 'advisor_or_default', web_followup)
    if state.get('kb_searched_this_turn') or state.get('kb_retried'):
        return RouteDecision('tool_task', 'kb_continuation', web_followup)
    if web_followup:
        return RouteDecision('tool_task', 'web_followup', True)
    if (state.get('steps') or 0) > 0:
        return RouteDecision('tool_task', 'multi_step_tool', False)
    if state.get('memory_decision') is not None or state.get('pending_fact'):
        return RouteDecision('tool_task', 'memory_confirm', False)

    text = _extract_last_human_text(state)
    if not text:
        return RouteDecision('tool_task', 'non_human_tail', False)

    normalized_for_cues = _SELF_IDENTITY_STRIP_RE.sub('', text)
    for reason, pattern in _COMPANION_CUE_GROUPS:
        if pattern.search(normalized_for_cues):
            return RouteDecision('tool_task', reason, False)
    # 仅包含英数设备/产品型号但无发问/求助线索的日常分享，留在轻量闲聊陪伴分支（仍保留按需挂工具兜底）
    if _ALPHANUM_CODE_RE.search(normalized_for_cues) and _INQUIRY_CUE_RE.search(normalized_for_cues):
        return RouteDecision('tool_task', 'public_fact_or_version', False)
    return RouteDecision('casual_plain', 'pure_casual', False)


def companion_uses_plain_chat(state, char_obj, style_mode: str, *, single_pass_tools: bool) -> bool:
    """兼容旧调用方：判断当前陪伴回合是否走无工具纯闲聊通道。"""
    return decide_turn_route(
        state,
        char_obj,
        style_mode,
        single_pass_tools=single_pass_tools,
    ).route == 'casual_plain'


def detect_ungrounded_search_claim(text: str) -> str:
    """检测未调用工具时回复中是否出现虚假能力否定或假装刚搜过表述。"""
    raw = (text or '').strip()
    if not raw:
        return ''
    if _CLAIMED_INABILITY_RE.search(raw):
        return 'claimed_inability_to_search'
    if _CLAIMED_TIME_INABILITY_RE.search(raw):
        return 'claimed_inability_to_get_time'
    if _CLAIMED_FRESH_SEARCH_RE.search(raw):
        return 'claimed_unexecuted_search'
    return ''


def evaluate_turn_compliance(state, ai_message) -> str:
    """校验模型无工具响应是否违反检索与工具规范；合规返回空串，违规返回原因标识。"""
    if getattr(ai_message, 'tool_calls', None) or getattr(ai_message, 'invalid_tool_calls', None):
        return ''
    if state.get('compliance_retried') or state.get('answer_ready'):
        return ''
    violation = detect_ungrounded_search_claim(visible_answer(ai_message))
    if not violation:
        return ''
    if violation == 'claimed_inability_to_get_time':
        if 'get_time' in (state.get('tool_history') or ()):
            return ''
        return violation
    if state.get('kb_searched_this_turn') or state.get('web_searched_this_turn'):
        return ''
    return violation


def build_compliance_correction_note(violation: str, pending_web_query: str = '') -> str:
    """生成 LangGraph 纠偏重入节点使用的权威修正指令。"""
    if violation == 'claimed_inability_to_search':
        return (
            '【系统校验拦截】你已挂载可用的实时联网搜索工具 search_web，绝不允许回答“做不到/不支持联网搜索”。'
            '请立刻根据用户意图直接发起 search_web 工具调用。'
        )
    if violation == 'claimed_inability_to_get_time':
        return (
            '【系统校验拦截】你已挂载可用的本地时间查询工具 get_time（且系统可提供准确时间），'
            '绝不允许声称自己看不到实时日期、没有实时时钟或让用户看自己手机。'
            '请立刻直接调用 get_time 工具获取当前日期与时间后再回答用户。'
        )
    topic_hint = f'（上一轮联网检索主题：「{pending_web_query}」）' if pending_web_query else ''
    return (
        f'【系统校验拦截】本轮你尚未调用任何 search_web 或 search_knowledge_base 工具{topic_hint}，'
        '严禁在没调用工具的情况下写“我刚搜过/我又搜了一圈/搜出来的还是…”。'
        '若用户在补充线索或追问同一事物，请立刻结合新线索构造更准确的关键词调用 search_web；'
        '若用户已经切换到完全无关的话题，请直接正常回应新话题，不要再提之前未搜到的结果。'
    )
