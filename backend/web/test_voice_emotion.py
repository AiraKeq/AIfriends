"""动态语音情绪解析与 SSE/TTS 联动的单元测试。"""
import asyncio
import json
import threading
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage, SystemMessage, ToolMessage

from web.chat_cancellation import ChatRun, CancellableQueue
from web.models.character import Character
from web.models.friend import Friend, FriendMessage
from web.models.user import UserProfile
from web.views.friend.message.chat.chat import MessageChatView
from web.views.friend.message.chat.service import build_temporal_hint
from web.views.friend.message.chat.voice_emotion import (
    EmotionPrefixParser,
    normalize_emotion,
    resolve_voice_tts_params,
    strip_mind_prefix,
)


class EmotionPrefixParserTests(SimpleTestCase):
    def test_splits_leading_tag_across_streaming_chunks(self):
        parser = EmotionPrefixParser()
        outputs = []
        resolved = []
        for chunk in ['  [', 'ang', 'ry', '] ', '你凭什么', '这样说！']:
            emo, text = parser.feed(chunk)
            if emo:
                resolved.append(emo)
            if text:
                outputs.append(text)
        emo, tail = parser.flush()
        if emo:
            resolved.append(emo)
        if tail:
            outputs.append(tail)

        self.assertEqual(resolved, ['angry'])
        self.assertEqual(''.join(outputs), '你凭什么这样说！')

    def test_strips_single_space_when_tag_ends_before_space_chunk(self):
        parser = EmotionPrefixParser()
        self.assertEqual(parser.feed('[sad]'), ('sad', ''))
        self.assertEqual(parser.feed(' 算了'), (None, '算了'))

    def test_preserves_untagged_and_non_emotion_bracket_text(self):
        p1 = EmotionPrefixParser()
        self.assertEqual(p1.feed('今天天气不错'), ('neutral', '今天天气不错'))

        p2 = EmotionPrefixParser()
        self.assertEqual(p2.feed('[注意'), ('neutral', '[注意'))
        self.assertEqual(p2.feed('] 请核对'), (None, '] 请核对'))

    def test_forced_emotion_overrides_parsed_tag_and_still_strips_prefix(self):
        parser = EmotionPrefixParser(forced_emotion='sad')
        emo, text = parser.feed('[angry] 没关系的')
        self.assertEqual(emo, 'sad')
        self.assertEqual(text, '没关系的')

    def test_empty_stream_flush_leaves_empty_output(self):
        parser = EmotionPrefixParser()
        self.assertEqual(parser.flush(), (None, ''))

    def test_parses_compact_mind_tag_across_streaming_chunks(self):
        parser = EmotionPrefixParser()
        outputs = []
        resolved = []
        for chunk in ['[', 'm|ang', 'ry|', '窝火|', '5|先顶', '回去]', ' ', '凭什么这样说！']:
            emo, text = parser.feed(chunk)
            if emo:
                resolved.append(emo)
            if text:
                outputs.append(text)
        _, tail = parser.flush()
        if tail:
            outputs.append(tail)

        self.assertEqual(resolved, ['angry'])
        self.assertEqual(parser.mind_state, {'mood': '窝火', 'tension': 5, 'stance': '先顶回去'})
        self.assertEqual(''.join(outputs), '凭什么这样说！')

    def test_strip_mind_prefix_handles_single_pass_text(self):
        clean, emo, mind = strip_mind_prefix('[m|sad|委屈|3|别扭给台阶] 算了，去吧。')
        self.assertEqual(clean, '算了，去吧。')
        self.assertEqual(emo, 'sad')
        self.assertEqual(mind, {'mood': '委屈', 'tension': 3, 'stance': '别扭给台阶'})

        plain, emo2, mind2 = strip_mind_prefix('[哈哈] 普通文本')
        self.assertEqual(plain, '[哈哈] 普通文本')
        self.assertEqual(emo2, 'neutral')
        self.assertIsNone(mind2)

    def test_strips_leaked_mind_tag_after_plain_prefix_without_breaking_brackets(self):
        parser = EmotionPrefixParser()
        chunks = ['前文铺垫。', '[m|neut', 'ral|专注|3|直接', '开问]\n', '正式回复 [注意] 继续。']
        outputs = []
        for chunk in chunks:
            _, text = parser.feed(chunk)
            if text:
                outputs.append(text)
        _, tail = parser.flush()
        if tail:
            outputs.append(tail)

        self.assertEqual(''.join(outputs), '前文铺垫。正式回复 [注意] 继续。')
        self.assertEqual(parser.mind_state, {'mood': '专注', 'tension': 3, 'stance': '直接开问'})


class VoiceTtsParamTests(SimpleTestCase):
    def test_cloned_voice_skips_timbre_distorting_overrides(self):
        self.assertEqual(resolve_voice_tts_params('neutral', 'cosyvoice-v3.5-plus'), {})
        self.assertEqual(
            resolve_voice_tts_params('happy', 'cosyvoice-v3.5-plus', voice_id='cosyvoice-v3.5-plus-cyrene35-demo'),
            {},
        )
        self.assertEqual(
            resolve_voice_tts_params('angry', 'cosyvoice-v3-flash', voice_id='cosyvoice-v3-flash-demo-1'),
            {},
        )

        v35_preset = resolve_voice_tts_params('angry', 'cosyvoice-v3.5-plus')
        self.assertIn('instruction', v35_preset)
        self.assertLess(v35_preset['pitch'], 1.0)
        self.assertGreater(v35_preset['rate'], 1.0)

        v3_flash = resolve_voice_tts_params('angry', 'cosyvoice-v3-flash', voice_id='longanyang')
        self.assertNotIn('instruction', v3_flash)
        self.assertIn('rate', v3_flash)
        self.assertEqual(normalize_emotion('GENTLE'), 'neutral')


class ChatEmotionStreamIntegrationTests(SimpleTestCase):
    def test_generate_strips_mind_tag_for_tts_and_saved_output(self):
        view = MessageChatView()
        friend = SimpleNamespace(pk=1, character=SimpleNamespace(voice=SimpleNamespace(voice_id='cosyvoice-v3.5-plus-test')))

        async def fake_dashscope(text_q, out_q, voice):
            sent_chunks = []
            while True:
                item = await view.next_text(text_q)
                if item is None:
                    break
                self.assertIsInstance(item, str)
                sent_chunks.append(item)
            self.assertEqual(''.join(sent_chunks), '别再敷衍我了。')
            out_q.put({'audio': 'AAAA'})

        def fake_iter(_app, _inputs, _config):
            yield {'content': '[m|angry|窝火|5'}
            yield {'content': '|先顶回去] 别再敷衍我了。'}

        with patch('web.views.friend.message.chat.chat.iter_chat_events', side_effect=fake_iter), \
                patch.object(view, 'tts_loop', side_effect=fake_dashscope), \
                patch('web.views.friend.message.chat.chat.get_pending_interrupt', return_value=None), \
                patch('web.views.friend.message.chat.chat.record_friend_message') as record, \
                patch('web.views.friend.message.chat.chat.record_chat_trace'), \
                patch('web.views.friend.message.chat.chat._dbg'):
            frames = list(view.event_stream(
                SimpleNamespace(get_state=lambda _: SimpleNamespace(values={})),
                {'friend_id': 1},
                {'configurable': {'thread_id': 'emotion-test'}},
                friend,
                '问',
            ))

        payloads = []
        for frame in frames:
            if frame.startswith('data: ') and not frame.startswith('data: [DONE]'):
                payloads.append(json.loads(frame[6:]))

        self.assertFalse(any(p.get('event') == 'emotion' for p in payloads))
        self.assertEqual(record.call_args.args[3], '别再敷衍我了。')


class SinglePassMindAndDedupeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='mind_tester', password='pw')
        self.profile = UserProfile.objects.create(user=self.user)
        self.character = Character.objects.create(
            author=self.profile,
            name='小满',
            profile='嘴硬心软。',
            photo='test.png',
            background_image='test.png',
            persona_spec={'tone': ['嘴硬心软'], 'forbidden': ['不要叫小朋友']},
        )
        self.friend = Friend.objects.create(me=self.profile, character=self.character)

    def test_build_temporal_hint_handles_new_and_existing_turns(self):
        hint_new = build_temporal_hint(self.friend)
        self.assertIn('新对话的开场', hint_new)
        FriendMessage.objects.create(friend=self.friend, user_message='你好', input='', output='在')
        hint_recent = build_temporal_hint(self.friend)
        self.assertIn('不到 2 分钟', hint_recent)

    def test_dedupe_current_turn_kb_messages_keeps_first_hit_and_prevents_bloat(self):
        from web.views.friend.message.chat.graph import _dedupe_current_turn_kb_messages

        repeated_passage = {'source': 'guide.md', 'section': '计费', 'content': '按 token 计费' * 50}
        msgs = [
            SystemMessage('sys'),
            HumanMessage('怎么收费'),
            AIMessage('', tool_calls=[{'id': 'c1', 'name': 'search_knowledge_base', 'args': {'query': '计费'}}]),
            ToolMessage(json.dumps({'status': 'hit', 'passages': [repeated_passage]}), tool_call_id='c1'),
            AIMessage('', tool_calls=[{'id': 'c2', 'name': 'search_knowledge_base', 'args': {'query': '收费'}}]),
            ToolMessage(json.dumps({'status': 'hit', 'passages': [repeated_passage]}), tool_call_id='c2'),
        ]
        deduped = _dedupe_current_turn_kb_messages(msgs)
        p1 = json.loads(deduped[3].content)
        p2 = json.loads(deduped[5].content)
        self.assertEqual(len(p1['passages']), 1)
        self.assertEqual(len(p2['passages']), 0)
        self.assertTrue(p2['deduplicated'])

    def test_single_pass_streaming_persists_affective_state_without_duplicate_tokens(self):
        from contextlib import ExitStack
        from langgraph.checkpoint.memory import MemorySaver
        from web.chat_runtime import iter_chat_events
        from web.views.friend.message.chat import graph as graph_mod

        captured_messages = []

        def fake_stream(messages):
            captured_messages.append(list(messages))
            if len(captured_messages) == 1:
                yield AIMessageChunk(content='[m|angry|窝火|')
                yield AIMessageChunk(content='6|先顶回去] 别跟我来这套。')
            else:
                yield AIMessageChunk(content='[m|neutral|松口|2|别扭应下] 行吧。')

        llm = SimpleNamespace(stream=fake_stream, invoke=lambda m: AIMessage('fallback'))
        llm.bind_tools = lambda _, **kwargs: llm

        with ExitStack() as stack:
            stack.enter_context(patch.object(graph_mod, 'ChatOpenAI', return_value=llm))
            stack.enter_context(patch.object(graph_mod, 'get_checkpointer', return_value=MemorySaver()))
            app = graph_mod.ChatGraph.create_app()
            cfg = {'configurable': {'thread_id': 'single-pass-mind'}}

            events1 = list(iter_chat_events(app, {
                'messages': [SystemMessage('sys'), HumanMessage('你咋回事')],
                'steps': 0, 'friend_id': self.friend.id, 'mind_monologue_enabled': True,
                'temporal_hint': '当前本地时间：2026-12-15 21:00',
            }, cfg))
            contents1 = ''.join(e['content'] for e in events1 if e.get('content'))
            self.assertEqual(contents1, '[m|angry|窝火|6|先顶回去] 别跟我来这套。')
            state1 = app.get_state(cfg).values
            self.assertEqual(state1['affective_state'], {'mood': '窝火', 'tension': 6, 'stance': '先顶回去'})
            self.assertEqual(state1['messages'][-1].content, '别跟我来这套。')

            events2 = list(iter_chat_events(app, {
                'messages': [HumanMessage('算了不气了')],
                'steps': 0, 'friend_id': self.friend.id, 'mind_monologue_enabled': True,
                'temporal_hint': '当前本地时间：2026-12-15 21:02',
            }, cfg))
            self.assertTrue(any('窝火' in (m.content or '') for m in captured_messages[1] if isinstance(m, SystemMessage)))
            self.assertEqual(''.join(e['content'] for e in events2 if e.get('content')), '[m|neutral|松口|2|别扭应下] 行吧。')
            state2 = app.get_state(cfg).values
            self.assertEqual(state2['affective_state'], {'mood': '松口', 'tension': 2, 'stance': '别扭应下'})

    def test_advisor_tool_turn_suppresses_preamble_draft_and_strips_second_pass_mind_tag(self):
        from contextlib import ExitStack
        from langgraph.checkpoint.memory import MemorySaver
        from web.chat_runtime import iter_chat_events
        from web.views.friend.message.chat import graph as graph_mod

        advisor = Character.objects.create(
            author=self.profile,
            name='Agent 面试陪练官',
            profile='模拟大模型应用开发实习面试官。',
            photo='test.png',
            background_image='test.png',
        )
        advisor_friend = Friend.objects.create(me=self.profile, character=advisor)
        call_count = {'n': 0}

        def fake_invoke(_msgs):
            call_count['n'] += 1
            return AIMessage(
                content='行，那从 RAG 开始。',
                tool_calls=[{'id': 'call_rag_1', 'name': 'search_knowledge_base', 'args': {'query': 'RAG 检索'}}],
            )

        def fake_stream(_msgs):
            call_count['n'] += 1
            yield AIMessageChunk(content='[m|neutral|专注|3|好嘞直接问]\n')
            yield AIMessageChunk(content='你的 RAG 链路里召回和重排是怎么做的？')

        llm = SimpleNamespace(stream=fake_stream, invoke=fake_invoke)
        llm.bind_tools = lambda _, **kwargs: llm

        with ExitStack() as stack:
            stack.enter_context(patch.object(graph_mod, 'ChatOpenAI', return_value=llm))
            stack.enter_context(patch.object(graph_mod, 'get_checkpointer', return_value=MemorySaver()))
            stack.enter_context(patch.object(graph_mod, 'get_cached_knowledge_stores', return_value=(object(), object())))
            stack.enter_context(patch.object(graph_mod, 'published_document_versions', return_value={}))
            stack.enter_context(patch.object(
                graph_mod,
                'hybrid_retrieve',
                return_value=[{'source': '面试考点.md', 'section': '2. RAG', 'content': 'Hit@3 与 MRR@3 考点'}],
            ))
            app = graph_mod.ChatGraph.create_app()
            cfg = {'configurable': {'thread_id': 'advisor-preamble-leak'}}
            parser = EmotionPrefixParser()
            outputs = []
            for ev in iter_chat_events(app, {
                'messages': [SystemMessage('sys'), HumanMessage('先从 RAG 问吧')],
                'steps': 0,
                'friend_id': advisor_friend.id,
                'character_id': advisor.id,
                'mind_monologue_enabled': True,
            }, cfg):
                if ev.get('content'):
                    _, clean = parser.feed(ev['content'])
                    if clean:
                        outputs.append(clean)
            _, tail = parser.flush()
            if tail:
                outputs.append(tail)

        rendered = ''.join(outputs)
        self.assertEqual(rendered, '你的 RAG 链路里召回和重排是怎么做的？')
        self.assertNotIn('行，那从 RAG 开始', rendered)
        self.assertNotIn('[m|', rendered)
        self.assertEqual(app.get_state(cfg).values['messages'][-1].content, '你的 RAG 链路里召回和重排是怎么做的？')

    def test_opener_guard_rewrites_stiff_openers_without_delaying_normal_text(self):
        from web.views.friend.message.chat.voice_emotion import ChatOpenerGuard, sanitize_reply_opener

        # 普通文本首块零缓冲直接放行
        g_normal = ChatOpenerGuard()
        self.assertEqual(g_normal.feed('我刚才还在想这事'), '我刚才还在想这事')
        self.assertEqual(g_normal.flush(), '')

        # 分片推入“那挺好，我这边也...” -> 去掉“那挺好，”并顺滑“我这边”成“我”
        g_stiff = ChatOpenerGuard()
        chunks = ['那', '挺好，', '我去盛碗', '白饭。']
        out = [g_stiff.feed(c) for c in chunks]
        out.append(g_stiff.flush())
        self.assertEqual(''.join(out), '我去盛碗白饭。')

        # 客服前缀与仅有孤立短词时的边界保底
        self.assertEqual(sanitize_reply_opener('我这边也去弄点吃的'), '我也去弄点吃的')
        self.assertEqual(sanitize_reply_opener('行行行，我知道了'), '我知道了')
        self.assertEqual(sanitize_reply_opener('行吧。'), '行吧。')

        # 双主语“我+角色名”流式与整句过滤（保留“我叫XX”和“喊我XX”）
        g_alias = ChatOpenerGuard(self_aliases=('大肥鱼', '鲸鱼娘'))
        streamed = [
            g_alias.feed('你好呀，我'),
            g_alias.feed('鲸鱼'),
            g_alias.feed('娘刚睡醒，别老喊我大肥鱼。'),
            g_alias.flush(),
        ]
        self.assertEqual(''.join(streamed), '你好呀，我刚睡醒，别老喊我大肥鱼。')
        self.assertEqual(
            sanitize_reply_opener('你好呀，我叫鲸鱼娘，只是尾巴大一点。', self_aliases=('大肥鱼', '鲸鱼娘')),
            '你好呀，我叫鲸鱼娘，只是尾巴大一点。',
        )
        # 日常分句直接拿角色名当自述主语时也自动纠正为单个“我”
        g_third = ChatOpenerGuard(self_aliases=('大肥鱼', '鲸鱼娘'))
        third_out = [
            g_third.feed('今天啊，鲸鱼'),
            g_third.feed('娘刚睡醒，准备出门逛逛。'),
            g_third.flush(),
        ]
        self.assertEqual(''.join(third_out), '今天啊，我刚睡醒，准备出门逛逛。')

    def test_first_tts_chunk_flushes_on_meaningful_comma_pause_only_for_first_packet(self):
        from web.views.friend.message.chat.tts_client import should_flush_tts_chunk

        # 过短寒暄如“嗯，”不单独切段，保证首音韵律自然
        self.assertFalse(should_flush_tts_chunk('嗯，', first_chunk=True))
        self.assertFalse(should_flush_tts_chunk('今天好累', first_chunk=True))
        # 首段满 8 字遇逗号停顿即提早发包给 TTS，减少等待句末句号的延迟
        self.assertTrue(should_flush_tts_chunk('今天实在太累了，', first_chunk=True))
        # 首段满 6 字遇逗号或“……”停顿即提早发包，减少等待句末延迟
        self.assertTrue(should_flush_tts_chunk('嗨，你来啦……', first_chunk=True))
        self.assertTrue(should_flush_tts_chunk('今天实在太累了，', first_chunk=True))
        # 后续分片恢复整句 / 48 字聚合策略，仅遇终结标点或满长才切段
        self.assertFalse(should_flush_tts_chunk('先躺下来歇一会儿吧，', first_chunk=False))
        self.assertTrue(should_flush_tts_chunk('先躺下来歇一会儿吧。', first_chunk=False))

    def test_sanitize_tts_text_and_multiline_mind_tag_strip(self):
        from web.views.friend.message.chat.tts_client import dashscope_run_task_payload, sanitize_tts_text
        from web.views.friend.message.chat.voice_emotion import ChatOpenerGuard, infer_tts_emotion, strip_mind_prefix

        self.assertEqual(sanitize_tts_text('一起去看看吧？♪ **记得带伞**'), '一起去看看吧？ 记得带伞')
        self.assertEqual(sanitize_tts_text('*轻轻眨了眨眼* 别难过呀'), '别难过呀')
        self.assertEqual(infer_tts_emotion('嗨，终于见面了呀♪'), 'happy')
        self.assertEqual(infer_tts_emotion('心里肯定沉甸甸的吧，别难过'), 'sad')
        self.assertEqual(infer_tts_emotion('这也太离谱了吧'), 'angry')
        self.assertEqual(infer_tts_emotion('先坐下喝杯水吧'), 'neutral')
        clean, emo, mind = strip_mind_prefix('[m|happy|雀跃|3|好开心]\n\n嗨……你好呀。')
        self.assertEqual(emo, 'happy')
        self.assertEqual(mind['mood'], '雀跃')
        self.assertEqual(clean, '嗨……你好呀。')

        # 系统预置音色保留动态语速情绪参数；复刻音色走零样本原声通道，禁用 instruction 与变调防止音色失真
        payload_preset = dashscope_run_task_payload('tid-1', 'cosyvoice-v3-flash', 'longxiaochun_v3', emotion='happy')
        self.assertGreater(payload_preset['payload']['parameters']['rate'], 1.0)
        payload_cloned = dashscope_run_task_payload('tid-2', 'cosyvoice-v3.5-plus', 'cosyvoice-v3.5-plus-cyrene35-demo', emotion='happy')
        self.assertNotIn('instruction', payload_cloned['payload']['parameters'])
        self.assertNotIn('pitch', payload_cloned['payload']['parameters'])
        self.assertNotIn('rate', payload_cloned['payload']['parameters'])

        guard = ChatOpenerGuard()
        streamed = ''.join([
            guard.feed('先别急着下定论。'),
            guard.feed('你现在更怕的是'),
            guard.feed('找不到工作，'),
            guard.feed('还是更怕家里人不满意？'),
            guard.flush(),
        ])
        self.assertEqual(streamed, '先别急着下定论。')

    def test_cancellable_queue_event_wakes_next_text_and_cleans_waiter(self):
        from web.views.friend.message.chat.tts_client import next_text_chunk

        run = ChatRun()
        text_q = CancellableQueue(run)

        async def scenario():
            def producer():
                threading.Event().wait(0.005)
                text_q.put('你好呀，')

            thread = threading.Thread(target=producer, daemon=True)
            thread.start()
            peeked = await next_text_chunk(text_q, peek=True)
            consumed = await next_text_chunk(text_q)
            thread.join(timeout=1)
            return peeked, consumed

        peeked, consumed = asyncio.run(scenario())
        self.assertEqual(peeked, '你好呀，')
        self.assertEqual(consumed, '你好呀，')
        self.assertEqual(text_q._async_waiters, [])

    def test_cloned_voice_prestarts_run_task_and_skips_finish_task_on_empty_abort(self):
        from web.views.friend.message.chat.tts_client import stream_dashscope_tts

        def make_socket(events_before_finish):
            sent = []
            closed = {'flag': False}
            text_done = asyncio.Event()
            recv_queue = asyncio.Queue()
            recv_queue.put_nowait(json.dumps({'header': {'event': 'task-started'}}))

            class FakeSocket:
                close_code = None

                async def __aenter__(self):
                    return self

                async def __aexit__(self, *args):
                    closed['flag'] = True
                    self.close_code = 1000

                async def send(self, raw):
                    payload = json.loads(raw)
                    sent.append(payload)
                    action = (payload.get('header') or {}).get('action')
                    if action == 'finish-task':
                        text_done.set()

                async def recv(self):
                    return await recv_queue.get()

                def __aiter__(self):
                    async def gen():
                        for ev in events_before_finish:
                            yield ev
                        await text_done.wait()
                        yield json.dumps({'header': {'event': 'task-finished'}})
                    return gen()

            return FakeSocket(), sent, closed

        # 场景A：复刻音色在 text_q 尚未进字时就提前发送 run-task 握手，进字后直接 continue-task
        async def case_a():
            run = ChatRun()
            text_q, out_q = CancellableQueue(run), CancellableQueue(run)
            sock, sent, _ = make_socket([b'pcm-bytes'])
            run_task_seen = asyncio.Event()

            orig_send = sock.send

            async def wrapped_send(raw):
                await orig_send(raw)
                if json.loads(raw)['header']['action'] == 'run-task':
                    run_task_seen.set()

            sock.send = wrapped_send

            async def connect(*a, **k):
                return sock

            task = asyncio.create_task(
                stream_dashscope_tts(text_q, out_q, 'cosyvoice-v3.5-plus-cyrene35-demo', connect_fn=connect)
            )
            await asyncio.wait_for(run_task_seen.wait(), timeout=1.0)
            self.assertEqual([p['header']['action'] for p in sent], ['run-task'])
            text_q.put('终于等到你啦，')
            text_q.put(None)
            await asyncio.wait_for(task, timeout=1.0)
            return sent, out_q.get_nowait()

        sent_a, audio_item = asyncio.run(case_a())
        self.assertEqual([p['header']['action'] for p in sent_a], ['run-task', 'continue-task', 'finish-task'])
        self.assertIn('audio', audio_item)

        # 场景B：已预启动后遇到空正文/中断（放回 None），直接关闭连接，绝不发 finish-task
        async def case_b():
            run = ChatRun()
            text_q, out_q = CancellableQueue(run), CancellableQueue(run)
            sock, sent, closed = make_socket([])
            run_task_seen = asyncio.Event()
            orig_send = sock.send

            async def wrapped_send(raw):
                await orig_send(raw)
                if json.loads(raw)['header']['action'] == 'run-task':
                    run_task_seen.set()

            sock.send = wrapped_send

            async def connect(*a, **k):
                return sock

            task = asyncio.create_task(
                stream_dashscope_tts(text_q, out_q, 'cosyvoice-v3.5-plus-cyrene35-demo', connect_fn=connect)
            )
            await asyncio.wait_for(run_task_seen.wait(), timeout=1.0)
            text_q.put(None)
            await asyncio.wait_for(task, timeout=1.0)
            return sent, closed['flag']

        sent_b, closed_b = asyncio.run(case_b())
        self.assertEqual([p['header']['action'] for p in sent_b], ['run-task'])
        self.assertTrue(closed_b)

        # 场景C：入队首元素已是 None（如秒触发确认门），连 run-task 也不发送
        async def case_c():
            run = ChatRun()
            text_q, out_q = CancellableQueue(run), CancellableQueue(run)
            text_q.put(None)
            sock, sent, closed = make_socket([])

            async def connect(*a, **k):
                return sock

            await stream_dashscope_tts(text_q, out_q, 'cosyvoice-v3.5-plus-cyrene35-demo', connect_fn=connect)
            return sent, closed['flag']

        sent_c, closed_c = asyncio.run(case_c())
        self.assertEqual(sent_c, [])
        self.assertTrue(closed_c)
