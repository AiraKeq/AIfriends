import asyncio
import base64
import io
import json
import os
import sys
import threading
import time
import urllib.parse
import urllib.request
import uuid
import wave

import websockets
from django.conf import settings
from django.utils.timezone import localtime, now
from langchain_core.messages import AIMessage, BaseMessageChunk, HumanMessage, SystemMessage
from langgraph.types import Command

from web.models.character import DEFAULT_VOICE_ID
from web.models.friend import Friend, FriendMessage
from web.models.knowledge import ChatTraceLog
from web.models.prompt import SystemPrompt
from web.persona import build_system_prompt as build_layered_prompt
from web.persona import prompt_layers_version
from web.views.friend.message.chat.graph import (
    RECURSION_LIMIT,
    ChatGraph,
    build_langfuse_callbacks,
    get_thread_lock,
)
from web.views.friend.message.memory.update import update_memory
from web.chat_runtime import current_turn_messages, iter_chat_events, visible_answer

DASHSCOPE_WS_URL = 'wss://dashscope.aliyuncs.com/api-ws/v1/inference'
DASHSCOPE_TTS_MODEL = 'cosyvoice-v3-flash'
TTS_SAMPLE_RATE = 24000
DEEPSEEK_VOICES = ('stella', 'tide')


async def wait_tts_started(ws):
    async with asyncio.timeout(15):
        while True:
            raw = await ws.recv()
            if isinstance(raw, bytes):
                continue
            event = (json.loads(raw).get('header') or {}).get('event')
            if event == 'task-started':
                return
            if event == 'task-failed':
                raise RuntimeError('TTS start failed')

_COSYVOICE_PREFIXES = (
    'cosyvoice-v3-plus',
    'cosyvoice-v3-flash',
    'cosyvoice-v3.5-plus',
    'cosyvoice-v3.5-flash',
)


def model_for_voice(voice_id: str) -> str:
    for prefix in _COSYVOICE_PREFIXES:
        if voice_id.startswith(prefix):
            return prefix
    return DASHSCOPE_TTS_MODEL


def build_system_prompt(friend: Friend) -> str:
    """拼系统提示词（v2 五层：契约/风格/人格/场景/动态）。

    CHAT_PROMPT_LAYERS=v1 可回退到旧的单块 prompt，方便对比和线上回滚。
    """
    if prompt_layers_version() == 'v1':
        return _build_system_prompt_legacy(friend)
    return build_layered_prompt(friend)


def _build_system_prompt_legacy(friend: Friend) -> str:
    """旧版单块 prompt：数据库『回复』提示词 + 角色性格 + 记忆 + 摘要 + 记忆规则。"""
    system_prompts = SystemPrompt.objects.filter(title='回复').order_by('order_number')
    prompt = ''.join(sp.prompt for sp in system_prompts)
    prompt += f'\n【角色性格】\n{friend.character.profile}\n'
    prompt += f'\n【用户授权记忆（已确认事实）】\n{friend.memory or "暂无"}\n'
    prompt += f'\n【近期对话摘要】\n{friend.session_summary or "暂无"}\n'
    prompt += (
        '\n【记忆规则】\n'
        '当工具返回里出现「待确认」时，说明这条信息还没有保存。'
        '你只能问用户愿不愿意让你记住，不能说「已经记住了」。\n'
    )
    return prompt


def _time_period_label(hour: int) -> str:
    if hour < 6:
        return '凌晨'
    if hour < 9:
        return '清晨'
    if hour < 12:
        return '上午'
    if hour < 14:
        return '中午'
    if hour < 18:
        return '下午'
    if hour < 22:
        return '晚上'
    return '深夜'


def build_temporal_hint(friend: Friend) -> str:
    """汇总当前本地时段与距上一条对话的时间差，避免模型丢失时间流逝感。"""
    current_dt = localtime(now())
    current_str = f'{current_dt.strftime("%Y-%m-%d %H:%M")}（{_time_period_label(current_dt.hour)}）'
    last_time = (
        FriendMessage.objects.filter(friend=friend)
        .order_by('-id')
        .values_list('create_time', flat=True)
        .first()
    )
    if not last_time:
        return f'当前本地时间：{current_str}，这是新对话的开场'
    delta_secs = max(0, int((current_dt - localtime(last_time)).total_seconds()))
    if delta_secs < 120:
        gap = '距离上一条消息不到 2 分钟（连续对话中）'
    elif delta_secs < 3600:
        gap = f'距离上一条消息已过去约 {delta_secs // 60} 分钟'
    elif delta_secs < 86400:
        gap = f'距离上一条消息已过去约 {delta_secs // 3600} 小时'
    else:
        gap = f'距离上一条消息已过去 {delta_secs // 86400} 天'
    return f'当前本地时间：{current_str}，{gap}'


def prepare_chat_run(
    friend: Friend,
    message: str,
    *,
    voice_emotion_enabled: bool = False,
    mind_monologue_enabled: bool = False,
    include_temporal: bool = False,
):
    """构建 ChatGraph 实例、输入消息与 thread 配置（含角色隔离作用域与 Langfuse 元数据）。"""
    app = ChatGraph.create_app()
    thread_id = f'friend-{friend.id}'
    turn_id = str(uuid.uuid4())
    char_scope = getattr(friend.character, 'knowledge_scope', 'hybrid_global') or 'hybrid_global'
    config = {
        'configurable': {'thread_id': thread_id},
        'recursion_limit': RECURSION_LIMIT,
        'callbacks': build_langfuse_callbacks(),
        'metadata': {
            'turn_id': turn_id,
            'langfuse_user_id': str(friend.me.user_id),
            'langfuse_session_id': thread_id,
            'langfuse_tags': ['aifriends', f'char:{friend.character_id}', f'scope:{char_scope}'],
        },
    }

    with get_thread_lock(thread_id):
        graph_state = app.get_state(config)
        has_history = bool(graph_state.values.get('messages'))

    base_inputs = {
        'turn_id': turn_id,
        'answer_ready': False,
        'kb_references': [],
        'kb_snippets': [],
        'steps': 0,
        'friend_id': friend.id,
        'character_id': friend.character_id,
        'kb_scope': char_scope,
        'kb_sources': [],
        'kb_status': None,
        'kb_searched_this_turn': False,
        'kb_results': [],
        'kb_retry_turn': False,
        'tool_history': [],
        'last_turn_trace': None,
        'voice_emotion_enabled': bool(voice_emotion_enabled),
        'mind_monologue_enabled': bool(mind_monologue_enabled),
        'temporal_hint': build_temporal_hint(friend) if include_temporal else '',
    }
    if has_history:
        inputs = {'messages': [HumanMessage(message)], **base_inputs}
    else:
        inputs = {
            'messages': [
                SystemMessage(build_system_prompt(friend)),
                HumanMessage(message),
            ],
            **base_inputs,
        }
    return app, inputs, config, thread_id


def get_pending_interrupt(app, config):
    """提取图当前挂起的确认门载荷（如有）。"""
    snapshot = app.get_state(config)
    for task in getattr(snapshot, 'tasks', ()) or ():
        for interrupt_item in getattr(task, 'interrupts', ()) or ():
            return interrupt_item.value
    return None


def record_chat_trace(
    friend: Friend,
    message: str,
    channel: str,
    latency_ms: int,
    usage: dict,
    trace_snapshot: dict | None = None,
    interrupted: bool = False,
    callbacks: list | None = None,
    turn_id=None,
    stage='chat',
    status='completed',
    timings=None,
):
    """持久化单轮对话可观测数据，便于站内看板与 Langfuse Trace 联动。"""
    try:
        snap = trace_snapshot or {}
        trace_id = ''
        for cb in callbacks or []:
            tid = getattr(cb, 'last_trace_id', None)
            if tid:
                trace_id = str(tid)
                break
        return ChatTraceLog.objects.create(
            user=friend.me,
            friend=friend,
            character=friend.character,
            channel=channel,
            turn_id=turn_id or uuid.uuid4(), stage=stage, status=status,
            usage_complete=(usage or {}).get('complete'),
            model_responses=int((usage or {}).get('model_responses', 0)),
            responses_with_usage=int((usage or {}).get('responses_with_usage', 0)),
            timings=timings or {}, kb_references=list(snap.get('kb_references') or []),
            user_query=(message or '')[:500],
            tool_calls=list(snap.get('tool_calls') or []),
            kb_status=str(snap.get('kb_status') or '')[:20],
            kb_scope=str(snap.get('kb_scope') or getattr(friend.character, 'knowledge_scope', '') or '')[:32],
            kb_sources=list(snap.get('kb_sources') or [])[:10],
            latency_ms=max(0, int(latency_ms)),
            input_tokens=int((usage or {}).get('input_tokens', 0) or 0),
            output_tokens=int((usage or {}).get('output_tokens', 0) or 0),
            total_tokens=int((usage or {}).get('total_tokens', 0) or 0),
            interrupted=bool(interrupted),
            langfuse_trace_id=trace_id[:128],
        )
    except Exception as exc:
        print(f'[trace] 记录失败：{exc}')


_SUMMARY_LOCK_GUARD = threading.Lock()
_SUMMARY_LOCKS: dict[int, threading.Lock] = {}


def _get_summary_lock(friend_id: int) -> threading.Lock:
    with _SUMMARY_LOCK_GUARD:
        lock = _SUMMARY_LOCKS.get(friend_id)
        if lock is None:
            lock = threading.Lock()
            _SUMMARY_LOCKS[friend_id] = lock
        return lock


def _run_summary_update_background(friend_id: int, revision: int, through_id: int, turn_id=None, channel='web'):
    from django.db import connections
    try:
        with _get_summary_lock(friend_id):
            latest_friend = Friend.objects.filter(pk=friend_id).first()
            if latest_friend is not None:
                update_memory(latest_friend, expected_revision=revision, through_id=through_id,
                              turn_id=turn_id, channel=channel)
    except Exception as exc:
        print(f'[memory] 后台摘要更新失败：{exc}')
    finally:
        connections.close_all()


def schedule_memory_summary_update(friend: Friend, *, turn_id=None, channel='web'):
    """每 10 轮在后台异步刷新对话摘要（不阻塞实时对话、测试环境下安全降级）。"""
    if 'test' in sys.argv:
        return
    friend.refresh_from_db(fields=['summary_revision'])
    last_message = FriendMessage.objects.filter(friend=friend).order_by('-id').values_list('id', flat=True).first()
    if last_message is None:
        return
    threading.Thread(
        target=_run_summary_update_background,
        args=(friend.id, friend.summary_revision, last_message, turn_id, channel),
        daemon=True,
    ).start()


def record_friend_message(friend: Friend, message: str, inputs: dict, full_output: str, usage: dict, *, turn_id=None, channel='web'):
    """落库单轮消息并在每 10 轮后台异步触发一次对话摘要更新（不修改授权记忆）。"""
    if not full_output:
        return
    FriendMessage.objects.create(
        turn_id=turn_id or inputs.get('turn_id'),
        friend=friend,
        user_message=message[:2000],
        input=json.dumps(
            [m.model_dump() for m in inputs['messages']],
            ensure_ascii=False,
        )[:20000],
        output=full_output[:10000],
        input_token=usage.get('input_tokens', 0),
        output_token=usage.get('output_tokens', 0),
        total_tokens=usage.get('total_tokens', 0),
    )
    friend.update_time = now()
    friend.save(update_fields=['update_time'])

    if FriendMessage.objects.filter(friend=friend).count() % 10 == 0:
        schedule_memory_summary_update(friend, turn_id=turn_id or inputs.get('turn_id'), channel=channel)


def run_bot_chat(friend: Friend, message: str) -> dict:
    """为 QQ Bot 执行一轮同步对话，返回文本、用量和中断载荷。"""
    t0 = time.perf_counter()
    app, inputs, config, thread_id = prepare_chat_run(friend, message)
    chunks = []
    full_usage = {}
    trace_snapshot = None

    with get_thread_lock(thread_id):
        for event in iter_chat_events(app, inputs, config):
            if event.get('content'):
                chunks.append(event['content'])
            if 'usage' in event:
                full_usage = event['usage']
        pending = get_pending_interrupt(app, config)
        try:
            trace_snapshot = app.get_state(config).values.get('last_turn_trace')
        except Exception:
            trace_snapshot = None

    latency_ms = int((time.perf_counter() - t0) * 1000)
    full_output = ''.join(chunks).strip()
    record_friend_message(friend, message, inputs, full_output, full_usage, channel='qqbot')
    record_chat_trace(
        friend=friend,
        message=message,
        channel='qqbot',
        latency_ms=latency_ms,
        usage=full_usage,
        trace_snapshot=trace_snapshot,
        interrupted=bool(pending),
        callbacks=config.get('callbacks'),
        turn_id=inputs.get('turn_id'),
    )
    return {
        'content': full_output,
        'usage': full_usage,
        'interrupt': pending,
    }


def resume_bot_chat(friend: Friend, approve: bool) -> dict:
    """恢复被记忆确认门暂停的对话。"""
    return resume_friend_chat(friend, approve, channel='qqbot')


def resume_friend_chat(friend: Friend, approve: bool, *, channel='web') -> dict:
    """只汇总本次恢复产生的新事件；同一确认只能消费一次。"""
    app = ChatGraph.create_app()
    thread_id = f'friend-{friend.id}'
    config = {
        'configurable': {'thread_id': thread_id},
        'recursion_limit': RECURSION_LIMIT,
        'callbacks': build_langfuse_callbacks(),
    }

    t0 = time.perf_counter()
    usage, chunks, snapshot = {}, [], {}
    turn_id = None
    try:
        with get_thread_lock(thread_id):
            before = app.get_state(config)
            if not get_pending_interrupt(app, config):
                return {'content': '', 'interrupt': None, 'error': '没有待处理的确认'}
            turn_id = before.values.get('turn_id') or str(uuid.uuid4())
            config['metadata'] = {'turn_id': turn_id, 'langfuse_session_id': thread_id,
                                  'langfuse_user_id': str(friend.me.user_id), 'stage': 'resume'}
            for event in iter_chat_events(app, Command(resume=approve), config):
                if event.get('content'):
                    chunks.append(event['content'])
                if 'usage' in event:
                    usage = event['usage']
            pending = get_pending_interrupt(app, config)
            snapshot = app.get_state(config).values.get('last_turn_trace') or {}
    except Exception:
        record_chat_trace(friend, '记忆确认恢复', channel, int((time.perf_counter()-t0)*1000), {**usage, 'complete': False},
                          turn_id=turn_id, stage='resume', status='error', callbacks=config.get('callbacks'))
        raise
    content = ''.join(chunks).strip()
    record_chat_trace(friend, '记忆确认恢复', channel, int((time.perf_counter()-t0)*1000), usage,
                      trace_snapshot=snapshot, interrupted=bool(pending), turn_id=turn_id,
                      stage='resume', callbacks=config.get('callbacks'))
    # 确认门初次暂停通常没有回答；恢复后持久化本轮的最终回答。
    humans = [m for m in before.values.get('messages', []) if isinstance(m, HumanMessage)]
    if content and humans:
        existing = FriendMessage.objects.filter(friend=friend, turn_id=turn_id).order_by('-id').first()
        if existing:
            existing.output = (existing.output + '\n' + content)[-10000:]
            existing.input_token += usage.get('input_tokens', 0)
            existing.output_token += usage.get('output_tokens', 0)
            existing.total_tokens += usage.get('total_tokens', 0)
            existing.save(update_fields=['output', 'input_token', 'output_token', 'total_tokens'])
        else:
            base = ChatTraceLog.objects.filter(friend=friend, turn_id=turn_id, stage='chat').first()
            total_usage = {k: usage.get(k, 0) + (getattr(base, k, 0) if base else 0)
                           for k in ('input_tokens', 'output_tokens', 'total_tokens')}
            record_friend_message(friend, str(humans[-1].content), {'messages': [humans[-1]], 'turn_id': turn_id},
                                  content, total_usage, channel=channel)
    return {'content': content, 'interrupt': pending, 'usage': usage, 'turn_id': turn_id}


def _pcm_to_wav_bytes(pcm_bytes: bytes, sample_rate: int = TTS_SAMPLE_RATE) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return buf.getvalue()


async def _dashscope_tts_pcm(text: str, voice_id: str) -> bytes:
    api_key = os.getenv('DASHSCOPE_API_KEY') or ''
    if not api_key:
        return b''
    headers = {'Authorization': f'Bearer {api_key}'}
    task_id = str(uuid.uuid4())
    model = model_for_voice(voice_id)
    pcm_chunks = []

    async with websockets.connect(
        DASHSCOPE_WS_URL,
        additional_headers=headers,
        open_timeout=10, close_timeout=0.25,
        max_size=None,
    ) as ws:
        await ws.send(json.dumps({
            'header': {
                'action': 'run-task',
                'task_id': task_id,
                'streaming': 'duplex',
            },
            'payload': {
                'task_group': 'audio',
                'task': 'tts',
                'function': 'SpeechSynthesizer',
                'model': model,
                'parameters': {
                    'text_type': 'PlainText',
                    'voice': voice_id,
                    'format': 'pcm',
                    'sample_rate': TTS_SAMPLE_RATE,
                },
                'input': {},
            },
        }))
        await wait_tts_started(ws)
        await ws.send(json.dumps({
            'header': {
                'action': 'continue-task',
                'task_id': task_id,
                'streaming': 'duplex',
            },
            'payload': {'input': {'text': text}},
        }))
        await ws.send(json.dumps({
            'header': {
                'action': 'finish-task',
                'task_id': task_id,
                'streaming': 'duplex',
            },
            'payload': {'input': {}},
        }))

        async for msg in ws:
            if isinstance(msg, bytes):
                pcm_chunks.append(msg)
                continue
            try:
                event = (json.loads(msg).get('header') or {}).get('event')
            except Exception:
                continue
            if event in ('task-finished', 'task-failed'):
                break

    return b''.join(pcm_chunks)


def _gptsovits_tts_wav(text: str) -> bytes:
    base_url = settings.GPT_SOVITS_API_URL
    ref_audio = (os.getenv('GPT_SOVITS_REF_AUDIO') or '').strip()
    if not base_url or not ref_audio:
        return b''

    payload = {
        'text': text,
        'text_lang': os.getenv('GPT_SOVITS_TEXT_LANG', 'zh'),
        'ref_audio_path': ref_audio,
        'prompt_text': os.getenv('GPT_SOVITS_PROMPT_TEXT', ''),
        'prompt_lang': os.getenv('GPT_SOVITS_PROMPT_LANG', 'zh'),
        'media_type': 'wav',
        'streaming_mode': False,
    }
    req = urllib.request.Request(
        f'{base_url}/tts',
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def synthesize_wav_base64(text: str, friend: Friend) -> str | None:
    """按配置尝试合成 WAV 音频（Base64），失败时静默降级返回 None。"""
    clean_text = (text or '').strip()
    if not clean_text:
        return None

    voice_obj = getattr(friend.character, 'voice', None)
    voice_id = voice_obj.voice_id if voice_obj else DEFAULT_VOICE_ID

    try:
        if settings.GPT_SOVITS_API_URL and (os.getenv('GPT_SOVITS_REF_AUDIO') or '').strip():
            wav_bytes = _gptsovits_tts_wav(clean_text)
            if wav_bytes:
                return base64.b64encode(wav_bytes).decode('ascii')

        if voice_id not in DEEPSEEK_VOICES and os.getenv('DASHSCOPE_API_KEY'):
            pcm = asyncio.run(_dashscope_tts_pcm(clean_text, voice_id))
            if pcm:
                return base64.b64encode(_pcm_to_wav_bytes(pcm)).decode('ascii')
    except Exception as exc:
        print(f'[bot-tts] 合成失败，降级为纯文字：{exc}')
    return None
