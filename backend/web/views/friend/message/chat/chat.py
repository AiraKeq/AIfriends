import asyncio
import base64
import json
import os
import threading
import time
import uuid
from pathlib import Path
from queue import Queue

import websockets
from django.conf import settings
from django.http import StreamingHttpResponse
from langchain_core.messages import AIMessage, BaseMessageChunk, HumanMessage, SystemMessage
from langgraph.types import Command
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import BaseRenderer
from rest_framework.response import Response
from rest_framework.views import APIView

from web.models.character import DEFAULT_VOICE_ID
from web.models.friend import Friend, FriendMessage
from web.models.prompt import SystemPrompt
from web.views.friend.message.chat.graph import (
    RECURSION_LIMIT,
    ChatGraph,
    build_langfuse_callbacks,
)
from web.views.friend.message.memory.update import update_memory

# 阿里云 CosyVoice 的 WebSocket 端点与模型
DASHSCOPE_WS_URL = 'wss://dashscope.aliyuncs.com/api-ws/v1/inference'
DASHSCOPE_TTS_MODEL = 'cosyvoice-v3-flash'
# 前端 AudioContext 按 24kHz 解码 PCM，这里必须一致，否则声音变调
TTS_SAMPLE_RATE = 24000

# DeepSeek 只有这两个内置音色
DEEPSEEK_VOICES = ('stella', 'tide')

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


def build_system_prompt(friend):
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

        friends = Friend.objects.filter(pk=friend_id, me__user=request.user)
        if not friends.exists():
            return Response({'result': '好友不存在'})
        friend = friends.first()

        app = ChatGraph.create_app()
        config = {
            'configurable': {'thread_id': f'friend-{friend.id}'},
            'recursion_limit': RECURSION_LIMIT,
            'callbacks': build_langfuse_callbacks(),
        }

        graph_state = app.get_state(config)
        has_history = bool(graph_state.values.get('messages'))
        if has_history:
            inputs = {'messages': [HumanMessage(message)], 'steps': 0, 'friend_id': friend.id}
        else:
            inputs = {
                'messages': [
                    SystemMessage(build_system_prompt(friend)),
                    HumanMessage(message),
                ],
                'steps': 0,
                'friend_id': friend.id,
            }

        response = StreamingHttpResponse(
            self.event_stream(app, inputs, config, friend, message),
            content_type='text/event-stream',
        )
        response['Cache-Control'] = 'no-cache'
        response['X-Accel-Buffering'] = 'no'
        return response

    # ─────────────────────────────────────────────────────────────────
    # 生成线程
    # ─────────────────────────────────────────────────────────────────

    def generate(self, app, inputs, config, text_q, out_q):
        _dbg(f'generate start friend={inputs.get("friend_id")}')
        try:
            for msg, metadata in app.stream(inputs, stream_mode='messages', config=config):
                if isinstance(msg, BaseMessageChunk):
                    if msg.content:
                        text_q.put(msg.content)
                        out_q.put({'content': msg.content})
                    if getattr(msg, 'usage_metadata', None):
                        out_q.put({'usage': msg.usage_metadata})
        except Exception as exc:
            _dbg(f'generate error: {exc}')
            out_q.put({'error': f'模型调用失败：{exc}'})
        finally:
            text_q.put(None)

    # ─────────────────────────────────────────────────────────────────
    # TTS 线程（按音色选后端）
    # ─────────────────────────────────────────────────────────────────

    def tts_worker(self, text_q, out_q, voice):
        _dbg(f'tts worker start voice={voice[:50]}')
        try:
            asyncio.run(self.tts_loop(text_q, out_q, voice))
        except Exception as exc:
            _dbg(f'tts thread error: {type(exc).__name__}: {exc}')
        finally:
            out_q.put(None)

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
        while True:
            text = await asyncio.to_thread(text_q.get)
            if text is None:
                break

    # ── 阿里云 CosyVoice ──────────────────────────────────────────────

    async def tts_loop_dashscope(self, text_q, out_q, voice):
        api_key = os.getenv('DASHSCOPE_API_KEY') or ''
        # 诊断：确认 runserver 进程读到的 key 和测试脚本里的是同一个
        _dbg(f'dashscope key len={len(api_key)} head={api_key[:10]}')
        headers = {'Authorization': f'Bearer {api_key}'}
        try:
            ws = await websockets.connect(
                DASHSCOPE_WS_URL,
                additional_headers=headers,
                max_size=None,   # 音频帧可能很大，别用默认 1MB 限制
            )
        except Exception as exc:
            _dbg(f'dashscope connect fail: {type(exc).__name__}: {exc}'
                 f' | status={getattr(exc, "status_code", None)}'
                 f' | headers={getattr(exc, "headers", None)}')
            await self.drain_text_q(text_q)
            return

        task_id = str(uuid.uuid4())
        model = model_for_voice(voice)
        _dbg(f'dashscope connected task={task_id[:8]} model={model}')
        async with ws:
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
            await asyncio.gather(
                self.dashscope_sender(text_q, ws, task_id),
                self.dashscope_receiver(out_q, ws),
            )

    async def dashscope_sender(self, text_q, ws, task_id):
        while True:
            text = await asyncio.to_thread(text_q.get)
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
            _dbg(f'dashscope event: {event}')
            if event == 'task-finished':
                _dbg(f'dashscope done, audio_frames={audio_frames}')
                break
            if event == 'task-failed':
                _dbg(f'dashscope task failed: {data}')
                break

    # ── DeepSeek（旧音色兼容）────────────────────────────────────────

    async def tts_loop_deepseek(self, text_q, out_q, voice):
        api_key = os.getenv('API_KEY') or os.getenv('DEEPSEEK_API_KEY')
        tts_url = os.getenv('TTS_URL', 'wss://api.deepseek.com/v1/tools/tts')
        if voice not in DEEPSEEK_VOICES:
            voice = 'stella'
        url = f'{tts_url}?voice_id={voice}&format=pcm'
        headers = {'Authorization': f'Bearer {api_key}'}

        try:
            ws = await websockets.connect(url, additional_headers=headers)
        except Exception as exc:
            print(f'[chat] DeepSeek TTS 连接失败，降级为纯文字：{exc}')
            await self.drain_text_q(text_q)
            return

        async with ws:
            await asyncio.gather(
                self.deepseek_sender(text_q, ws),
                self.deepseek_receiver(out_q, ws),
            )

    async def deepseek_sender(self, text_q, ws):
        while True:
            text = await asyncio.to_thread(text_q.get)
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

    # ─────────────────────────────────────────────────────────────────
    # SSE 主循环
    # ─────────────────────────────────────────────────────────────────

    def event_stream(self, app, inputs, config, friend, message):
        text_q = Queue()
        out_q = Queue()

        voice_obj = getattr(friend.character, 'voice', None)
        voice = voice_obj.voice_id if voice_obj else DEFAULT_VOICE_ID

        gen_thread = threading.Thread(
            target=self.generate,
            args=(app, inputs, config, text_q, out_q),
        )
        tts_thread = threading.Thread(
            target=self.tts_worker,
            args=(text_q, out_q, voice),
        )
        gen_thread.start()
        tts_thread.start()

        full_output = ''
        full_usage = {}

        while True:
            item = out_q.get()
            if item is None:
                break
            if item.get('content'):
                full_output += item['content']
                yield f'data: {json.dumps({"content": item["content"]}, ensure_ascii=False)}\n\n'
            if item.get('audio'):
                yield f'data: {json.dumps({"audio": item["audio"]}, ensure_ascii=False)}\n\n'
            if item.get('usage'):
                full_usage = item['usage']
            if item.get('error'):
                yield f'data: {json.dumps({"error": item["error"]}, ensure_ascii=False)}\n\n'

        gen_thread.join(timeout=5)
        tts_thread.join(timeout=5)

        # ★ 检查确认门（必须在 [DONE] 之前）★
        try:
            snapshot = app.get_state(config)
            pending = []
            for task in getattr(snapshot, 'tasks', ()) or ():
                for interrupt_item in getattr(task, 'interrupts', ()) or ():
                    pending.append(interrupt_item.value)
            if pending:
                yield f'data: {json.dumps({"event": "interrupt", "payload": pending[0]}, ensure_ascii=False)}\n\n'
        except Exception as exc:
            print(f'[chat] 检查中断失败：{exc}')

        yield 'data: [DONE]\n\n'

        if full_output:
            FriendMessage.objects.create(
                friend=friend,
                user_message=message[:500],
                input=json.dumps(
                    [m.model_dump() for m in inputs['messages']],
                    ensure_ascii=False,
                )[:10000],
                output=full_output[:500],
                input_token=full_usage.get('input_tokens', 0),
                output_token=full_usage.get('output_tokens', 0),
                total_tokens=full_usage.get('total_tokens', 0),
            )

            # 每 10 轮整理一次长期记忆；记忆更新失败不能影响这次对话
            if FriendMessage.objects.filter(friend=friend).count() % 10 == 0:
                try:
                    update_memory(friend)
                except Exception as exc:
                    print(f'[memory] 更新失败：{exc}')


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

        friends = Friend.objects.filter(pk=friend_id, me__user=request.user)
        if not friends.exists():
            return Response({'result': '好友不存在'})
        friend = friends.first()

        app = ChatGraph.create_app()
        config = {
            'configurable': {'thread_id': f'friend-{friend.id}'},
            'recursion_limit': RECURSION_LIMIT,
            'callbacks': build_langfuse_callbacks(),
        }

        try:
            result = app.invoke(Command(resume=approve), config=config)
        except Exception as exc:
            return Response({'result': f'恢复失败：{exc}'})

        messages = result.get('messages') or []
        ai_messages = [
            m for m in messages
            if isinstance(m, AIMessage) and (m.content or '').strip()
        ]
        content = ai_messages[-1].content if ai_messages else ''
        return Response({'result': 'success', 'content': content})
