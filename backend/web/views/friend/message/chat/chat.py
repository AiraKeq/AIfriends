import asyncio
import base64
import json
import logging
from logging.handlers import RotatingFileHandler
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
from web.chat_safety import UnsafeOutputStreamGuard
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
)
from web.views.friend.message.chat.tts_client import (
    DASHSCOPE_TTS_MODEL,
    DASHSCOPE_WS_URL,
    DEEPSEEK_VOICES,
    TTS_SAMPLE_RATE,
    drain_text_queue,
    model_for_voice,
    next_text_chunk,
    run_duplex_pair,
    should_flush_tts_chunk,
    stream_dashscope_tts,
    stream_deepseek_tts,
    wait_tts_started,
)
from web.views.friend.message.chat.voice_emotion import (
    ChatOpenerGuard,
    EmotionPrefixParser,
    collect_character_aliases,
    infer_tts_emotion,
)

_TTS_SLOTS = threading.BoundedSemaphore(max(1, int(os.getenv('TTS_MAX_CONCURRENT', '2'))))

# 调试日志：采用滚动日志文件（单文件 5MB、最多保留 3 份轮转），避免长时间运行写爆磁盘
_DEBUG_LOG = Path(settings.BASE_DIR) / 'tts_debug.log'
_DEBUG_LOG_MAX_BYTES = 5 * 1024 * 1024
_DEBUG_LOG_BACKUP_COUNT = 3
_DEBUG_LOG_LOCK = threading.Lock()
_DEBUG_LOGGER = logging.getLogger('aifriends.tts_debug')
_DEBUG_LOGGER.setLevel(logging.INFO)
_DEBUG_LOGGER.propagate = False
_DEBUG_HANDLER_PATH: str | None = None


def close_tts_debug_logger() -> None:
    """关闭并解绑滚动调试日志句柄，供测试退出与路径热切换使用。"""
    global _DEBUG_HANDLER_PATH
    with _DEBUG_LOG_LOCK:
        for handler in list(_DEBUG_LOGGER.handlers):
            _DEBUG_LOGGER.removeHandler(handler)
            handler.close()
        _DEBUG_HANDLER_PATH = None


def _get_tts_debug_logger() -> logging.Logger:
    global _DEBUG_HANDLER_PATH
    target_path = str(_DEBUG_LOG)
    with _DEBUG_LOG_LOCK:
        if _DEBUG_HANDLER_PATH != target_path or not _DEBUG_LOGGER.handlers:
            for handler in list(_DEBUG_LOGGER.handlers):
                _DEBUG_LOGGER.removeHandler(handler)
                handler.close()
            Path(target_path).parent.mkdir(parents=True, exist_ok=True)
            handler = RotatingFileHandler(
                target_path,
                maxBytes=_DEBUG_LOG_MAX_BYTES,
                backupCount=_DEBUG_LOG_BACKUP_COUNT,
                encoding='utf-8',
            )
            handler.setFormatter(logging.Formatter('%(asctime)s %(message)s', datefmt='%H:%M:%S'))
            _DEBUG_LOGGER.addHandler(handler)
            _DEBUG_HANDLER_PATH = target_path
    return _DEBUG_LOGGER


def _dbg(msg):
    try:
        _get_tts_debug_logger().info('%s', msg)
    except OSError:
        pass
    print(f'[chat] {msg}')


def _parse_tts_enabled(raw_value) -> bool:
    """解析请求中的语音开关参数，缺省或无效空值时默认开启以保持向后兼容。"""
    if raw_value is None or isinstance(raw_value, bool):
        return True if raw_value is None else raw_value
    return str(raw_value).strip().lower() not in ('0', 'false', 'no', 'off')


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

        tts_enabled = _parse_tts_enabled(request.data.get('tts_enabled', True))
        response = StreamingHttpResponse(
            self.event_stream(
                app,
                inputs,
                config,
                friend,
                message,
                run=run,
                request_id=request_id,
                tts_enabled=tts_enabled,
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
                first_tts_sent = False
                parser = EmotionPrefixParser()
                opener_guard = ChatOpenerGuard(self_aliases=getattr(run, 'self_aliases', ()) or ())
                safety_guard = UnsafeOutputStreamGuard()

                def emit_clean(text: str):
                    nonlocal buffer, first_tts_sent
                    if not text:
                        return
                    if text_q is not None:
                        buffer += text
                        if should_flush_tts_chunk(buffer, first_chunk=not first_tts_sent):
                            if not first_tts_sent:
                                run.tts_emotion = parser.emotion if parser.emotion != 'neutral' else infer_tts_emotion(buffer)
                            text_q.put(buffer)
                            buffer = ''
                            first_tts_sent = True
                    out_q.put({'content': text})

                for event in iter_chat_events(app, inputs, config):
                    run.check()
                    if event.get('content'):
                        # 按句子或长度送TTS，SSE仍即时发送；同步剥离内部心智标签、句首生硬短词并拦截违禁输出。
                        emo, clean_text = parser.feed(event['content'])
                        if emo is not None:
                            run.tts_emotion = emo
                        emit_clean(safety_guard.feed(opener_guard.feed(clean_text)))
                    else:
                        out_q.put(event)
                emo_tail, tail = parser.flush()
                if emo_tail is not None:
                    run.tts_emotion = emo_tail
                emit_clean(safety_guard.feed(opener_guard.feed(tail)))
                emit_clean(safety_guard.feed(opener_guard.flush()))
                emit_clean(safety_guard.flush())
                if text_q is not None and buffer:
                    if not first_tts_sent:
                        run.tts_emotion = parser.emotion if parser.emotion != 'neutral' else infer_tts_emotion(buffer)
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
                    'kb_sources': [], 'kb_snippets': [], 'style_examples': [], 'recalled_memories': [], 'tool_history': [],
                    'web_followup_ttl': 0, 'web_pending_query': None, 'web_searched_this_turn': False,
                    'web_followup_turn': False, 'task_route': None, 'task_route_reason': None,
                    'compliance_retried': False, 'compliance_retry_needed': False, 'compliance_retry_reason': None,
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
            if text_q is not None:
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
        await drain_text_queue(text_q)

    async def next_text(self, text_q, *, peek=False):
        return await next_text_chunk(text_q, peek=peek)

    async def tts_loop_dashscope(self, text_q, out_q, voice):
        await stream_dashscope_tts(
            text_q,
            out_q,
            voice,
            connect_fn=websockets.connect,
            dbg=_dbg,
        )

    async def tts_loop_deepseek(self, text_q, out_q, voice):
        await stream_deepseek_tts(
            text_q,
            out_q,
            voice,
            connect_fn=websockets.connect,
        )

    async def run_tts_pair(self, sender, receiver):
        await run_duplex_pair(sender, receiver)

    # ─────────────────────────────────────────────────────────────────
    # SSE 主循环
    # ─────────────────────────────────────────────────────────────────

    def event_stream(self, app, inputs, config, friend, message, *, run=None, request_id=None, tts_enabled=True):
        t0 = time.perf_counter()
        run = run or ChatRun()
        run.self_aliases = collect_character_aliases(getattr(friend, 'character', None))
        text_q = CancellableQueue(run, maxsize=32) if tts_enabled else None
        out_q = CancellableQueue(run, maxsize=128)
        generation_done, audio_done = threading.Event(), threading.Event()

        voice_obj = getattr(friend.character, 'voice', None)
        voice = voice_obj.voice_id if voice_obj else DEFAULT_VOICE_ID

        gen_thread = threading.Thread(
            target=self.generate,
            args=(app, inputs, config, text_q, out_q, run, generation_done),
            daemon=True,
        )
        gen_thread.start()
        tts_thread = None
        if tts_enabled:
            tts_thread = threading.Thread(
                target=self.tts_worker,
                args=(text_q, out_q, voice, run, audio_done),
                daemon=True,
            )
            tts_thread.start()
        else:
            audio_done.set()

        full_output = ''
        full_usage = {}
        timings = {}

        completed = False
        try:
            while not (generation_done.is_set() and audio_done.is_set() and out_q.empty()):
                if generation_done.is_set():
                    timings.setdefault('text_done_ms', int((time.perf_counter() - t0) * 1000))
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
            timings.setdefault('text_done_ms', int((time.perf_counter() - t0) * 1000))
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
            if tts_thread is not None:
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
            'style_examples': list(snap.get('style_examples') or []),
            'recalled_memories': list(snap.get('recalled_memories') or []),
            'latency_ms': latency_ms,
            'text_done_ms': timings.get('text_done_ms'),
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
