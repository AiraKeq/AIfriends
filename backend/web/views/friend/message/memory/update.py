from django.db.models import Max
from django.utils.timezone import localtime, now
from langchain_core.messages import HumanMessage, SystemMessage
import time
from web.chat_runtime import collect_usage
from web.chat_safety import (
    ALL_REFUSAL_TEMPLATES,
    contains_unsafe_language,
    is_prompt_override_attack,
    sanitize_memory_lines,
)
from web.memory_store import archive_friend_episode
from web.views.friend.message.chat.voice_emotion import strip_mind_prefix

from web.models.friend import Friend, FriendMessage
from web.models.prompt import SystemPrompt
from web.views.friend.message.memory.graph import MemoryGraph


def _filter_safe_messages(messages):
    safe = []
    for m in messages:
        if (
            contains_unsafe_language(m.user_message)
            or is_prompt_override_attack(m.user_message)
            or contains_unsafe_language(m.output)
            or (m.output or '').strip() in ALL_REFUSAL_TEMPLATES
        ):
            continue
        safe.append(m)
    return safe


def _format_episode_highlight(messages) -> str:
    """将当前批次的安全对话压缩为保留细节实体与约定的片段档案，存入海量记忆池。"""
    safe = _filter_safe_messages(messages)
    if not safe:
        return ''
    ts_str = localtime(safe[-1].create_time).strftime('%Y-%m-%d %H:%M')
    lines = [f'【{ts_str} 历史对话片段】']
    budget = 1850
    used = len(lines[0])
    for m in safe:
        u = ' '.join((m.user_message or '').split())[:105]
        raw_out = (m.output or '').strip()
        if raw_out:
            raw_out, _emo, _mind = strip_mind_prefix(raw_out)
        a = ' '.join(raw_out.split())[:90]
        if not (u or a):
            continue
        row = f'用户：{u}｜回应：{a}'
        if used + len(row) + 1 > budget:
            break
        lines.append(row)
        used += len(row) + 1
    return '\n'.join(lines) if len(lines) > 1 else ''


def create_system_message():
    system_prompts = SystemPrompt.objects.filter(title='记忆').order_by('order_number')
    prompt = ''.join(sp.prompt for sp in system_prompts)
    return SystemMessage(prompt)


def create_human_message(friend, *, messages=None):
    prompt = f'【已有对话摘要】\n{friend.session_summary or "暂无"}\n'
    prompt += '【最近对话】\n'
    if messages is None:
        messages = list(FriendMessage.objects.filter(friend=friend).order_by('-id')[:10])
        messages.reverse()
    for m in _filter_safe_messages(messages):
        prompt += f'user: {m.user_message}\n'
        prompt += f'ai: {m.output}\n'
    return HumanMessage(prompt)


def update_memory(friend, *, expected_revision=None, through_id=None, turn_id=None, channel='web'):
    """调用记忆图，把「已有摘要 + 最近对话」压成稳定对话摘要写入 Friend.session_summary，并将本段对话归档进海量记忆池。

    注意：绝不修改或覆盖 Friend.memory（后者严格仅存用户确认门授权的个人事实）。
    """
    friend = Friend.objects.get(pk=friend.pk)
    if expected_revision is not None and friend.summary_revision != expected_revision:
        return False
    revision = friend.summary_revision
    if through_id is None:
        through_id = FriendMessage.objects.filter(friend=friend).aggregate(value=Max('id'))['value'] or 0
    if through_id <= friend.summary_message_id:
        return False
    messages = list(FriendMessage.objects.filter(
        friend=friend, id__gt=friend.summary_message_id, id__lte=through_id,
    ).order_by('-id')[:10])
    messages.reverse()
    if not messages:
        return False
    app = MemoryGraph.create_app()

    inputs = {
        'messages': [
            create_system_message(),
            create_human_message(friend, messages=messages),
        ]
    }

    from web.views.friend.message.chat.service import record_chat_trace
    t0 = time.perf_counter()
    try:
        res = app.invoke(inputs, config={'metadata': {'turn_id': str(turn_id or ''), 'stage': 'summary'}}) if turn_id else app.invoke(inputs)
    except Exception:
        record_chat_trace(friend, '后台摘要', channel, int((time.perf_counter()-t0)*1000), {},
                          turn_id=turn_id, stage='summary', status='error')
        raise
    usage = collect_usage([res['messages'][-1]])
    record_chat_trace(friend, '后台摘要', channel, int((time.perf_counter()-t0)*1000), usage,
                      turn_id=turn_id, stage='summary')
    summary = sanitize_memory_lines((res['messages'][-1].content or '').strip()[:5000])
    if not summary:
        return False
    # 原子比较修订号：用户清空或其他任务先写入后，旧结果不能覆盖新状态。
    updated = bool(Friend.objects.filter(
        pk=friend.pk, summary_revision=revision, summary_message_id=friend.summary_message_id,
    ).update(
        session_summary=summary, summary_message_id=messages[-1].id, update_time=now(),
    ))
    if updated:
        episode_text = _format_episode_highlight(messages)
        if episode_text:
            archive_friend_episode(friend, episode_text, source_message_id=messages[-1].id)
    return updated
