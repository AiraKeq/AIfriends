import asyncio
import base64
import io
import json
import os
import time
import urllib.parse
import urllib.request
import uuid
import wave

import websockets
from django.conf import settings
from django.utils.timezone import now
from langchain_core.messages import AIMessage, BaseMessageChunk, HumanMessage, SystemMessage
from langgraph.types import Command

from web.models.character import DEFAULT_VOICE_ID
from web.models.friend import Friend, FriendMessage
from web.models.knowledge import ChatTraceLog
from web.models.prompt import SystemPrompt
from web.views.friend.message.chat.graph import (
    RECURSION_LIMIT,
    ChatGraph,
    build_langfuse_callbacks,
    get_thread_lock,
)
from web.views.friend.message.memory.update import update_memory

DASHSCOPE_WS_URL = 'wss://dashscope.aliyuncs.com/api-ws/v1/inference'
DASHSCOPE_TTS_MODEL = 'cosyvoice-v3-flash'
TTS_SAMPLE_RATE = 24000
DEEPSEEK_VOICES = ('stella', 'tide')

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
    """拼系统提示词：数据库里的『回复』提示词 + 角色性格 + 长期记忆 + 记忆规则。"""
    system_prompts = SystemPrompt.objects.filter(title='回复').order_by('order_number')
    prompt = ''.join(sp.prompt for sp in system_prompts)
    prompt += f'\n【角色性格】\n{friend.character.profile}\n'
    prompt += f'\n【长期记忆】\n{friend.memory or "暂无"}\n'
    prompt += (
        '\n【记忆规则】\n'
        '当工具返回里出现「待确认」时，说明这条信息还没有保存。'
        '你只能问用户愿不愿意让你记住，不能说「已经记住了」。\n'
    )
    return prompt


def prepare_chat_run(friend: Friend, message: str):
    """构建 ChatGraph 实例、输入消息与 thread 配置（含角色隔离作用域与 Langfuse 元数据）。"""
    app = ChatGraph.create_app()
    thread_id = f'friend-{friend.id}'
    char_scope = getattr(friend.character, 'knowledge_scope', 'hybrid_global') or 'hybrid_global'
    config = {
        'configurable': {'thread_id': thread_id},
        'recursion_limit': RECURSION_LIMIT,
        'callbacks': build_langfuse_callbacks(),
        'metadata': {
            'langfuse_user_id': str(friend.me.user_id),
            'langfuse_session_id': thread_id,
            'langfuse_tags': ['aifriends', f'char:{friend.character_id}', f'scope:{char_scope}'],
        },
    }

    with get_thread_lock(thread_id):
        graph_state = app.get_state(config)
        has_history = bool(graph_state.values.get('messages'))

    base_inputs = {
        'steps': 0,
        'friend_id': friend.id,
        'character_id': friend.character_id,
        'kb_scope': char_scope,
        'kb_sources': [],
        'tool_history': [],
        'last_turn_trace': None,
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
        ChatTraceLog.objects.create(
            user=friend.me,
            friend=friend,
            character=friend.character,
            channel=channel,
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


def record_friend_message(friend: Friend, message: str, inputs: dict, full_output: str, usage: dict):
    """落库单轮消息并在每 10 轮触发一次长期记忆整理。"""
    if not full_output:
        return
    FriendMessage.objects.create(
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
        try:
            update_memory(friend)
        except Exception as exc:
            print(f'[memory] 更新失败：{exc}')


def run_bot_chat(friend: Friend, message: str) -> dict:
    """为 QQ Bot 执行一轮同步对话，返回文本、用量和中断载荷。"""
    t0 = time.perf_counter()
    app, inputs, config, thread_id = prepare_chat_run(friend, message)
    chunks = []
    full_usage = {}
    trace_snapshot = None

    with get_thread_lock(thread_id):
        for msg, _metadata in app.stream(inputs, stream_mode='messages', config=config):
            if isinstance(msg, BaseMessageChunk):
                if msg.content:
                    chunks.append(msg.content)
                if getattr(msg, 'usage_metadata', None):
                    full_usage = msg.usage_metadata
        pending = get_pending_interrupt(app, config)
        try:
            trace_snapshot = app.get_state(config).values.get('last_turn_trace')
        except Exception:
            trace_snapshot = None

    latency_ms = int((time.perf_counter() - t0) * 1000)
    full_output = ''.join(chunks).strip()
    record_friend_message(friend, message, inputs, full_output, full_usage)
    record_chat_trace(
        friend=friend,
        message=message,
        channel='qqbot',
        latency_ms=latency_ms,
        usage=full_usage,
        trace_snapshot=trace_snapshot,
        interrupted=bool(pending),
        callbacks=config.get('callbacks'),
    )
    return {
        'content': full_output,
        'usage': full_usage,
        'interrupt': pending,
    }


def resume_bot_chat(friend: Friend, approve: bool) -> dict:
    """恢复被记忆确认门暂停的对话。"""
    app = ChatGraph.create_app()
    thread_id = f'friend-{friend.id}'
    config = {
        'configurable': {'thread_id': thread_id},
        'recursion_limit': RECURSION_LIMIT,
        'callbacks': build_langfuse_callbacks(),
    }

    with get_thread_lock(thread_id):
        result = app.invoke(Command(resume=approve), config=config)
        pending = get_pending_interrupt(app, config)

    messages = result.get('messages') or []
    ai_messages = [
        m for m in messages
        if isinstance(m, AIMessage) and (m.content or '').strip()
    ]
    content = ai_messages[-1].content.strip() if ai_messages else ''
    return {
        'content': content,
        'interrupt': pending,
    }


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

    try:
        if settings.GPT_SOVITS_API_URL and (os.getenv('GPT_SOVITS_REF_AUDIO') or '').strip():
            wav_bytes = _gptsovits_tts_wav(clean_text)
            if wav_bytes:
                return base64.b64encode(wav_bytes).decode('ascii')

        voice_obj = getattr(friend.character, 'voice', None)
        voice_id = voice_obj.voice_id if voice_obj else DEFAULT_VOICE_ID
        if voice_id not in DEEPSEEK_VOICES and os.getenv('DASHSCOPE_API_KEY'):
            pcm = asyncio.run(_dashscope_tts_pcm(clean_text, voice_id))
            if pcm:
                return base64.b64encode(_pcm_to_wav_bytes(pcm)).decode('ascii')
    except Exception as exc:
        print(f'[bot-tts] 合成失败，降级为纯文字：{exc}')
    return None
