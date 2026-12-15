import asyncio
import base64
import json
import os
import threading
import time
import uuid
from pathlib import Path
from queue import Empty

import websockets
from django.conf import settings
from django.http import JsonResponse, StreamingHttpResponse
from langchain_core.messages import AIMessage, BaseMessageChunk, HumanMessage, SystemMessage
from langgraph.types import Command
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import BaseRenderer
from rest_framework.response import Response
from rest_framework.views import APIView

from web.auth import is_guest_user
from web.models.character import DEFAULT_VOICE_ID
from web.models.friend import Friend, FriendMessage
from web.models.prompt import SystemPrompt
from web.chat_runtime import cancelled_tool_responses, current_turn_messages, iter_chat_events, visible_answer
from web.chat_cancellation import (
    CURRENT_CHAT_RUN, ChatRun, ChatRunCancelled, CancellableQueue,
    cancel_run, finish_run, register_run,
)
from web.views.friend.message.chat.graph import (
    RECURSION_LIMIT,
    ChatGraph,
    build_langfuse_callbacks,
    get_thread_lock,
)
from web.views.friend.message.chat.service import (
    build_system_prompt,
    get_pending_interrupt,
    prepare_chat_run,
    record_chat_trace,
    record_friend_message,
    wait_tts_started,
)
from web.views.friend.message.chat.voice_emotion import EmotionPrefixParser

# 阿里云 CosyVoice 的 WebSocket 端点与模型
DASHSCOPE_WS_URL = 'wss://dashscope.aliyuncs.com/api-ws/v1/inference'
DASHSCOPE_TTS_MODEL = 'cosyvoice-v3-flash'
# 前端 AudioContext 按 24kHz 解码 PCM，这里必须一致，否则声音变调
TTS_SAMPLE_RATE = 24000

# DeepSeek 只有这两个内置音色
DEEPSEEK_VOICES = ('stella', 'tide')
_TTS_SLOTS = threading.BoundedSemaphore(max(1, int(os.getenv('TTS_MAX_CONCURRENT', '2'))))

# 已知的 CosyVoice 模型前缀，用来从 voice_id 反推该用哪个模型合成。
# voice_id 形如 cosyvoice-v3-flash-xxxx / cosyvoice-v3-plus-xxxx，
# 前缀本身就是模型名。用错模型合成 plus 的音色会直接失败。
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

# 调试日志：后端终端里的 print 不容易拿到，写文件方便排查 TTS
_DEBUG_LOG = Path(settings.BASE_DIR) / 'tts_debug.log'


def _dbg(msg):
    try:
        with open(_DEBUG_LOG, 'a', encoding='utf-8') as f:
            f.write(f'{time.strftime("%H:%M:%S")} {msg}\n')
    except Exception:
        pass
    print(f'[chat] {msg}')


class SSERenderer(BaseRenderer):
    """让 DRF 别去序列化流：SSE 帧在生成器里已经拼好了，原样返回即可。"""

    media_type = 'text/event-stream'
    format = 'txt'

    def render(self, data, accepted_media_type=None, renderer_context=None):
        return data


class MessageChatView(APIView):
    """聊天接口：文字流 + TTS 音频流，都从同一条 SSE 推给前端。

    双线程结构：
      ① 生成线程：app.stream（同步）→ 文字放进 text_q 和 out_q
      ② TTS 线程：asyncio 读 text_q → 送 TTS → 音频放进 out_q
      主线程读 out_q，按到达顺序发 SSE。

    为什么不直接 astream：同步 checkpointer（SqliteSaver）不支持 async，
    而 websockets 只有 async API，所以只能拆两条线程。

    TTS 双后端：
      音色是 stella / tide，或者没配百炼 key  → DeepSeek 协议（event: text）
      否则（阿里云复刻的 voice_id）              → CosyVoice 三段式协议
    """

    permission_classes = [IsAuthenticated]
    renderer_classes = [SSERenderer]

    def post(self, request):
        friend_id = request.data.get('friend_id')
        message = (request.data.get('message') or '').strip()
        if not message:
            return Response({'result': '消息不能为空'})

        friends = Friend.objects.select_related('character', 'me__user').filter(pk=friend_id, me__user=request.user)
        if not friends.exists():
            return JsonResponse({'result': '好友不存在'}, status=404)
        friend = friends.first()
        if is_guest_user(request.user):
            if not friend.character.is_demo:
                return JsonResponse({'result': '游客模式仅支持官方演示角色，请登录后使用'}, status=403)
            max_turns = getattr(settings, 'DEMO_MAX_TURNS', 5)
            if FriendMessage.objects.filter(friend=friend).count() >= max_turns:
                return JsonResponse(
                    {'result': f'游客体验已达 {max_turns} 轮上限，注册登录后即可无限畅聊与上传私有知识库'},
                    status=429,
                )

        request_id = str(request.data.get('request_id') or uuid.uuid4())
        try:
            uuid.UUID(request_id)
        except ValueError:
            return Response({'result': '请求标识无效'}, status=400)
        # 先取消旧生成，再读取checkpointer，避免新请求先等待旧会话锁。
        try:
            run = register_run(friend.pk, request_id)
        except ValueError:
            return Response({'result': '重复请求'}, status=409)

        try:
            app, inputs, config, _thread_id = prepare_chat_run(
                friend,
                message,
                mind_monologue_enabled=True,
                include_temporal=True,
            )
        except Exception:
            run.cancel()
            finish_run(friend.pk, request_id, run)
            raise

        response = StreamingHttpResponse(
            self.event_stream(
                app,
                inputs,
                config,
                friend,
                message,
                run=run,
                request_id=request_id,
            ),
            content_type='text/event-stream',
        )
        response['Cache-Control'] = 'no-cache'
        response['X-Accel-Buffering'] = 'no'
        return response

    # ─────────────────────────────────────────────────────────────────
    # 生成线程
    # ─────────────────────────────────────────────────────────────────

    def generate(self, app, inputs, config, text_q, out_q, run, done):
        _dbg(f'generate start friend={inputs.get("friend_id")}')
        thread_id = config['configurable']['thread_id']
        token = CURRENT_CHAT_RUN.set(run)
        lock = get_thread_lock(thread_id)
        acquired = False
        try:
            while not acquired:
                run.check()
                acquired = lock.acquire(timeout=0.1)
            try:
                run.check()
                buffer = ''
                parser = EmotionPrefixParser()

                def emit_clean(text: str):
                    nonlocal buffer
                    if not text:
                        return
                    buffer += text
                    if len(buffer) >= 48 or any(c in buffer for c in '。！？!?\n'):
                        text_q.put(buffer)
                        buffer = ''
                    out_q.put({'content': text})

                for event in iter_chat_events(app, inputs, config):
                    run.check()
                    if event.get('content'):
                        # 按句子或长度送TTS，SSE仍即时发送；同时剥离内部心智标签，避免向界面或语音泄漏。
                        _, clean_text = parser.feed(event['content'])
                        emit_clean(clean_text)
                    else:
                        out_q.put(event)
                _, tail = parser.flush()
                emit_clean(tail)
                if buffer:
                    text_q.put(buffer)
                run.pending_interrupt = get_pending_interrupt(app, config)
                run.graph_snapshot = app.get_state(config).values.get('last_turn_trace')
            except ChatRunCancelled:
                # 取消可能发生在agent与tools之间，补齐协议并终止旧图任务。
                state = app.get_state(config).values
                app.update_state(config, {
                    'messages': cancelled_tool_responses(state.get('messages') or []),
                    'steps': 0, 'pending_fact': None, 'memory_decision': None,
                    'kb_retried': False, 'kb_pending_query': None, 'kb_status': None,
                    'kb_searched_this_turn': False, 'kb_results': [], 'kb_retry_turn': False,
                    'kb_sources': [], 'kb_snippets': [], 'tool_history': [],
                }, as_node='finish_turn')
                raise
            finally:
                lock.release()
                run.lock_released_at = time.perf_counter()
        except ChatRunCancelled:
            pass
        except Exception as exc:
            run.generation_failed = True
            _dbg(f'generate error: {type(exc).__name__}')
            if not run.stopped():
                out_q.put({'error': '模型调用失败，请稍后重试'})
        finally:
            CURRENT_CHAT_RUN.reset(token)
            run.close_model()
            try:
                text_q.put(None)
            except ChatRunCancelled:
                pass
            done.set()

    # ─────────────────────────────────────────────────────────────────
    # TTS 线程（按音色选后端）
    # ─────────────────────────────────────────────────────────────────

    def tts_worker(self, text_q, out_q, voice, run, done):
        _dbg(f'tts worker start voice={voice[:50]}')
        async def execute():
            run.check()
            run.tts_loop = asyncio.get_running_loop()
            run.tts_task = asyncio.current_task()
            run.check()
            while not _TTS_SLOTS.acquire(blocking=False):
                run.check()
                await asyncio.sleep(0.05)
            try:
                run.check()
                await self.tts_loop(text_q, out_q, voice)
            finally:
                _TTS_SLOTS.release()
        try:
            asyncio.run(execute())
        except (ChatRunCancelled, asyncio.CancelledError):
            pass
        except Exception as exc:
            _dbg(f'tts thread error: {type(exc).__name__}')
            if not run.stopped():
                out_q.put({'warning': '语音暂时不可用，文字回复继续'})
                try:
                    asyncio.run(self.drain_text_q(text_q))
                except ChatRunCancelled:
                    pass
        finally:
            run.tts_loop = None
            run.tts_task = None
            done.set()

    async def tts_loop(self, text_q, out_q, voice):
        use_dashscope = (
            voice not in DEEPSEEK_VOICES and bool(os.getenv('DASHSCOPE_API_KEY'))
        )
        _dbg(f'tts route: voice={voice[:40]} dashscope={use_dashscope} '
             f'has_key={bool(os.getenv("DASHSCOPE_API_KEY"))}')
        if use_dashscope:
            await self.tts_loop_dashscope(text_q, out_q, voice)
        else:
            await self.tts_loop_deepseek(text_q, out_q, voice)

    async def drain_text_q(self, text_q):
        """TTS 不可用时也要把队列读空，否则主线程永远收不到结束哨兵。"""
        while not text_q.sentinel_received:
            text = await self.next_text(text_q)
            if text is None:
                break

    async def next_text(self, text_q, *, peek=False):
        # 不把阻塞Queue.get放入executor；取消异步等待时不会遗留占用线程的get。
        while True:
            text_q.run.check()
            try:
                if peek:
                    if text_q.empty():
                        raise Empty
                    return text_q.peek()
                return text_q.get_nowait()
            except Empty:
                await asyncio.sleep(0.02)

    # ── 阿里云 CosyVoice ──────────────────────────────────────────────

    async def tts_loop_dashscope(self, text_q, out_q, voice):
        api_key = os.getenv('DASHSCOPE_API_KEY') or ''
        headers = {'Authorization': f'Bearer {api_key}'}
        try:
            ws = await websockets.connect(
                DASHSCOPE_WS_URL,
                additional_headers=headers,
                open_timeout=10, close_timeout=0.25,
                max_size=None,   # 音频帧可能很大，别用默认 1MB 限制
            )
        except Exception as exc:
            _dbg(f'dashscope connect fail: {type(exc).__name__}')
            raise RuntimeError('TTS connection failed') from exc

        task_id = str(uuid.uuid4())
        model = model_for_voice(voice)
        _dbg(f'dashscope connected task={task_id[:8]} model={model}')
        async with ws:
            # 确认门可能直接暂停且没有正文。空任务不能等供应商音频结束事件。
            if await self.next_text(text_q, peek=True) is None:
                return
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
                        'voice': voice,
                        'format': 'pcm',
                        'sample_rate': TTS_SAMPLE_RATE,
                    },
                    'input': {},
                },
            }))
            await wait_tts_started(ws)
            await self.run_tts_pair(
                self.dashscope_sender(text_q, ws, task_id),
                self.dashscope_receiver(out_q, ws),
            )

    async def dashscope_sender(self, text_q, ws, task_id):
        while True:
            text = await self.next_text(text_q)
            if text is None:
                await ws.send(json.dumps({
                    'header': {
                        'action': 'finish-task',
                        'task_id': task_id,
                        'streaming': 'duplex',
                    },
                    'payload': {'input': {}},
                }))
                break
            await ws.send(json.dumps({
                'header': {
                    'action': 'continue-task',
                    'task_id': task_id,
                    'streaming': 'duplex',
                },
                'payload': {'input': {'text': text}},
            }))

    async def dashscope_receiver(self, out_q, ws):
        audio_frames = 0
        async for msg in ws:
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
                _dbg(f'dashscope done, audio_frames={audio_frames}')
                break
            if event == 'task-failed':
                _dbg(f'dashscope task failed: {data}')
                raise RuntimeError('TTS task failed')

    # ── DeepSeek（旧音色兼容）────────────────────────────────────────

    async def tts_loop_deepseek(self, text_q, out_q, voice):
        api_key = os.getenv('API_KEY') or os.getenv('DEEPSEEK_API_KEY')
        tts_url = os.getenv('TTS_URL', 'wss://api.deepseek.com/v1/tools/tts')
        if voice not in DEEPSEEK_VOICES:
            voice = 'stella'
        url = f'{tts_url}?voice_id={voice}&format=pcm'
        headers = {'Authorization': f'Bearer {api_key}'}

        try:
            ws = await websockets.connect(url, additional_headers=headers, open_timeout=10, close_timeout=0.25)
        except Exception as exc:
            print(f'[chat] DeepSeek TTS 连接失败，降级为纯文字：{exc}')
            await self.drain_text_q(text_q)
            return

        async with ws:
            await self.run_tts_pair(
                self.deepseek_sender(text_q, ws),
                self.deepseek_receiver(out_q, ws),
            )

    async def deepseek_sender(self, text_q, ws):
        while True:
            text = await self.next_text(text_q)
            if text is None:
                await ws.send(json.dumps({'event': 'finish_text'}))
                break
            await ws.send(json.dumps({'event': 'text', 'text': text}))

    async def deepseek_receiver(self, out_q, ws):
        async for msg in ws:
            if isinstance(msg, bytes):
                out_q.put({'audio': base64.b64encode(msg).decode('utf-8')})
            else:
                data = json.loads(msg)
                if data.get('event') == 'finish':
                    if data.get('code') != 'success':
                        print(f'[chat] TTS 结束：{data}')
                    break

    async def run_tts_pair(self, sender, receiver):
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

    # ─────────────────────────────────────────────────────────────────
    # SSE 主循环
    # ─────────────────────────────────────────────────────────────────

    def event_stream(self, app, inputs, config, friend, message, *, run=None, request_id=None):
        t0 = time.perf_counter()
        run = run or ChatRun()
        text_q = CancellableQueue(run, maxsize=32)
        out_q = CancellableQueue(run, maxsize=128)
        generation_done, audio_done = threading.Event(), threading.Event()

        voice_obj = getattr(friend.character, 'voice', None)
        voice = voice_obj.voice_id if voice_obj else DEFAULT_VOICE_ID

        gen_thread = threading.Thread(
            target=self.generate,
            args=(app, inputs, config, text_q, out_q, run, generation_done),
            daemon=True,
        )
        tts_thread = threading.Thread(
            target=self.tts_worker,
            args=(text_q, out_q, voice, run, audio_done), daemon=True,
        )
        gen_thread.start()
        tts_thread.start()

        full_output = ''
        full_usage = {}
        timings = {}

        completed = False
        try:
            while not (generation_done.is_set() and audio_done.is_set() and out_q.empty()):
                try:
                    item = out_q.get(timeout=1)
                except Empty:
                    yield ': heartbeat\n\n'
                    continue
                if item.get('content'):
                    timings.setdefault('first_text_ms', int((time.perf_counter() - t0) * 1000))
                    full_output += item['content']
                if item.get('audio'):
                    timings.setdefault('first_audio_ms', int((time.perf_counter() - t0) * 1000))
                if item.get('usage'):
                    full_usage = item['usage']
                if any(key in item for key in ('content', 'audio', 'error', 'warning', 'status')):
                    yield f'data: {json.dumps(item, ensure_ascii=False)}\n\n'
            completed = True
        except ChatRunCancelled:
            event = {'event': 'cancelled'}
            if not run.cancelled.is_set():
                event['error'] = '本轮处理超时，请稍后重试'
            yield f'data: {json.dumps(event, ensure_ascii=False)}\n\n'
        finally:
            if not completed:
                run.cancel()
            gen_thread.join(timeout=1)
            tts_thread.join(timeout=1)
            if request_id:
                finish_run(friend.pk, request_id, run)
            if not completed:
                full_usage = {**full_usage, 'complete': False}
                record_chat_trace(friend, message, 'web', int((time.perf_counter()-t0)*1000), full_usage,
                                  turn_id=inputs.get('turn_id'), status='cancelled', timings=timings,
                                  trace_snapshot=run.graph_snapshot, callbacks=config.get('callbacks'))
        if not completed:
            return

        pending = run.pending_interrupt
        trace_snapshot = run.graph_snapshot

        latency_ms = int((time.perf_counter() - t0) * 1000)
        record_friend_message(friend, message, inputs, full_output, full_usage)
        if run.generation_failed:
            full_usage = {**full_usage, 'complete': False}
        record_chat_trace(
            friend=friend,
            message=message,
            channel='web',
            latency_ms=latency_ms,
            usage=full_usage,
            trace_snapshot=trace_snapshot,
            interrupted=bool(pending),
            callbacks=config.get('callbacks'),
            turn_id=inputs.get('turn_id'), timings={**timings, **run.timings},
            status='error' if run.generation_failed else 'completed',
        )
        snap = trace_snapshot or {}
        remaining_turns = None
        me_obj = getattr(friend, 'me', None)
        if is_guest_user(getattr(me_obj, 'user', None)):
            max_turns = getattr(settings, 'DEMO_MAX_TURNS', 5)
            remaining_turns = max(0, max_turns - FriendMessage.objects.filter(friend=friend).count())
        trace_payload = {
            'tool_calls': list(snap.get('tool_calls') or []),
            'kb_status': snap.get('kb_status') or '',
            'kb_scope': snap.get('kb_scope') or '',
            'kb_sources': list(snap.get('kb_sources') or []),
            'kb_results': list(snap.get('kb_results') or []),
            'kb_snippets': list(snap.get('kb_snippets') or []),
            'latency_ms': latency_ms,
            'first_text_ms': timings.get('first_text_ms'),
            'first_audio_ms': timings.get('first_audio_ms'),
            'interrupted': bool(pending),
            'total_tokens': int(full_usage.get('total_tokens') or 0),
            'remaining_turns': remaining_turns,
        }
        yield f'data: {json.dumps({"event": "trace", "trace": trace_payload}, ensure_ascii=False)}\n\n'
        if pending:
            yield f'data: {json.dumps({"event": "interrupt", "payload": pending}, ensure_ascii=False)}\n\n'
        yield 'data: [DONE]\n\n'


class MessageCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        friend_id = request.data.get('friend_id')
        request_id = str(request.data.get('request_id') or '')
        if not Friend.objects.filter(pk=friend_id, me__user=request.user).exists():
            return Response({'result': '好友不存在'}, status=404)
        try:
            uuid.UUID(request_id)
        except ValueError:
            return Response({'result': '请求标识无效'}, status=400)
        cancel_run(int(friend_id), request_id)
        return Response({'result': 'success'})


class MessageResumeView(APIView):
    """POST /api/friend/message/chat/resume/  {friend_id, approve}

    确认门的另一半：用户点了「要记住 / 不用」之后，带着决定恢复图。

    ★ 恢复时不要带 steps ★
      Command(resume=...) 只传决定；带 steps 会把确认前的步数清掉。
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        friend_id = request.data.get('friend_id')
        approve = request.data.get('approve')
        approve = approve if isinstance(approve, bool) else str(approve).lower() in ('1', 'true', 'yes')

        friends = Friend.objects.select_related('character', 'me__user').filter(pk=friend_id, me__user=request.user)
        if not friends.exists():
            return JsonResponse({'result': '好友不存在'}, status=404)
        friend = friends.first()
        if is_guest_user(request.user):
            if not friend.character.is_demo:
                return JsonResponse({'result': '游客模式仅支持官方演示角色，请登录后使用'}, status=403)
            max_turns = getattr(settings, 'DEMO_MAX_TURNS', 5)
            if FriendMessage.objects.filter(friend=friend).count() >= max_turns:
                return JsonResponse(
                    {'result': f'游客体验已达 {max_turns} 轮上限，注册登录后即可无限畅聊与上传私有知识库'},
                    status=429,
                )

        from .service import resume_friend_chat
        try:
            result = resume_friend_chat(friend, approve)
        except Exception:
            return Response({'result': '恢复失败，请稍后重试'}, status=502)
        if result.get('error'):
            return Response({'result': result['error']}, status=409)
        return Response({'result': 'success', **result})
