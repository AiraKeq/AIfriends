"""推理上下文组装模块：五层人设热同步、记忆注入、上下文裁剪与回复收尾。"""
import json
import re
from types import SimpleNamespace

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from web.chat_context import trim_messages_for_inference
from web.chat_runtime import visible_answer
from web.chat_safety import filter_safe_history_messages, sanitize_memory_lines, sanitize_model_output
from web.models.friend import Friend
from web.persona import (
    build_companion_priming_pairs,
    normalize_persona_spec,
    prompt_layers_version,
    resolve_style_mode,
)
from web.views.friend.message.chat.grounding import KB_GROUNDING_RULES
from web.views.friend.message.chat.tools import dedupe_current_turn_kb_messages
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
    '你有 get_time（查时间）、search_knowledge_base（查知识库）、'
    'save_memory（登记用户信息）三个工具。\n'
    '1. 只要用户询问任何事实、产品、文档、收费、日期、日程等客观问题，'
    '必须先触发 search_knowledge_base 工具调用，不要凭印象回答。\n'
    '2. 角色人设里“禁止使用括号、符号或像客服”的要求仅针对最终给用户的口语回复；'
    '触发工具调用时必须正常输出结构化工具请求，严禁只用文字说“搜索中”“我查一下”假装检索。\n'
    '3. 日常寒暄、纯闲聊、心情倾诉或吐槽（即使带有报错/工作名词，只要不是向你查询资料文档）不要调用知识库工具。'
)
_TOOL_PRIORITY_TAIL = (
    '【再次强调：工具调用格式】用户问资料性、事实性问题'
    '（包括产品介绍、收费方式、日程日期）时，必须直接输出工具调用请求调用 '
    'search_knowledge_base，调用前不要输出“搜索中”“我查一下”等过渡文字。'
)
_COMPANION_TOOL_FOOTER = (
    '【需要查时间、资料或记事时】\n'
    '你有 get_time、search_knowledge_base、save_memory 三个工具。'
    '仅当用户明确询问准确钟点日期、要查文档或产品资料、或明确让你记住个人信息时，再静默发起工具调用（调用时正文必须完全留空，不要先写过渡文字或 `[m|...]`）。'
    '日常寒暄、倾诉心情、吐槽工作等纯聊天场景直接以熟人身份回复，不要分析也不要查资料。'
)
_COMPANION_TOOL_CUE_RE = re.compile(
    r'现在几点|几点了|钟点|今天几号|明天几号|星期几|周几|礼拜几|哪一天|当前(?:时间|日期)|查一下时间|'
    r'记住|别忘|帮我记|我叫|我喜欢|我讨厌|我住|生日|过敏|忌口|'
    r'查一|搜一|找一|文档|资料|手册|官网|报错|错误码|401|500|怎么实现|怎么配置|什么原因|什么原理|多少钱|收费|'
    r'接口|api|sdk|rag|websocket|cosyvoice|langgraph|aifriends|百炼|部署',
    re.IGNORECASE,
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


def companion_uses_plain_chat(state, char_obj, style_mode: str, *, single_pass_tools: bool) -> bool:
    """纯陪伴闲聊不挂载工具 schema 与后端规则墙，只在存在明确工具意图或流程延续时接入工具。"""
    if not single_pass_tools or prompt_layers_version() == 'v1':
        return False
    if style_mode != 'companion' or char_obj is None:
        return False
    if (
        state.get('kb_searched_this_turn')
        or state.get('kb_retried')
        or (state.get('steps') or 0) > 0
        or state.get('memory_decision') is not None
        or state.get('pending_fact')
    ):
        return False
    msgs = state.get('messages') or []
    if not msgs or not isinstance(msgs[-1], HumanMessage):
        return False
    last_content = msgs[-1].content
    text = last_content if isinstance(last_content, str) else ''.join(
        b.get('text', '') for b in last_content if isinstance(b, dict)
    )
    return not bool(_COMPANION_TOOL_CUE_RE.search(text or ''))


_IDENTITY_QUERY_RE = re.compile(r'你是谁|你叫(?:啥|什么)|怎么称呼你|自我介绍|认识一下')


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


def build_casual_system_notes(state) -> str:
    """组装陪伴闲聊场景下的时间感知、极短消息接话提示、身份回应提示与心理独白/语音情绪指令。"""
    notes: list[str] = []
    if state.get('temporal_hint'):
        notes.append(f'【时间背景】{state["temporal_hint"]}。')
    user_text = _last_user_text(state)
    if user_text and _IDENTITY_QUERY_RE.search(user_text):
        notes.append('【身份回应】对方在问你是谁，请自然报出你的名字（如“我叫……”），之后继续对话直接用“我”当主语。')
    else:
        notes.append('【自称规范】日常自己说话一律只用“我”当主语，不需要用自己的名字当主语，也禁止“我+名字”双主语。')
    short_len = _last_user_meaningful_len(state)
    if short_len is not None and 0 < short_len <= 6:
        notes.append(
            '【短消息接话】对方刚才只回了很短的几个字。请不要用“那挺好/挺好/还行/不错”等生硬评价或“我这边”起手，'
            '也别在结尾抛泛泛反问；直接只用“我”作主语，顺着角色当下的心情和生活细节自然接住。'
        )
    if state.get('mind_monologue_enabled'):
        prev_mood = state.get('affective_state')
        if prev_mood:
            notes.append(f'【当前情绪惯性】上一轮结束时情绪状态：{json.dumps(prev_mood, ensure_ascii=False)}。')
        notes.append(MIND_MONOLOGUE_PROMPT_INSTRUCTION)
    elif state.get('voice_emotion_enabled'):
        notes.append(VOICE_EMOTION_PROMPT_INSTRUCTION)
    return '\n\n'.join(notes)


def context_limit_answer() -> AIMessage:
    """返回超出推理上下文预算时的确定性提示消息。"""
    return AIMessage(
        content='这轮内容或检索资料过长，暂时无法在上下文预算内处理。请缩短问题或将资料分成几部分再试。',
        additional_kwargs={'deterministic': True, 'reason': 'context_budget'},
    )


def build_reply_instruction(state, base_instruction: str) -> str:
    """将阶段提示与情绪惯性/内心独白指令拼接为本轮尾部 SystemMessage。"""
    parts = [base_instruction]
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
    """提取单轮结束时的只读可观测快照（工具、检索作用域与命中出处）。"""
    return {
        'tool_calls': list(state.get('tool_history') or []),
        'kb_status': override_status if override_status is not None else (state.get('kb_status') or ''),
        'kb_scope': state.get('kb_scope') or '',
        'kb_sources': list(state.get('kb_sources') or []),
        'kb_results': list(state.get('kb_results') or []),
        'kb_references': list(state.get('kb_references') or []),
        'kb_snippets': list(state.get('kb_snippets') or []),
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
                friend_obj.memory,
                friend_obj.session_summary,
            )
        if state.get('character_id') is not None and prompt_layers_version() != 'v1' and style_mode == 'companion':
            if '【需要查时间、资料或记事时】' not in first_content:
                first_content = f'{first_content}\n\n{_COMPANION_TOOL_FOOTER}'
        elif '【最高优先级规则：工具调用优先于角色扮演】' not in first_content:
            first_content = f'{_TOOL_PRIORITY_TOP}\n\n{first_content}\n\n{_TOOL_PRIORITY_TAIL}'
        invoke_messages[0] = SystemMessage(content=first_content)
        return invoke_messages

    base_sys = f'{_TOOL_PRIORITY_TOP}\n\n{_TOOL_PRIORITY_TAIL}'
    if friend_obj is not None:
        base_sys = refresh_system_memory_sections(
            base_sys,
            friend_obj.memory,
            friend_obj.session_summary,
        )
    invoke_messages.insert(0, SystemMessage(content=base_sys))
    return invoke_messages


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
    max_turns: int,
    token_budget: int,
) -> list[BaseMessage]:
    """构造单次模型推理的输入消息序列并按上下文预算裁剪。"""
    invoke_messages = filter_safe_history_messages(state['messages'] if messages is None else messages)
    friend_obj, char_obj, style_mode = resolve_state_context(state)
    char_name = getattr(char_obj, 'name', '') or ''
    char_spec = getattr(char_obj, 'persona_spec', None) or {}

    if casual_plain and char_obj is not None and prompt_layers_version() != 'v1':
        target_friend = friend_obj or SimpleNamespace(character=char_obj, memory='', session_summary='')
        unified_sys = build_layered_prompt_fn(target_friend, include_scene_tools=False)
        inline_notes = build_casual_system_notes(state)
        if inline_notes:
            unified_sys = f'{unified_sys}\n\n{inline_notes}'
        history_msgs = [m for m in invoke_messages if not isinstance(m, SystemMessage)]
        priming_msgs: list[BaseMessage] = []
        # 全轮次持续锚定角色自有对话示例，防止第3轮之后退化为通用AI客服腔
        for u_text, a_text in build_companion_priming_pairs(
            char_obj,
            include_mind_tag=bool(state.get('mind_monologue_enabled')),
        ):
            priming_msgs.append(HumanMessage(content=u_text))
            priming_msgs.append(AIMessage(content=a_text))
        assembled = [SystemMessage(content=unified_sys), *priming_msgs, *history_msgs]
        return trim_messages_for_inference(
            assembled,
            max_turns=max_turns,
            token_budget=max(1, token_budget),
        )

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
            f'上一轮你已经就用户的问题{pending_hint}追问过文档名或关键词。'
            '本轮分三种情况处理：'
            '① 用户提供了新线索 → 调用 search_knowledge_base 再查一次；'
            '② 用户明确要求直接回答、不再补充资料 → 用当前角色口吻自然说明资料里没有这部分，'
            '若按通用理解回答须直白标明不是来自对方资料；'
            '③ 用户转移了话题（问的是别的事）→ 不要再提原问题，'
            '直接像平常一样回应新话题，不要套用降级话术。'
        )))
    if state.get('temporal_hint'):
        invoke_messages.append(SystemMessage(content=(
            f'【时间感知】{state["temporal_hint"]}。'
            '当前日期与时间差已直接提供在此，普通闲聊和日期估算不要调用 get_time；'
            '若距离上次对话间隔较久、在饭点或深夜，请用生活口吻自然带出时间感（例如“这么晚还没吃？”“都忙到这会儿了”），不要像电子表一样冷冰冰报精确钟点。'
        )))
    if instruction:
        invoke_messages.append(SystemMessage(content=instruction))

    invoke_messages = dedupe_current_turn_kb_messages(invoke_messages)
    final_messages = with_grounding_rules_fn(invoke_messages)
    rag_hit = any(
        isinstance(m, SystemMessage) and m.content == KB_GROUNDING_RULES
        for m in final_messages[len(invoke_messages):]
    )
    if rag_hit and (state.get('mind_monologue_enabled') or state.get('voice_emotion_enabled') or state.get('temporal_hint')):
        spec = normalize_persona_spec(char_spec) if char_spec else {}
        tone = '、'.join(spec.get('tone') or []) or '自然口语'
        forbidden = '；'.join(spec.get('forbidden') or []) or '禁用AI客服腔'
        address_hint = f'；称呼对方：{spec["address"]}' if spec.get('address') else ''
        who = f'「{char_name}」' if char_name else '当前角色'
        final_messages.append(SystemMessage(content=(
            f'【人设口吻保真】上述证据与引用规范只约束事实准确性与来源标注；'
            f'转述口吻仍须保持{who}的人设（语气：{tone}{address_hint}；禁区：{forbidden}），'
            '说清重点和出处后保留角色平时的熟人口气，不要变成冷冰冰的客服、电报或说明书。'
        )))

    return trim_messages_for_inference(
        final_messages,
        max_turns=max_turns,
        token_budget=max(1, token_budget - schema_reserve),
    )
