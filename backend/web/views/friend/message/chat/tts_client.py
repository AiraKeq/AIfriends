"""统一的语音合成客户端（网页双工 SSE 流式 + QQ Bot 整段 WAV 合成）。"""
from __future__ import annotations

import asyncio
import base64
from contextlib import AsyncExitStack
import io
import json
import os
from queue import Empty
import re
import uuid
import wave

import websockets

from web.models.character import DEFAULT_VOICE_ID
from web.views.friend.message.chat.voice_emotion import is_cloned_voice

DASHSCOPE_WS_URL = 'wss://dashscope.aliyuncs.com/api-ws/v1/inference'
DASHSCOPE_TTS_MODEL = 'cosyvoice-v3-flash'
TTS_SAMPLE_RATE = 24000
DEEPSEEK_VOICES = ('stella', 'tide')
_TTS_ORNAMENT_RE = re.compile(r'\*[^*\n]{1,24}\*|[♪♫🎵🎶]+|\*\*?|__|`')


def sanitize_tts_text(text: str) -> str:
    """剥离音乐符、轻量星号动作描写与 Markdown 装饰符号，保留纯粹可朗读文本送入语音合成。"""
    return _TTS_ORNAMENT_RE.sub('', str(text or '')).strip()

_COSYVOICE_PREFIXES = (
    'cosyvoice-v3-plus',
    'cosyvoice-v3-flash',
    'cosyvoice-v3.5-plus',
    'cosyvoice-v3.5-flash',
)


def model_for_voice(voice_id: str) -> str:
    """从 voice_id 前缀推断匹配的 CosyVoice 模型名。"""
    for prefix in _COSYVOICE_PREFIXES:
        if (voice_id or '').startswith(prefix):
            return prefix
    return DASHSCOPE_TTS_MODEL


def should_flush_tts_chunk(buffer: str, *, first_chunk: bool = False) -> bool:
    """判断流式文本缓冲是否应推送给 TTS；首句达短句逗号或省略号停顿即提前发包降低首音延迟。"""
    if not buffer:
        return False
    if len(buffer) >= 48 or any(ch in buffer for ch in '。！？!?\n'):
        return True
    if first_chunk and len(buffer) >= 6:
        if any(ch in buffer for ch in '，、；：,') or '……' in buffer:
            return True
    return False


def dashscope_run_task_payload(
    task_id: str,
    model: str,
    voice_id: str,
    *,
    emotion: str | None = None,
) -> dict:
    from web.views.friend.message.chat.voice_emotion import resolve_voice_tts_params

    params = {
        'text_type': 'PlainText',
        'voice': voice_id,
        'format': 'pcm',
        'sample_rate': TTS_SAMPLE_RATE,
        **resolve_voice_tts_params(emotion, model, voice_id=voice_id),
    }
    return {
        'header': {'action': 'run-task', 'task_id': task_id, 'streaming': 'duplex'},
        'payload': {
            'task_group': 'audio',
            'task': 'tts',
            'function': 'SpeechSynthesizer',
            'model': model,
            'parameters': params,
            'input': {},
        },
    }


def dashscope_text_payload(task_id: str, text: str) -> dict:
    return {
        'header': {'action': 'continue-task', 'task_id': task_id, 'streaming': 'duplex'},
        'payload': {'input': {'text': sanitize_tts_text(text) or text}},
    }


def dashscope_finish_payload(task_id: str) -> dict:
    return {
        'header': {'action': 'finish-task', 'task_id': task_id, 'streaming': 'duplex'},
        'payload': {'input': {}},
    }


async def wait_tts_started(ws) -> None:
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


def _queue_head_is_sentinel(text_q) -> bool:
    """无阻塞检查队列首元素是否为结束哨兵 None，避免确认门或空回复提前触发 TTS 任务。"""
    if hasattr(text_q, 'peek_nowait'):
        has_item, value = text_q.peek_nowait()
        return has_item and value is None
    return False


async def next_text_chunk(text_q, *, peek: bool = False):
    """事件唤醒式读取可取消队列（兼容轻量测试假队列），避免 20ms 轮询引入额外首音延迟。"""
    while True:
        text_q.run.check()
        try:
            if peek:
                if text_q.empty():
                    raise Empty
                return text_q.peek()
            return text_q.get_nowait()
        except Empty:
            if hasattr(text_q, 'register_async_waiter'):
                loop = asyncio.get_running_loop()
                wake_event = asyncio.Event()
                text_q.register_async_waiter(loop, wake_event)
                try:
                    if not text_q.empty():
                        continue
                    try:
                        await asyncio.wait_for(wake_event.wait(), timeout=0.05)
                    except TimeoutError:
                        pass
                finally:
                    text_q.unregister_async_waiter(wake_event)
            else:
                await asyncio.sleep(0.02)


async def drain_text_queue(text_q) -> None:
    """TTS 不可用时读空队列，确保生成线程/收尾哨兵不会阻塞。"""
    while not text_q.sentinel_received:
        text = await next_text_chunk(text_q)
        if text is None:
            break


async def run_duplex_pair(sender, receiver) -> None:
    tx, rx = asyncio.create_task(sender), asyncio.create_task(receiver)
    try:
        await asyncio.wait({tx, rx}, return_when=asyncio.FIRST_COMPLETED)
        if rx.done():
            await rx
            if not tx.done():
                raise RuntimeError('TTS closed before text completed')
        await tx
        await rx
    finally:
        for task in (tx, rx):
            if not task.done():
                task.cancel()
        await asyncio.gather(tx, rx, return_exceptions=True)


async def stream_dashscope_tts(text_q, out_q, voice: str, *, connect_fn=None, dbg=None) -> None:
    api_key = os.getenv('DASHSCOPE_API_KEY') or ''
    headers = {'Authorization': f'Bearer {api_key}'}
    connector = connect_fn or websockets.connect
    log = dbg or (lambda _msg: None)

    async def open_ws():
        try:
            return await connector(
                DASHSCOPE_WS_URL,
                additional_headers=headers,
                open_timeout=10,
                close_timeout=0.25,
                max_size=None,
            )
        except Exception as exc:
            log(f'dashscope connect fail: {type(exc).__name__}')
            raise RuntimeError('TTS connection failed') from exc

    async def start_task(ws_conn, task_id: str, model: str, *, emotion: str | None) -> None:
        await ws_conn.send(json.dumps(dashscope_run_task_payload(task_id, model, voice, emotion=emotion)))
        if hasattr(ws_conn, 'recv'):
            await wait_tts_started(ws_conn)

    ws = await open_ws()
    task_id = str(uuid.uuid4())
    model = model_for_voice(voice)
    log(f'dashscope connected task={task_id[:8]} model={model}')

    async def sender(ws_conn, active_task_id: str):
        while True:
            text = await next_text_chunk(text_q)
            if text is None:
                await ws_conn.send(json.dumps(dashscope_finish_payload(active_task_id)))
                break
            await ws_conn.send(json.dumps(dashscope_text_payload(active_task_id, sanitize_tts_text(text) or text)))

    async def receiver(ws_conn):
        audio_frames = 0
        async for msg in ws_conn:
            if isinstance(msg, bytes):
                audio_frames += 1
                out_q.put({'audio': base64.b64encode(msg).decode('utf-8')})
                continue
            try:
                data = json.loads(msg)
            except Exception:
                continue
            event = (data.get('header') or {}).get('event')
            if event == 'task-finished':
                log(f'dashscope done, audio_frames={audio_frames}')
                break
            if event == 'task-failed':
                log(f'dashscope task failed: {data}')
                raise RuntimeError('TTS task failed')

    async with AsyncExitStack() as stack:
        ws = await stack.enter_async_context(ws)
        if _queue_head_is_sentinel(text_q):
            return

        prestarted = False
        # 复刻音色不依赖文本情绪参数，趁大模型思考期并发完成 run-task -> task-started 握手。
        if is_cloned_voice(voice) and hasattr(ws, 'recv'):
            await start_task(ws, task_id, model, emotion=None)
            prestarted = True

        # 确认门或安全拦截可能无正文输出；若已预启动，直接退出由上下文安全关连接，不发空 finish-task。
        if await next_text_chunk(text_q, peek=True) is None:
            return

        if prestarted and getattr(ws, 'close_code', None) is not None:
            ws = await stack.enter_async_context(await open_ws())
            task_id = str(uuid.uuid4())
            prestarted = False

        if not prestarted:
            emotion = getattr(getattr(text_q, 'run', None), 'tts_emotion', None)
            await start_task(ws, task_id, model, emotion=emotion)

        await run_duplex_pair(sender(ws, task_id), receiver(ws))


async def stream_deepseek_tts(text_q, out_q, voice: str, *, connect_fn=None) -> None:
    api_key = os.getenv('API_KEY') or os.getenv('DEEPSEEK_API_KEY')
    tts_url = os.getenv('TTS_URL', 'wss://api.deepseek.com/v1/tools/tts')
    target_voice = voice if voice in DEEPSEEK_VOICES else 'stella'
    url = f'{tts_url}?voice_id={target_voice}&format=pcm'
    connector = connect_fn or websockets.connect

    try:
        ws = await connector(url, additional_headers={'Authorization': f'Bearer {api_key}'}, open_timeout=10, close_timeout=0.25)
    except Exception as exc:
        print(f'[chat] DeepSeek TTS 连接失败，降级为纯文字：{exc}')
        await drain_text_queue(text_q)
        return

    async def sender():
        while True:
            text = await next_text_chunk(text_q)
            if text is None:
                await ws.send(json.dumps({'event': 'finish_text'}))
                break
            spoken = sanitize_tts_text(text)
            if spoken:
                await ws.send(json.dumps({'event': 'text', 'text': spoken}))

    async def receiver():
        async for msg in ws:
            if isinstance(msg, bytes):
                out_q.put({'audio': base64.b64encode(msg).decode('utf-8')})
            else:
                data = json.loads(msg)
                if data.get('event') == 'finish':
                    if data.get('code') != 'success':
                        print(f'[chat] TTS 结束：{data}')
                    break

    async with ws:
        await run_duplex_pair(sender(), receiver())


def pcm_to_wav_bytes(pcm_bytes: bytes, sample_rate: int = TTS_SAMPLE_RATE) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return buf.getvalue()


async def dashscope_tts_pcm(text: str, voice_id: str) -> bytes:
    api_key = os.getenv('DASHSCOPE_API_KEY') or ''
    if not api_key:
        return b''
    task_id = str(uuid.uuid4())
    model = model_for_voice(voice_id)
    pcm_chunks = []

    async with websockets.connect(
        DASHSCOPE_WS_URL,
        additional_headers={'Authorization': f'Bearer {api_key}'},
        open_timeout=10,
        close_timeout=0.25,
        max_size=None,
    ) as ws:
        await ws.send(json.dumps(dashscope_run_task_payload(task_id, model, voice_id)))
        await wait_tts_started(ws)
        await ws.send(json.dumps(dashscope_text_payload(task_id, sanitize_tts_text(text) or text)))
        await ws.send(json.dumps(dashscope_finish_payload(task_id)))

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


def synthesize_wav_base64(text: str, friend) -> str | None:
    """按配置合成整段 WAV 音频（Base64），供 Bot 等非流式渠道复用。"""
    clean_text = (text or '').strip()
    if not clean_text:
        return None
    voice_obj = getattr(friend.character, 'voice', None)
    voice_id = voice_obj.voice_id if voice_obj else DEFAULT_VOICE_ID
    try:
        if voice_id not in DEEPSEEK_VOICES and os.getenv('DASHSCOPE_API_KEY'):
            pcm = asyncio.run(dashscope_tts_pcm(clean_text, voice_id))
            if pcm:
                return base64.b64encode(pcm_to_wav_bytes(pcm)).decode('ascii')
    except Exception as exc:
        print(f'[bot-tts] 合成失败，降级为纯文字：{exc}')
    return None
