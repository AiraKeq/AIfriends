"""推理上下文组装模块：五层人设热同步、记忆注入、上下文裁剪与回复收尾。"""
import json
import re
from types import SimpleNamespace

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage

from web.chat_context import ContextBudgetExceeded, message_token_upper_bound, trim_messages_for_inference
from web.chat_runtime import visible_answer
from web.chat_safety import filter_safe_history_messages, sanitize_memory_lines, sanitize_model_output
from web.memory_store import get_prompt_core_memory_text, retrieve_relevant_memories, select_core_l4_facts
from web.models.friend import Friend
from web.persona import (
    build_companion_priming_pairs,
    normalize_persona_spec,
    prompt_layers_version,
    resolve_style_mode,
)
from web.views.friend.message.chat.grounding import KB_GROUNDING_RULES
from web.views.friend.message.chat.router import (
    build_compliance_correction_note,
    companion_uses_plain_chat,
    decide_turn_route,
)
from web.views.friend.message.chat.tools import dedupe_current_turn_tool_messages
from web.views.friend.message.chat.voice_emotion import (
    MIND_MONOLOGUE_PROMPT_INSTRUCTION,
    VOICE_EMOTION_PROMPT_INSTRUCTION,
    collect_character_aliases,
    sanitize_reply_opener,
    strip_mind_prefix,
)

_MEMORY_SECTION_RE = re.compile(
    r'\n【(?:长期记忆|用户授权记忆（已确认事实）)】\n.*?(?=\n【|\Z)',
    re.DOTALL,
)
_SUMMARY_SECTION_RE = re.compile(
    r'\n【近期对话摘要】\n.*?(?=\n【|\Z)',
    re.DOTALL,
)

_TOOL_PRIORITY_TOP = (
    '【最高优先级规则：工具调用优先于角色扮演】\n'
    '你有 get_time（查时间）、search_knowledge_base（查本地知识库文档）、'
    'search_web（实时联网搜索公网新闻/天气/新产品或陌生概念/公开资料）、save_memory（登记用户信息）四个工具。\n'
    '1. 问实时新闻、天气、热搜、陌生版本号/产品/外部公开事实时，或用户让你上网搜/查查看时，优先调用 search_web 联网搜索（严禁只翻本地库，更绝不要说“我不能联网/做不到联网搜索”）；只有明确询问本项目文档、上传手册或私有资料时，再调用 search_knowledge_base。\n'
    '2. 角色人设里“禁止使用括号、符号或像客服”的要求仅针对最终给用户的口语回复；'
    '触发工具调用时必须正常输出结构化工具请求，严禁只用文字说“搜索中”“我查一下”假装检索。\n'
    '3. 日常寒暄、纯闲聊、心情倾诉或吐槽（即使带有报错/工作名词，只要不是向你查询资料文档或实时公开消息）不要调用检索工具。'
)
_TOOL_PRIORITY_TAIL = (
    '【再次强调：工具调用格式】用户问内部资料性问题时调用 search_knowledge_base；'
    '问实时新闻/天气/陌生产品或概念、或用户让你上网搜/再查查时直接调用 search_web 联网搜索（绝不可声称自己不支持联网），调用前不要输出“搜索中”“我查一下”等过渡文字。'
)
_COMPANION_TOOL_FOOTER = (
    '【需要查时间、资料、联网或记事时】'
    '你可按需静默调用 get_time、search_knowledge_base、search_web、save_memory（调工具时正文与标签留空，不谎称不能联网或看不到时间）；纯聊天直接以角色入戏回复。'
)


def _format_temporal_note(temporal_hint: str, style_mode: str) -> str:
    """统一组装时间感知提示：区分顾问档与陪伴档，并明确跨小时/隔天禁止乱用「刚」。"""
    if style_mode == 'advisor':
        return (
            f'【时间背景】{temporal_hint}。'
            '当前日期与时间仅作时效参考；除非用户明确询问时间，否则不要主动寒暄时间、熬夜或吃饭。'
        )
    return (
        f'【时间感知】{temporal_hint}。'
        '如果距离上一条消息已经过去数小时或隔了天，回顾上次话题时要用「之前 / 昨晚 / 今天」，绝不能用「刚 / 刚才」，'
        '更不要编造自己没聊天时在干嘛；当对方明确询问现在几点、今天几号或几月几日时，可直接结合此处日期回答或调用 get_time 核对；'
        '普通闲聊不必刻意报精确钟点，仅在凌晨、饭点或久违重逢时自然带出时间感即可。'
    )


def refresh_system_memory_sections(
    system_content: str,
    memory_text: str | None,
    summary_text: str | None,
) -> str:
    """在推理视图中动态注入最新『用户授权事实』与『近期对话摘要』，不修改存档首条 SystemMessage。"""
    mem_val = sanitize_memory_lines(memory_text) or '暂无'
    sum_val = sanitize_memory_lines(summary_text) or '暂无'
    mem_block = f'\n【用户授权记忆（已确认事实）】\n{mem_val}'
    sum_block = f'\n【近期对话摘要】\n{sum_val}'

    updated = system_content or ''
    if _MEMORY_SECTION_RE.search(updated):
        updated = _MEMORY_SECTION_RE.sub(mem_block, updated, count=1)
    else:
        updated = f'{updated.rstrip()}{mem_block}'

    if _SUMMARY_SECTION_RE.search(updated):
        updated = _SUMMARY_SECTION_RE.sub(sum_block, updated, count=1)
    else:
        updated = f'{updated.rstrip()}{sum_block}'

    return updated


def resolve_state_context(state):
    """从会话状态解析最新 Friend、Character 实例以及回答模式（companion/advisor）。"""
    friend_obj = None
    char_obj = None
    try:
        if state.get('friend_id'):
            friend_obj = (
                Friend.objects.select_related('character')
                .filter(pk=state.get('friend_id'))
                .first()
            )
            if friend_obj is not None:
                char_obj = friend_obj.character
        elif state.get('character_id'):
            from web.models.character import Character
            char_obj = Character.objects.filter(pk=state.get('character_id')).first()
    except Exception:
        pass
    style_mode = resolve_style_mode(char_obj) if char_obj is not None else 'companion'
    return friend_obj, char_obj, style_mode


_IDENTITY_QUERY_RE = re.compile(r'你是谁|你叫(?:啥|什么)|怎么称呼你|自我介绍|认识一下')
_PLAIN_DIRECT_MODE_RE = re.compile(
    r'别演了|不要演|别装了|说人话|正常说话|直接说(?:吧|重点|原因|结果|结论|就行|好了)?|换回普通(?:语气|模式)',
    re.IGNORECASE,
)
_PLAIN_DIRECT_MODE_INSTRUCTION = (
    '【直接回答模式】对方要求「别演了 / 直接说」。请立刻暂时收起角色腔与玩梗，'
    '用普通、直白、清晰的助手口吻直接把事实、步骤或结论说清楚（代码、路径、报错和数字严格精确，不限日常短句字数）；'
    '回答完毕后可在结尾用很轻的一句话问对方接下来要不要转回平时说话方式。'
)


def wants_plain_direct_mode(state) -> bool:
    """判断用户本轮是否明确要求暂收角色扮演、切回普通直白语气。"""
    text = _last_user_text(state)
    return bool(text and _PLAIN_DIRECT_MODE_RE.search(text))


def _last_user_text(state) -> str:
    msgs = state.get('messages') or []
    for msg in reversed(msgs):
        if isinstance(msg, HumanMessage):
            raw = msg.content if isinstance(msg.content, str) else ''.join(
                b.get('text', '') for b in msg.content if isinstance(b, dict)
            )
            return raw or ''
    return ''


def _last_user_meaningful_len(state) -> int | None:
    raw = _last_user_text(state)
    return len(re.sub(r'[，,。\.！!？?、\s~～…]', '', raw)) if raw else None


def build_static_casual_notes(state) -> str:
    """构造前缀缓存安全的静态陪伴指令块（不含时间、心情或消息长度等易变内容）。"""
    if wants_plain_direct_mode(state):
        return _PLAIN_DIRECT_MODE_INSTRUCTION
    notes: list[str] = [
        (
            '【按需可用工具】你仍挂载着 get_time、search_web、search_knowledge_base、save_memory；'
            '纯闲聊直接入戏回话，只在查时间、上网搜/查档案细节（或核对背景设定详情）时静默调工具。'
        ),
        (
            '【角色沉浸思考】内部思考时请以角色第一人称直觉简短入戏感受当下与说话动机，'
            '不做冗长条框分析，想到感觉后立刻用角色自己的视角开口。'
        ),
    ]
    if state.get('mind_monologue_enabled'):
        notes.append(MIND_MONOLOGUE_PROMPT_INSTRUCTION)
    elif state.get('voice_emotion_enabled'):
        notes.append(VOICE_EMOTION_PROMPT_INSTRUCTION)
    return '\n\n'.join(notes)


def build_dynamic_casual_tail_notes(state) -> str:
    """构造放到消息列表末尾的本轮动态状态块，保护首条 SystemMessage 命中 DeepSeek 前缀缓存。"""
    if wants_plain_direct_mode(state):
        return ''
    notes: list[str] = []
    if state.get('temporal_hint'):
        notes.append(_format_temporal_note(state['temporal_hint'], 'companion'))
    user_text = _last_user_text(state)
    if user_text and _IDENTITY_QUERY_RE.search(user_text):
        notes.append('【身份回应】对方在问你是谁，请自然报出名字（如“我叫……”），之后用“我”当主语。')
    short_len = _last_user_meaningful_len(state)
    if short_len is not None and 0 < short_len <= 6:
        notes.append(
            '【短消息接话】对方只发了几个字，请顺着当前角色性格与心情灵动接住，不用“那挺好/还行”等干瘪词或二选一客服问卷。'
        )
    if state.get('mind_monologue_enabled') and state.get('affective_state'):
        notes.append(f'【当前情绪惯性】上一轮结束时情绪状态：{json.dumps(state["affective_state"], ensure_ascii=False)}。')
    return '\n\n'.join(notes)


def build_casual_system_notes(state) -> str:
    """组装陪伴闲聊场景下的完整系统附注（静态核心规则 + 本轮动态提示）。"""
    parts = [build_static_casual_notes(state), build_dynamic_casual_tail_notes(state)]
    return '\n\n'.join(p for p in parts if p)


def context_limit_answer() -> AIMessage:
    """返回超出推理上下文预算时的确定性提示消息。"""
    return AIMessage(
        content='这轮内容或检索资料过长，暂时无法在上下文预算内处理。请缩短问题或将资料分成几部分再试。',
        additional_kwargs={'deterministic': True, 'reason': 'context_budget'},
    )


def build_reply_instruction(state, base_instruction: str) -> str:
    """将阶段提示与情绪惯性/内心独白指令拼接为本轮尾部 SystemMessage。"""
    parts = [base_instruction]
    if wants_plain_direct_mode(state):
        parts.append(_PLAIN_DIRECT_MODE_INSTRUCTION)
        return '\n\n'.join(parts)
    if state.get('mind_monologue_enabled'):
        prev_mood = state.get('affective_state')
        if prev_mood:
            parts.append(f'【当前情绪惯性】上一轮结束时情绪状态：{json.dumps(prev_mood, ensure_ascii=False)}。')
        parts.append(MIND_MONOLOGUE_PROMPT_INSTRUCTION)
    elif state.get('voice_emotion_enabled'):
        parts.append(VOICE_EMOTION_PROMPT_INSTRUCTION)
    return '\n\n'.join(parts)


def finalize_reply(state, res):
    """剥离模型输出首部的心理独白/情绪标签，并清洗生硬短词与双主语叠词。"""
    if getattr(res, 'tool_calls', None) or getattr(res, 'invalid_tool_calls', None):
        return res, None
    raw_text = visible_answer(res)
    mind = None
    if state.get('mind_monologue_enabled') or state.get('voice_emotion_enabled'):
        raw_text, _emo, mind = strip_mind_prefix(raw_text)
    _, char_obj, _ = resolve_state_context(state)
    clean = sanitize_reply_opener(raw_text, self_aliases=collect_character_aliases(char_obj))
    clean, safety_blocked = sanitize_model_output(clean)
    if safety_blocked:
        mind = None
    if clean != res.content:
        res = res.model_copy(update={'content': clean})
    return res, mind


def turn_trace_snapshot(state, override_status: str | None = None) -> dict:
    """提取单轮结束时的只读可观测快照（工具、编排路由、检索作用域与命中出处）。"""
    return {
        'task_route': state.get('task_route') or '',
        'route_reason': state.get('task_route_reason') or '',
        'compliance_retried': bool(state.get('compliance_retried')),
        'tool_calls': list(state.get('tool_history') or []),
        'kb_status': override_status if override_status is not None else (state.get('kb_status') or ''),
        'kb_scope': state.get('kb_scope') or '',
        'kb_sources': list(state.get('kb_sources') or []),
        'kb_results': list(state.get('kb_results') or []),
        'kb_references': list(state.get('kb_references') or []),
        'kb_snippets': list(state.get('kb_snippets') or []),
        'style_examples': list(state.get('style_examples') or []),
        'recalled_memories': list(state.get('recalled_memories') or []),
    }


def _sync_system_message(
    invoke_messages: list[BaseMessage],
    state,
    friend_obj,
    style_mode: str,
    *,
    build_layered_prompt_fn,
) -> list[BaseMessage]:
    """在推理视图中实时热同步五层最新提示词与记忆快照，不篡改检查点原始历史。"""
    use_layered = friend_obj is not None and prompt_layers_version() != 'v1'
    if use_layered:
        fresh_prompt = build_layered_prompt_fn(friend_obj)
        if style_mode == 'advisor':
            wrapped = f'{_TOOL_PRIORITY_TOP}\n\n{fresh_prompt}\n\n{_TOOL_PRIORITY_TAIL}'
        else:
            wrapped = f'{fresh_prompt}\n\n{_COMPANION_TOOL_FOOTER}'
        if invoke_messages and isinstance(invoke_messages[0], SystemMessage):
            invoke_messages[0] = SystemMessage(content=wrapped)
        else:
            invoke_messages.insert(0, SystemMessage(content=wrapped))
        return invoke_messages

    if invoke_messages and isinstance(invoke_messages[0], SystemMessage):
        first_content = invoke_messages[0].content or ''
        if friend_obj is not None:
            first_content = refresh_system_memory_sections(
                first_content,
                get_prompt_core_memory_text(friend_obj),
                friend_obj.session_summary,
            )
        if state.get('character_id') is not None and prompt_layers_version() != 'v1' and style_mode == 'companion':
            if '【需要查时间、资料、联网或记事时】' not in first_content:
                first_content = f'{first_content}\n\n{_COMPANION_TOOL_FOOTER}'
        elif '【最高优先级规则：工具调用优先于角色扮演】' not in first_content:
            first_content = f'{_TOOL_PRIORITY_TOP}\n\n{first_content}\n\n{_TOOL_PRIORITY_TAIL}'
        invoke_messages[0] = SystemMessage(content=first_content)
        return invoke_messages

    base_sys = f'{_TOOL_PRIORITY_TOP}\n\n{_TOOL_PRIORITY_TAIL}'
    if friend_obj is not None:
        base_sys = refresh_system_memory_sections(
            base_sys,
            get_prompt_core_memory_text(friend_obj),
            friend_obj.session_summary,
        )
    invoke_messages.insert(0, SystemMessage(content=base_sys))
    return invoke_messages


def _turn_kb_hit_is_character_only(messages) -> bool:
    """判断本轮知识库检索命中片段是否全部来自角色专属档案（排除全局公共手册）。"""
    turn = []
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            break
        turn.append(msg)
    calls = {
        call['id']: call.get('name')
        for msg in turn if isinstance(msg, AIMessage)
        for call in (getattr(msg, 'tool_calls', None) or [])
    }
    saw_hit = False
    for msg in turn:
        if not isinstance(msg, ToolMessage):
            continue
        if (calls.get(msg.tool_call_id) or msg.name) != 'search_knowledge_base':
            continue
        try:
            payload = json.loads(msg.content)
        except (TypeError, ValueError):
            continue
        if not isinstance(payload, dict) or payload.get('status') != 'hit':
            continue
        passages = payload.get('passages') or []
        if not passages:
            continue
        saw_hit = True
        for p in passages:
            if not isinstance(p, dict):
                return False
            cid = str(p.get('character_id') or '').strip()
            if not cid or cid == 'global':
                return False
    return saw_hit


_KB_PAIR_RE = re.compile(
    r'(?:^|\n)[-\s]*用户(?:说)?\s*[:：]\s*[「“]?([^\n」”]+)[」”]?\s*\n\s*[^\n:：]{1,18}(?:回|答|说)?\s*[:：]\s*[「“]?([^\n」”]+)[」”]?'
)


def _extract_dialogue_pairs_from_examples(examples: list[dict], *, limit: int = 2) -> list[tuple[str, str]]:
    """从角色知识库示例文本里抽取出真实的「用户 -> 角色」多轮示范对，用于增强多轮口吻锚定。"""
    pairs: list[tuple[str, str]] = []
    seen_users: set[str] = set()
    for ex in examples:
        content = (ex.get('content') or '').strip()
        if not content:
            continue
        for u_raw, a_raw in _KB_PAIR_RE.findall(content):
            u = u_raw.strip()
            a = a_raw.strip()
            if u and a and u not in seen_users:
                seen_users.add(u)
                pairs.append((u, a))
                if len(pairs) >= limit:
                    return pairs
    return pairs


_DSH_ROLE_IMMERSION_MARKER = (
    '\n\n【角色沉浸要求】在你的思考过程（<think>标签内）中，请遵守以下规则：\n'
    '1. 请以角色第一人称进行内心独白，用括号包裹内心活动，例如"（心想：……）"或"(内心OS：……)"\n'
    '2. 用第一人称描写角色的内心感受，例如"我心想""我觉得""我暗自"等\n'
    '3. 思考内容应沉浸在角色中，通过内心独白分析剧情和规划回复'
)
_DATE_WEEKDAY_RE = re.compile(r'(\d{4}[-年]\d{1,2}[-月]\d{1,2}日?)(?:[^\n]*?(星期[一二三四五六日天]|周[一二三四五六日天]))?')


def _format_cold_date_reminder(temporal_hint: str) -> str:
    """对齐 DSH latest-reminder：只提供纯日期与星期背景，绝不注入具体钟点以免诱发凌晨说教。"""
    hint = (temporal_hint or '').strip()
    if not hint:
        return ''
    m = _DATE_WEEKDAY_RE.search(hint)
    if not m:
        return ''
    date_part = m.group(1).replace('年', '-').replace('月', '-').replace('日', '')
    weekday = (m.group(2) or '').replace('周', '星期')
    return f'【当前日期】{date_part} {weekday}'.strip()


def build_dsh_companion_system_prompt(friend_obj, *, temporal_hint: str = '') -> str:
    """构建真·DSH 极简纯净陪伴系统提示词：去除了繁琐禁令、工具念经、防瞎编说教与 [m|...] 标签税。"""
    from web.persona import persona_block, state_block

    char_obj = friend_obj.character
    char_name = getattr(char_obj, 'name', '') or '当前角色'
    blocks = [
        (
            f'你正在扮演角色「{char_name}」。人之间的交流是带有情感的，请完全以角色自身的性格、称呼、口癖与视角'
            '和对方自然对话。拒绝“作为一个AI”“总而言之”“还有什么可以帮你的”等客服或总结腔；'
            '不写动作括号（如（微笑）或*歪头*）与 Markdown 列表，保持顺畅、真诚、有温度且适合朗读的口语；'
            '遇到对方失落难过时，顺着角色本来的温柔陪伴接住，不摆辅导员或家长架子说教，也不每句都用“……还是……？”二选一问句收尾。'
        ),
        persona_block(char_obj),
        state_block(get_prompt_core_memory_text(friend_obj), getattr(friend_obj, 'session_summary', '')),
    ]
    cold_date = _format_cold_date_reminder(temporal_hint)
    if cold_date:
        blocks.append(cold_date)
    return '\n\n'.join(b for b in blocks if b)


def _format_recalled_memories(memories: list[dict]) -> str:
    if not memories:
        return ''
    lines = ['【与当前话题相关的长期记忆召回（属于已核实的用户过往事实或共同经历，请自然承接回答，切勿误说“我没记住”或装作初次见面）】']
    for item in memories:
        tag = '已确认事实' if item.get('kind') == 'fact' else '过往对话片段'
        date_prefix = f'{item["created_at"]} ' if item.get('created_at') else ''
        lines.append(f'- [{date_prefix}{tag}] {str(item.get("content") or "").strip()}')
    return '\n'.join(lines)


def _collect_tail_recalled_memories(
    friend_obj,
    invoke_messages: list[BaseMessage],
    query: str,
    recalled_memories_out: list[dict] | None,
) -> str:
    """从海量记忆池按当前发言召回相关但尚未在 L4 或近几轮直接出现的长期记忆，放入末尾保护前缀缓存。"""
    if friend_obj is None or not query:
        return ''
    core_lines, _ = select_core_l4_facts(friend_obj)
    prior_msgs = invoke_messages[:-1] if (invoke_messages and isinstance(invoke_messages[-1], HumanMessage)) else invoke_messages
    recent_texts = tuple(_message_text(m) for m in prior_msgs[-6:])
    recalled = retrieve_relevant_memories(
        friend_obj,
        query,
        k=4,
        exclude_contents=set(core_lines),
        recent_texts=recent_texts,
    )
    if not recalled:
        return ''
    if recalled_memories_out is not None:
        for item in recalled:
            content = str(item.get('content') or '').strip()
            recalled_memories_out.append({
                'kind': item.get('kind') or 'fact',
                'content': content[:160] + ('...' if len(content) > 160 else ''),
                'pinned': bool(item.get('pinned')),
                'created_at': item.get('created_at') or '',
                'distance': item.get('distance'),
                'bm25_score': item.get('bm25_score'),
            })
    return _format_recalled_memories(recalled)


def _format_prefetched_style_examples(
    char_name: str,
    examples: list[dict],
    *,
    dynamic_tail: str = '',
    recalled_memory_note: str = '',
) -> SystemMessage | None:
    sections: list[str] = []
    if dynamic_tail:
        sections.append(dynamic_tail)
    if recalled_memory_note:
        sections.append(recalled_memory_note)
    if examples:
        who = f'「{char_name}」' if char_name else '当前角色'
        lines = [
            f'【角色知识库说话示例参考（完全融入{who}口吻与灵动神采）】',
            f'以下是{who}专属设定库中最贴近本轮语境的原声/说话示例：',
        ]
        for idx, ex in enumerate(examples[:2], start=1):
            sec = f'（{ex["section"]}）' if ex.get('section') else ''
            lines.append(f'[{idx}]{sec} {ex.get("content", "").strip()}')
        lines.append(
            '融入方式：自然吸收上面的语气、称呼、俏皮感与意象节奏用第一人称接话，不要报“资料/示例里说”或来源标注。'
        )
        sections.append('\n'.join(lines))
    if not sections:
        return None
    return SystemMessage(content='\n\n'.join(sections))


def _record_style_references(style_examples_out: list[dict] | None, examples: list[dict]) -> None:
    if style_examples_out is None or not examples:
        return
    for ex in examples[:2]:
        excerpt = (ex.get('content') or '').strip()
        style_examples_out.append({
            'source': ex.get('source') or '角色专属档案',
            'section': ex.get('section') or '',
            'excerpt': excerpt[:140] + ('...' if len(excerpt) > 140 else ''),
        })


def _message_text(msg: BaseMessage) -> str:
    content = getattr(msg, 'content', '')
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return ''.join(b.get('text', '') for b in content if isinstance(b, dict))
    return str(content or '')


def _last_human_query(messages) -> str:
    for msg in reversed(messages or ()):
        if isinstance(msg, HumanMessage):
            return _message_text(msg).strip()
    return ''


def _attach_dsh_immersion_marker(msgs: list[BaseMessage]) -> list[BaseMessage]:
    """在首条真实用户消息末尾注入 DSH 原生【角色沉浸要求】，保证首条 SystemMessage 命中前缀缓存。"""
    if any(isinstance(m, HumanMessage) and '【角色沉浸要求】' in _message_text(m) for m in msgs):
        return list(msgs)
    out = list(msgs)
    for idx, msg in enumerate(out):
        if isinstance(msg, HumanMessage):
            if isinstance(msg.content, str):
                out[idx] = msg.model_copy(update={'content': f'{msg.content}{_DSH_ROLE_IMMERSION_MARKER}'})
            elif isinstance(msg.content, list):
                out[idx] = msg.model_copy(update={
                    'content': [*msg.content, {'type': 'text', 'text': _DSH_ROLE_IMMERSION_MARKER}],
                })
            break
    return out


def build_inference_messages(
    state,
    messages=None,
    *,
    allow_retry_hint: bool = True,
    instruction: str | None = None,
    casual_plain: bool = False,
    schema_reserve: int = 0,
    build_layered_prompt_fn,
    with_grounding_rules_fn,
    prefetch_style_examples_fn=None,
    style_examples_out: list[dict] | None = None,
    recalled_memories_out: list[dict] | None = None,
    max_turns: int,
    token_budget: int,
) -> list[BaseMessage]:
    """构造单次模型推理的输入消息序列并按上下文预算裁剪。"""
    invoke_messages = filter_safe_history_messages(state['messages'] if messages is None else messages)
    friend_obj, char_obj, style_mode = resolve_state_context(state)
    char_name = getattr(char_obj, 'name', '') or ''
    char_spec = getattr(char_obj, 'persona_spec', None) or {}
    last_user_query = _last_human_query(invoke_messages)

    plain_direct = wants_plain_direct_mode(state)
    recalled_memory_note = (
        _collect_tail_recalled_memories(friend_obj, invoke_messages, last_user_query, recalled_memories_out)
        if allow_retry_hint
        else ''
    )
    dsh_companion = casual_plain and style_mode == 'companion' and not plain_direct
    if casual_plain and char_obj is not None and prompt_layers_version() != 'v1':
        target_friend = friend_obj or SimpleNamespace(character=char_obj, memory='', session_summary='')
        if dsh_companion:
            unified_sys = build_dsh_companion_system_prompt(
                target_friend,
                temporal_hint=state.get('temporal_hint') or '',
            )
            dynamic_tail = ''
        else:
            unified_sys = build_layered_prompt_fn(target_friend, include_scene_tools=False)
            static_notes = build_static_casual_notes(state)
            if static_notes:
                unified_sys = f'{unified_sys}\n\n{static_notes}'
            dynamic_tail = build_dynamic_casual_tail_notes(state)
        raw_history = [m for m in invoke_messages if not isinstance(m, SystemMessage)]
        history_msgs = _attach_dsh_immersion_marker(raw_history) if dsh_companion else raw_history
        priming_msgs: list[BaseMessage] = []
        # 静态锚定角色自有对话示例（前置保真且不破坏历史前缀缓存）
        if not plain_direct:
            for u_text, a_text in build_companion_priming_pairs(
                char_obj,
                include_mind_tag=bool(not dsh_companion and state.get('mind_monologue_enabled')),
            ):
                priming_msgs.append(HumanMessage(content=u_text))
                priming_msgs.append(AIMessage(content=a_text))
        style_examples: list[dict] = []
        kb_dialogue_msgs: list[BaseMessage] = []
        if not plain_direct and style_mode == 'companion' and prefetch_style_examples_fn is not None and last_user_query:
            style_examples = prefetch_style_examples_fn(state, last_user_query) or []
            _record_style_references(style_examples_out, style_examples)
            if not priming_msgs and style_examples:
                for u_text, a_text in _extract_dialogue_pairs_from_examples(style_examples, limit=2):
                    prefix = (
                        '[m|happy|灵动|3|顺着人设自然接话] '
                        if (not dsh_companion and state.get('mind_monologue_enabled'))
                        else ''
                    )
                    kb_dialogue_msgs.append(HumanMessage(content=u_text))
                    kb_dialogue_msgs.append(AIMessage(content=f'{prefix}{a_text}'))
        style_note_msg = _format_prefetched_style_examples(
            char_name,
            style_examples,
            dynamic_tail=dynamic_tail,
            recalled_memory_note=recalled_memory_note,
        )
        tail_extra_msgs: list[BaseMessage] = [*kb_dialogue_msgs]
        style_reserve = (
            message_token_upper_bound([*tail_extra_msgs, *([style_note_msg] if style_note_msg is not None else [])]) - 8
            if (tail_extra_msgs or style_note_msg is not None)
            else 0
        )
        effective_budget = max(1, token_budget - schema_reserve)

        def _with_immersion_on_history(trimmed_msgs: list[BaseMessage]) -> list[BaseMessage]:
            if not dsh_companion or not trimmed_msgs:
                return list(trimmed_msgs)
            return [trimmed_msgs[0], *_attach_dsh_immersion_marker(trimmed_msgs[1:])]

        def _assemble_with_tail(trimmed_msgs: list[BaseMessage], *, prefix_msgs: list[BaseMessage] = ()) -> list[BaseMessage]:
            # 将动态抽取的 kb 对话锚点放在历史之后、当前用户输入之前，兼顾前缀缓存稳定性与近期角色口吻保真
            normalized = _with_immersion_on_history(trimmed_msgs)
            hist_part = list(normalized[1:]) if normalized else []
            head = [normalized[0], *prefix_msgs] if normalized else [*prefix_msgs]
            if kb_dialogue_msgs and hist_part and isinstance(hist_part[-1], HumanMessage):
                assembled = [*head, *hist_part[:-1], *kb_dialogue_msgs, hist_part[-1]]
            else:
                assembled = [*head, *hist_part]
            if style_note_msg is not None:
                assembled.append(style_note_msg)
            return assembled

        if priming_msgs:
            priming_budget = max(0, message_token_upper_bound(priming_msgs) - 16)
            if effective_budget > priming_budget + max(0, style_reserve):
                try:
                    trimmed = trim_messages_for_inference(
                        [SystemMessage(content=unified_sys), *history_msgs],
                        max_turns=max_turns,
                        token_budget=effective_budget - priming_budget - max(0, style_reserve),
                    )
                    candidate = _assemble_with_tail(trimmed, prefix_msgs=priming_msgs)
                    if message_token_upper_bound(candidate) <= effective_budget:
                        return candidate
                except ContextBudgetExceeded:
                    pass
        if (style_note_msg is not None or kb_dialogue_msgs) and effective_budget > max(0, style_reserve):
            try:
                trimmed_base = trim_messages_for_inference(
                    [SystemMessage(content=unified_sys), *history_msgs],
                    max_turns=max_turns,
                    token_budget=effective_budget - max(0, style_reserve),
                )
                candidate = _assemble_with_tail(trimmed_base)
                if message_token_upper_bound(candidate) <= effective_budget:
                    return candidate
            except ContextBudgetExceeded:
                pass
        return _with_immersion_on_history(trim_messages_for_inference(
            [SystemMessage(content=unified_sys), *history_msgs],
            max_turns=max_turns,
            token_budget=effective_budget,
        ))

    invoke_messages = _sync_system_message(
        invoke_messages,
        state,
        friend_obj,
        style_mode,
        build_layered_prompt_fn=build_layered_prompt_fn,
    )

    if allow_retry_hint and state.get('kb_retried') and not state.get('kb_searched_this_turn'):
        pending_query = (state.get('kb_pending_query') or '').strip()
        pending_hint = f'（原问题：「{pending_query}」）' if pending_query else ''
        invoke_messages.append(SystemMessage(content=(
            f'上一轮你在本地知识库就用户的问题{pending_hint}未直接命中。'
            '本轮分四种情况处理：'
            '① 用户提供了新的本地文档线索 → 调用 search_knowledge_base 再查一次；'
            '② 用户明确要求联网搜索/上网查，或该问题本就属于互联网公开信息/外部产品或版本 → 立即改调 search_web 联网搜索，绝不要说“做不到联网搜索”；'
            '③ 用户明确要求直接回答、不再补充资料 → 用当前角色口吻自然说明资料里没有这部分，'
            '若按通用理解回答须直白标明不是来自对方资料；'
            '④ 用户转移了话题（问的是别的事）→ 不要再提原问题，'
            '直接像平常一样回应新话题，不要套用降级话术。'
        )))
    if allow_retry_hint and state.get('web_followup_turn') and not state.get('web_searched_this_turn'):
        web_topic = (state.get('web_pending_query') or '').strip()
        web_topic_hint = f'（上一轮联网检索关键词：「{web_topic}」）' if web_topic else ''
        invoke_messages.append(SystemMessage(content=(
            f'上一轮你刚使用 search_web 做过联网搜索{web_topic_hint}。'
            '本轮分三种情况处理：'
            '① 用户在补充新线索、别名、领域细节或追问同一事物 → 必须把原主题词与本轮新线索组合成更精准的关键词，'
            '重新调用 search_web 搜索（绝不可不调工具就顺着上文写“我又搜了一遍还是没找到”）；'
            '② 用户只是承接上一轮已核实结果发表感想、无需新资料 → 直接自然回应；'
            '③ 用户已明显切换为无关日常话题 → 直接像平常一样聊天，不要再提之前未搜到的内容。'
        )))
    if state.get('compliance_retried') and state.get('compliance_retry_reason'):
        invoke_messages.append(SystemMessage(content=build_compliance_correction_note(
            state.get('compliance_retry_reason') or '',
            state.get('web_pending_query') or '',
        )))
    if state.get('temporal_hint'):
        invoke_messages.append(SystemMessage(content=_format_temporal_note(state['temporal_hint'], style_mode)))
    if instruction:
        invoke_messages.append(SystemMessage(content=instruction))
    elif plain_direct:
        invoke_messages.append(SystemMessage(content=_PLAIN_DIRECT_MODE_INSTRUCTION))

    invoke_messages = dedupe_current_turn_tool_messages(invoke_messages)
    final_messages = with_grounding_rules_fn(invoke_messages)
    rag_hit = any(
        isinstance(m, SystemMessage) and m.content == KB_GROUNDING_RULES
        for m in final_messages[len(invoke_messages):]
    )
    memory_injected = False
    if rag_hit:
        spec = normalize_persona_spec(char_spec) if char_spec else {}
        tone = '、'.join(spec.get('tone') or []) or ('直奔重点、高信息密度' if style_mode == 'advisor' else '自然口语')
        forbidden = '；'.join(spec.get('forbidden') or []) or '禁用AI客服腔'
        who = f'「{char_name}」' if char_name else '当前角色'
        if style_mode == 'advisor':
            final_messages.append(SystemMessage(content=(
                f'【高信息密度输出】上述证据与引用规范约束事实准确性与来源标注。'
                f'请保持{who}干练直白的顾问风格（语气：{tone}；禁区：{forbidden}）：'
                '首句直接回答用户核心问题，紧接着只保留关键节点、组件、参数阈值与边界条件，'
                '去掉开场垫话、无关模块铺陈和客套反问，说完即止并另起一行标明来源。'
            )))
        else:
            address_hint = f'；称呼对方：{spec["address"]}' if spec.get('address') else ''
            if _turn_kb_hit_is_character_only(invoke_messages):
                final_messages.append(SystemMessage(content=(
                    f'【角色专属档案回忆】上述检索命中的是{who}自己的专属人设、背景经历或原作台词档案。'
                    '事实准确、只说片段里确实提到的内容、未提及不编造的底线仍然严格生效；'
                    f'但口吻上请彻底内化成你自己的经历、记忆与声线（语气：{tone}{address_hint}；禁区：{forbidden}）：'
                    '1) 用第一人称自然聊出来，禁止出现“我看到的资料里说”“根据百科/档案”或末尾附加（来源：《文件名》·小节名）；'
                    '2) 若片段里包含你的原作台词、口癖、意象或说话节奏，顺着那种风格自然表达，不要整段死板背诵原文。'
                )))
            else:
                final_messages.append(SystemMessage(content=(
                    f'【人设口吻保真】上述证据与引用规范只约束事实准确性与来源标注；'
                    f'转述口吻仍须保持{who}的人设（语气：{tone}{address_hint}；禁区：{forbidden}），'
                    '说清重点和出处后保留角色平时的熟人口气，不要变成冷冰冰的客服、电报或说明书。'
                )))
    elif not plain_direct and style_mode == 'companion' and prefetch_style_examples_fn is not None and last_user_query:
        style_examples = prefetch_style_examples_fn(state, last_user_query) or []
        _record_style_references(style_examples_out, style_examples)
        style_note_msg = _format_prefetched_style_examples(
            char_name,
            style_examples,
            recalled_memory_note=recalled_memory_note,
        )
        if style_note_msg is not None:
            final_messages.append(style_note_msg)
            memory_injected = True
    if recalled_memory_note and not memory_injected:
        final_messages.append(SystemMessage(content=recalled_memory_note))

    return trim_messages_for_inference(
        final_messages,
        max_turns=max_turns,
        token_budget=max(1, token_budget - schema_reserve),
    )
