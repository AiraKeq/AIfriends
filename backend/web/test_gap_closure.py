import asyncio
import hashlib
import json
import tempfile
import threading
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, SimpleTestCase, override_settings
from langchain_core.documents import Document
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage
from langgraph.checkpoint.memory import MemorySaver
from rest_framework.test import APIClient, APIRequestFactory

from web.chat_cancellation import CURRENT_CHAT_RUN, ChatRun, ChatRunCancelled, invoke_chat_model
from web.chat_runtime import iter_chat_events
from web.models.character import Character
from web.models.friend import Friend, FriendMessage
from web.models.knowledge import ChatTraceLog, KnowledgeDocument
from web.models.user import UserProfile
from web.throttling import EndpointThrottle, client_ip
from web.views.friend.message.chat import graph as graph_mod
from web.views.friend.message.chat.service import record_chat_trace, resume_friend_chat
from web.views.friend.message.memory import update as summary_mod
from web.views.user.account.captcha import validate_captcha


class StreamingContractTests(SimpleTestCase):
    def test_tts_failure_after_finish_does_not_wait_for_second_sentinel(self):
        from web.views.friend.message.chat.chat import MessageChatView
        from web.chat_cancellation import CancellableQueue
        run = ChatRun()
        queue = CancellableQueue(run)
        queue.put(None)
        self.assertIsNone(queue.get())
        asyncio.run(asyncio.wait_for(MessageChatView().drain_text_q(queue), timeout=.3))

    def test_memory_interrupt_with_no_text_does_not_start_tts_task(self):
        from web.views.friend.message.chat.chat import MessageChatView
        from web.chat_cancellation import CancellableQueue
        run = ChatRun()
        text_q, out_q = CancellableQueue(run), CancellableQueue(run)
        text_q.put(None)
        sent = []
        class Socket:
            async def send(self, data):
                sent.append(data)
            async def __aenter__(self):
                return self
            async def __aexit__(self, *args):
                pass
        async def connect(*a, **k):
            return Socket()
        with patch('web.views.friend.message.chat.chat.websockets.connect', side_effect=connect), \
                patch('web.views.friend.message.chat.chat._dbg'):
            asyncio.run(MessageChatView().tts_loop_dashscope(text_q, out_q, 'longanyang'))
        self.assertEqual(sent, [])

    def test_tts_disabled_skips_tts_worker_and_streams_over_queue_limit(self):
        from web.views.friend.message.chat.chat import MessageChatView, _parse_tts_enabled

        self.assertTrue(_parse_tts_enabled(None))
        self.assertTrue(_parse_tts_enabled(True))
        self.assertFalse(_parse_tts_enabled(False))
        self.assertFalse(_parse_tts_enabled('false'))
        self.assertFalse(_parse_tts_enabled('0'))

        chunks = [{'content': f'第{i}句，'} for i in range(45)]
        chunks.append({'usage': {'input_tokens': 5, 'output_tokens': 45, 'total_tokens': 50}})
        friend = SimpleNamespace(
            pk=1,
            id=1,
            character=SimpleNamespace(name='测试角色', voice=None, is_demo=False, knowledge_scope='global_only'),
            me=SimpleNamespace(user=SimpleNamespace(is_authenticated=True)),
        )
        fake_app = SimpleNamespace(get_state=lambda _cfg: SimpleNamespace(values={}, tasks=()))
        view = MessageChatView()
        with patch.object(view, 'tts_worker') as mock_tts, \
                patch('web.views.friend.message.chat.chat.iter_chat_events', return_value=iter(chunks)), \
                patch('web.views.friend.message.chat.chat.record_friend_message'), \
                patch('web.views.friend.message.chat.chat.record_chat_trace'), \
                patch('web.views.friend.message.chat.chat.get_pending_interrupt', return_value=None):
            raw_frames = list(
                view.event_stream(
                    fake_app,
                    {'messages': [HumanMessage('你好')], 'turn_id': 't-mute'},
                    {'configurable': {'thread_id': 'friend-1'}},
                    friend,
                    '你好',
                    tts_enabled=False,
                )
            )
        mock_tts.assert_not_called()
        payloads = [
            json.loads(frame[6:])
            for frame in raw_frames
            if frame.startswith('data: ') and frame.strip() != 'data: [DONE]'
        ]
        self.assertEqual(len([p for p in payloads if 'content' in p]), 45)
        self.assertEqual([p for p in payloads if 'audio' in p], [])

    def test_first_answer_arrives_before_completion_without_planner_text_or_duplicate(self):
        completed, release = threading.Event(), threading.Event()
        planner = SimpleNamespace(invoke=lambda _: AIMessage('不可见的规划文字', tool_calls=[
            {'id': 'ready', 'name': 'compose_answer', 'args': {}}],
            usage_metadata={'input_tokens': 10, 'output_tokens': 4, 'total_tokens': 14}))
        def stream(_):
            yield AIMessageChunk('首段。', id='answer')
            if not release.wait(3):
                raise TimeoutError('首段未及时交付')
            yield AIMessageChunk('尾段。', id='answer')
            completed.set()
            yield AIMessageChunk('', id='answer', usage_metadata={'input_tokens': 20, 'output_tokens': 6, 'total_tokens': 26})
        llm = SimpleNamespace(stream=stream, bind_tools=lambda *a, **k: planner)
        with patch.object(graph_mod, 'ChatOpenAI', return_value=llm), \
                patch.object(graph_mod, 'get_checkpointer', return_value=MemorySaver()):
            app = graph_mod.ChatGraph.create_app()
            events = iter_chat_events(app, {'messages': [HumanMessage('你好')], 'steps': 0},
                                      {'configurable': {'thread_id': 'incremental'}})
            seen = []
            for event in events:
                seen.append(event)
                if event.get('content'):
                    self.assertFalse(completed.is_set())
                    release.set()
                    break
            seen.extend(events)
        self.assertEqual(''.join(e.get('content', '') for e in seen), '首段。尾段。')
        self.assertEqual([e['usage'] for e in seen if 'usage' in e][-1]['total_tokens'], 40)
        self.assertTrue(completed.is_set())

    def test_async_stream_cancel_closes_generator(self):
        run, closed = ChatRun(), threading.Event()
        async def astream(_):
            try:
                yield AIMessageChunk('首字')
                await asyncio.Event().wait()
            finally:
                closed.set()
        token = CURRENT_CHAT_RUN.set(run)
        try:
            with self.assertRaises(ChatRunCancelled):
                invoke_chat_model(SimpleNamespace(astream=astream), [], writer=lambda _: run.cancel())
        finally:
            run.close_model()
            CURRENT_CHAT_RUN.reset(token)
        self.assertTrue(closed.is_set())

    def test_role_priority_and_chunk_version_survive_retrieval(self):
        from web.documents.utils.retriever import hybrid_retrieve
        docs = [(Document(page_content='全局价格20元', metadata={'character_id': 'global', 'doc_id': '11', 'chunk_id': 'g'}), .1),
                (Document(page_content='角色价格10元', metadata={'character_id': '7', 'doc_id': '12', 'chunk_id': 'r'}), .2),
                (Document(page_content='别人的资料', metadata={'character_id': '8'}), .01)]
        results = hybrid_retrieve('价格', SimpleNamespace(similarity_search_with_score=lambda *a, **k: docs),
                                  mode='vector', allowed_scopes=('7', 'global'), preferred_scope='7',
                                  published_versions={'11': 1, '12': 3})
        self.assertEqual([r['character_id'] for r in results], ['7', 'global'])
        self.assertEqual((results[0]['chunk_id'], results[0]['version']), ('r', 3))


@override_settings(API_THROTTLE_ENABLED=True)
class RequestProtectionTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    def test_chat_bucket_and_cancellation_remains_available(self):
        factory = APIRequestFactory()
        request = factory.post('/api/friend/message/chat/', {}, format='json', REMOTE_ADDR='203.0.113.10')
        request.user = SimpleNamespace(pk=10, is_authenticated=True)
        with override_settings(API_THROTTLE_RATES={'user': '100/min', 'chat_ip': '100/min', 'chat_user': '2/min'}):
            throttle = EndpointThrottle()
            self.assertTrue(throttle.allow_request(request, None))
            self.assertTrue(throttle.allow_request(request, None))
            self.assertFalse(throttle.allow_request(request, None))
            self.assertGreater(throttle.wait(), 0)
            request.path = '/api/friend/message/chat/cancel/'
            self.assertTrue(EndpointThrottle().allow_request(request, None))

    def test_untrusted_client_cannot_rotate_forwarded_ip(self):
        req = APIRequestFactory().get('/', REMOTE_ADDR='203.0.113.10', HTTP_X_REAL_IP='198.51.100.2')
        self.assertEqual(client_ip(req), '203.0.113.10')
        with override_settings(TRUSTED_PROXY_IPS=['203.0.113.10']):
            self.assertEqual(client_ip(req), '198.51.100.2')

    def test_captcha_consumed_on_wrong_answer_and_expires(self):
        cache.set('registration-captcha:one', hashlib.sha256(b'ABCDE').hexdigest(), 300)
        self.assertFalse(validate_captcha('one', 'wrong'))
        self.assertFalse(validate_captcha('one', 'ABCDE'))
        cache.set('registration-captcha:two', hashlib.sha256(b'ABCDE').hexdigest(), 300)
        self.assertTrue(validate_captcha('two', 'abcde'))
        self.assertFalse(validate_captcha('two', 'ABCDE'))
        cache.set('registration-captcha:expired', 'value', 0)
        self.assertFalse(validate_captcha('expired', 'value'))


@override_settings(API_THROTTLE_ENABLED=False)
class SecurityAndAccountingTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='owner', password='Unit-test-strong-92!')
        self.profile = UserProfile.objects.create(user=self.user)
        self.character = Character.objects.create(author=self.profile, name='隔离角色', profile='测试')
        self.friend = Friend.objects.create(me=self.profile, character=self.character)
        self.client = APIClient()
        cache.clear()

    def test_private_original_requires_owner_and_direct_media_is_denied(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            doc = KnowledgeDocument.objects.create(owner=self.profile, character=self.character, title='私有',
                source_name='private.md', file=SimpleUploadedFile('private.md', b'private evidence'))
            self.assertEqual(self.client.get(doc.file.url).status_code, 404)
            from backend.urls import serve_public_media
            for path in [doc.file.name.upper(), 'public/../'+doc.file.name, doc.file.name.replace('/', '\\')]:
                self.assertEqual(serve_public_media(APIRequestFactory().get('/'), path).status_code, 404)
            endpoint = f'/api/knowledge/documents/{doc.id}/download/'
            self.assertIn(self.client.get(endpoint).status_code, (401, 403))
            stranger = User.objects.create_user(username='stranger')
            self.client.force_authenticate(stranger)
            self.assertEqual(self.client.get(endpoint).status_code, 404)
            self.client.force_authenticate(self.user)
            response = self.client.get(endpoint)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(b''.join(response.streaming_content), b'private evidence')
            response.close()

    def test_registration_requires_captcha_and_password_validation(self):
        response = self.client.post('/api/user/account/register/', {'username': 'new_user', 'password': '123'}, format='json')
        self.assertEqual(response.status_code, 400)
        cache.set('registration-captcha:valid', hashlib.sha256(b'ABCDE').hexdigest(), 300)
        response = self.client.post('/api/user/account/register/', {'username': 'new_user', 'password': '123',
                                   'challenge_id': 'valid', 'captcha': 'ABCDE'}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(username='new_user').exists())

    def test_captcha_endpoint_returns_png_without_answer(self):
        response = self.client.get('/api/user/account/captcha/')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['image'].startswith('data:image/png;base64,'))
        self.assertNotIn('answer', response.data)

    def test_registered_password_whitespace_is_preserved_at_login(self):
        password = '  Unit-test-spaces-92!  '
        cache.set('registration-captcha:spaced', hashlib.sha256(b'ABCDE').hexdigest(), 300)
        response = self.client.post('/api/user/account/register/', {
            'username': 'spaced_user', 'password': password,
            'challenge_id': 'spaced', 'captcha': 'ABCDE',
        }, format='json')
        self.assertEqual(response.data['result'], 'success')
        response = self.client.post('/api/user/account/login/', {
            'username': ' spaced_user ', 'password': password,
        }, format='json')
        self.assertEqual(response.data['result'], 'success')
        response = self.client.post('/api/user/account/login/', {
            'username': 'spaced_user', 'password': password.strip(),
        }, format='json')
        self.assertEqual(response.data['result'], '用户名或密码错误')
        for data in ({}, {'username': [], 'password': password},
                     {'username': 'spaced_user', 'password': 123},
                     {'username': 'spaced_user', 'password': 'x' * 129}):
            with self.subTest(data=data), patch('django.contrib.auth.authenticate') as authenticate:
                self.assertEqual(self.client.post('/api/user/account/login/', data, format='json').status_code, 400)
                authenticate.assert_not_called()

    @override_settings(BOT_API_SECRET='test-bot-secret')
    def test_bot_resume_without_pending_confirmation_returns_conflict(self):
        with patch('web.views.bot.views._get_approved_binding', return_value=(SimpleNamespace(tts_enabled=True), None)), \
                patch('web.views.bot.views._resolve_active_friend', return_value=self.friend), \
                patch('web.views.bot.views.resume_bot_chat', return_value={'error': '没有待确认的记忆', 'content': '', 'interrupt': None}), \
                patch('web.views.bot.views.synthesize_wav_base64') as tts:
            response = self.client.post('/api/bot/chat/resume/', {'qq_id': 'synthetic', 'approve': True},
                                        format='json', HTTP_X_BOT_SECRET='test-bot-secret')
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.data['result'], 'error')
        tts.assert_not_called()

    @override_settings(BOT_API_SECRET='test-bot-secret')
    def test_bot_summary_clear_rejects_inflight_summary_result(self):
        self.friend.memory = '授权事实'
        self.friend.session_summary = '旧摘要'
        self.friend.save(update_fields=['memory', 'session_summary'])
        revision = self.friend.summary_revision
        message = FriendMessage.objects.create(friend=self.friend, user_message='合成问题', input='', output='合成回答')
        def clear_while_model_runs(*args, **kwargs):
            response = self.client.post('/api/bot/memory/', {'qq_id': 'synthetic', 'action': 'clear', 'target': 'all'},
                                        format='json', HTTP_X_BOT_SECRET='test-bot-secret')
            self.assertEqual(response.status_code, 200)
            return {'messages': [AIMessage('清空前启动的摘要')]}
        with patch('web.views.bot.views._get_approved_binding', return_value=(SimpleNamespace(), None)), \
                patch('web.views.bot.views._resolve_active_friend', return_value=self.friend), \
                patch.object(summary_mod.MemoryGraph, 'create_app', return_value=SimpleNamespace(invoke=clear_while_model_runs)):
            self.assertFalse(summary_mod.update_memory(self.friend, expected_revision=revision, through_id=message.id))
        self.friend.refresh_from_db()
        self.assertEqual((self.friend.memory, self.friend.session_summary), ('', ''))
        self.assertEqual(self.friend.summary_revision, revision + 1)
        self.assertEqual(self.friend.summary_message_id, message.id)

    def test_summary_and_chat_use_same_turn_and_missing_usage_is_unknown(self):
        import uuid
        turn = uuid.uuid4()
        FriendMessage.objects.create(friend=self.friend, turn_id=turn, user_message='合成问题', input='', output='合成回答')
        record_chat_trace(self.friend, '合成问题', 'web', 5, {'total_tokens': 10, 'complete': True}, turn_id=turn)
        fake = SimpleNamespace(invoke=lambda *a, **k: {'messages': [AIMessage('新摘要')]})
        with patch.object(summary_mod.MemoryGraph, 'create_app', return_value=fake):
            summary_mod.update_memory(self.friend, turn_id=turn)
        rows = ChatTraceLog.objects.filter(turn_id=turn)
        self.assertEqual(set(rows.values_list('stage', flat=True)), {'chat', 'summary'})
        self.assertFalse(rows.get(stage='summary').usage_complete)
        self.client.force_authenticate(self.user)
        summary = self.client.get('/api/observability/overview/').data['summary']
        self.assertEqual((summary['total_turns'], summary['total_stages'], summary['usage_incomplete_stages']), (1, 2, 1))

    def test_resume_keeps_turn_usage_and_does_not_repeat_prior_response(self):
        import uuid
        turn = str(uuid.uuid4())
        calls = iter([
            AIMessage('隐藏规划', tool_calls=[{'id': 'mem', 'name': 'save_memory', 'args': {'fact': '用户喜欢合成测试'}}]),
            AIMessage('新确认回复', usage_metadata={'input_tokens': 12, 'output_tokens': 3, 'total_tokens': 15}),
        ])
        llm = SimpleNamespace(invoke=lambda _: next(calls))
        llm.bind_tools = lambda *a, **k: llm
        with patch.object(graph_mod, 'ChatOpenAI', return_value=llm), \
                patch.object(graph_mod, 'get_checkpointer', return_value=MemorySaver()):
            app = graph_mod.ChatGraph.create_app()
            list(iter_chat_events(app, {'messages': [HumanMessage('我喜欢合成测试')], 'friend_id': self.friend.id,
                                        'turn_id': turn, 'steps': 0},
                                  {'configurable': {'thread_id': f'friend-{self.friend.id}'}}))
            result = resume_friend_chat(self.friend, False)
            duplicate = resume_friend_chat(self.friend, False)
        self.assertEqual(result['content'], '新确认回复')
        self.assertEqual(result['usage']['total_tokens'], 15)
        self.assertIn('error', duplicate)
        self.assertEqual(ChatTraceLog.objects.get(stage='resume').turn_id, uuid.UUID(turn))

        # 确认门恢复回复必须剥离内部 [m|...] 心智独白前缀，绝不透出给用户
        turn2 = str(uuid.uuid4())
        calls2 = iter([
            AIMessage('', tool_calls=[{'id': 'mem2', 'name': 'save_memory', 'args': {'fact': '用户喜欢温热乌龙茶'}}]),
            AIMessage('[m|happy|暖融融|3|他不想记那就算啦]\n\n好的，那我就不记下来啦。', usage_metadata={'input_tokens': 10, 'output_tokens': 8, 'total_tokens': 18}),
        ])
        llm2 = SimpleNamespace(invoke=lambda _: next(calls2))
        llm2.bind_tools = lambda *a, **k: llm2
        with patch.object(graph_mod, 'ChatOpenAI', return_value=llm2), \
                patch.object(graph_mod, 'get_checkpointer', return_value=MemorySaver()):
            app2 = graph_mod.ChatGraph.create_app()
            with patch.object(graph_mod.ChatGraph, 'create_app', return_value=app2):
                list(iter_chat_events(app2, {'messages': [HumanMessage('记住我爱喝温热乌龙茶')], 'friend_id': self.friend.id,
                                            'turn_id': turn2, 'steps': 0},
                                      {'configurable': {'thread_id': f'friend-{self.friend.id}'}}))
                resumed_clean = resume_friend_chat(self.friend, False)
        self.assertEqual(resumed_clean['content'], '好的，那我就不记下来啦。')
        self.assertNotIn('[m|', resumed_clean['content'])
        saved_msg = FriendMessage.objects.filter(friend=self.friend, turn_id=uuid.UUID(turn2)).first()
        self.assertIsNotNone(saved_msg)
        self.assertEqual(saved_msg.output, '好的，那我就不记下来啦。')

    def test_asr_uses_audio_data_uri_and_hides_provider_error(self):
        from web.views.friend.message.asr.asr import transcribe_pcm
        response = SimpleNamespace(raise_for_status=lambda: None,
                                   json=lambda: {'choices': [{'message': {'content': '合成语音'}}]})
        with patch.dict('os.environ', {'ASR_PROVIDER': 'dashscope', 'DASHSCOPE_API_KEY': 'fake'}), \
                patch('web.views.friend.message.asr.asr.requests.post', return_value=response) as post:
            self.assertEqual(transcribe_pcm(b'\x00\x00' * 100), '合成语音')
        self.assertTrue(post.call_args.kwargs['json']['messages'][0]['content'][0]['input_audio']['data'].startswith('data:audio/wav;base64,UklGR'))
        self.client.force_authenticate(self.user)
        with patch('web.views.friend.message.asr.asr.transcribe_pcm', side_effect=RuntimeError('secret')):
            result = self.client.post('/api/friend/message/asr/asr/', {'audio': SimpleUploadedFile('test.pcm', b'\x00\x00')})
        self.assertEqual(result.status_code, 502)
        self.assertNotIn('secret', str(result.data))

    def test_legacy_weak_password_login_is_blocked(self):
        weak = User.objects.create_user(username='legacy_weak', password='legacy_weak')
        UserProfile.objects.create(user=weak)
        response = self.client.post(
            '/api/user/account/login/',
            {'username': 'legacy_weak', 'password': 'legacy_weak'},
            format='json',
        )
        self.assertNotEqual(response.data.get('result'), 'success')
        self.assertIn('弱密码', response.data.get('result', ''))

    def test_anonymous_cannot_reach_gated_api_by_default(self):
        response = self.client.get('/api/observability/overview/')
        self.assertEqual(response.status_code, 401)

    def test_public_character_list_uses_same_404_for_missing_profile(self):
        ghost = User.objects.create_user(username='ghost_x', password='StrongPassword123!')
        response = self.client.get('/api/create/character/get_list/', {'user_id': ghost.id, 'items_count': 0})
        self.assertEqual(response.status_code, 404)

    def test_upload_rejects_encoded_traversal_and_mislabeled_pdf(self):
        self.client.force_authenticate(user=self.user)
        bad_name = SimpleUploadedFile('..%2ftrav.md', b'# ok\n', content_type='text/markdown')
        response = self.client.post(
            '/api/knowledge/documents/upload/',
            {'character_id': str(self.character.id), 'file': bad_name},
            format='multipart',
        )
        self.assertEqual(response.status_code, 400)
        fake_pdf = SimpleUploadedFile('fake.pdf', b'not a pdf', content_type='application/pdf')
        response = self.client.post(
            '/api/knowledge/documents/upload/',
            {'character_id': str(self.character.id), 'file': fake_pdf},
            format='multipart',
        )
        self.assertEqual(response.status_code, 400)

    def test_voice_list_hides_internal_voice_id_and_custom_api_is_admin_only(self):
        from web.models.character import Voice

        Voice.objects.create(name='公开音色', voice_id='cosyvoice-secret-account')
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/create/character/voice/get_list/')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['voices'])
        for voice in response.data['voices']:
            self.assertNotIn('voice_id', voice)
        response = self.client.get('/api/create/character/voice/custom/list/')
        self.assertEqual(response.status_code, 403)

    def test_message_history_hides_staff_and_omits_stranger_profile(self):
        staff = User.objects.create_superuser(
            username='root_x', email='root_x@example.com', password='StrongPassword123!'
        )
        UserProfile.objects.create(user=staff)
        peer = User.objects.create_user(username='peer_x', password='StrongPassword123!')
        peer_profile = UserProfile.objects.create(user=peer, profile='should not leak to strangers')
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/message/history/', {'peer_user_id': staff.id})
        self.assertEqual(response.status_code, 404)
        response = self.client.get('/api/message/history/', {'peer_user_id': peer.id})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('profile', response.data['peer'])
        from web.models.follow import UserFollow
        UserFollow.objects.create(follower=self.profile, following=peer_profile)
        response = self.client.get('/api/message/history/', {'peer_user_id': peer.id})
        self.assertIn('profile', response.data['peer'])

    @override_settings(SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO', 'https'), COOKIE_SECURE=False)
    def test_https_login_sets_secure_refresh_cookie(self):
        response = self.client.post(
            '/api/user/account/login/',
            {'username': 'owner', 'password': 'Unit-test-strong-92!'},
            format='json',
            HTTP_X_FORWARDED_PROTO='https',
        )
        self.assertEqual(response.data.get('result'), 'success')
        cookie = response.cookies.get('refresh_token')
        self.assertIsNotNone(cookie)
        self.assertTrue(cookie['secure'])

    def test_refresh_rotation_grace_then_rejects_old_token(self):
        login = self.client.post(
            '/api/user/account/login/',
            {'username': 'owner', 'password': 'Unit-test-strong-92!'},
            format='json',
        )
        self.assertEqual(login.data.get('result'), 'success')
        old_refresh = login.cookies['refresh_token'].value

        first = APIClient().post(
            '/api/user/account/refresh_token/',
            format='json',
            HTTP_COOKIE=f'refresh_token={old_refresh}',
        )
        self.assertEqual(first.status_code, 200)
        new_refresh = first.cookies['refresh_token'].value
        self.assertNotEqual(new_refresh, old_refresh)

        replay = APIClient().post(
            '/api/user/account/refresh_token/',
            format='json',
            HTTP_COOKIE=f'refresh_token={old_refresh}',
        )
        self.assertEqual(replay.status_code, 200)
        self.assertEqual(replay.cookies['refresh_token'].value, new_refresh)

        cache.clear()
        rejected = APIClient().post(
            '/api/user/account/refresh_token/',
            format='json',
            HTTP_COOKIE=f'refresh_token={old_refresh}',
        )
        self.assertEqual(rejected.status_code, 401)


class OperationalHardeningTests(TestCase):
    def test_configure_sqlite_wal_enables_wal_for_file_db_and_skips_memory(self):
        from django.db import connection
        from django.db.backends.sqlite3.base import DatabaseWrapper
        from web.apps import configure_sqlite_wal

        mem_conn = DatabaseWrapper({**connection.settings_dict, 'NAME': ':memory:'}, alias='wal_mem_test')
        try:
            configure_sqlite_wal(None, mem_conn)
        finally:
            mem_conn.close()

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / 'test_wal.sqlite3'
            disk_conn = DatabaseWrapper({**connection.settings_dict, 'NAME': str(db_path)}, alias='wal_disk_test')
            try:
                configure_sqlite_wal(None, disk_conn)
                with disk_conn.cursor() as cur:
                    mode = cur.execute('PRAGMA journal_mode;').fetchone()[0]
                    busy = cur.execute('PRAGMA busy_timeout;').fetchone()[0]
            finally:
                disk_conn.close()
        self.assertEqual(str(mode).lower(), 'wal')
        self.assertGreaterEqual(int(busy), 30000)

    def test_qqbot_pending_confirm_persists_across_reloads(self):
        import importlib.util

        bot_path = Path(__file__).resolve().parents[2] / 'qqbot' / 'bot.py'
        spec = importlib.util.spec_from_file_location('qqbot_bot_test_mod', bot_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        with tempfile.TemporaryDirectory() as tmpdir:
            state_file = Path(tmpdir) / '.qqbot_state.json'
            with patch.object(mod, 'QQBOT_STATE_FILE', state_file):
                mod.pending_memory_confirm.clear()
                mod.set_pending_confirm('123456', {'type': 'memory_confirm', 'fact': '用户喜欢绿茶'})
                loaded = mod._load_pending_confirms()
                self.assertEqual(loaded, {'123456': {'type': 'memory_confirm', 'fact': '用户喜欢绿茶'}})
                popped = mod.pop_pending_confirm('123456')
                self.assertEqual(popped['fact'], '用户喜欢绿茶')
                self.assertEqual(mod._load_pending_confirms(), {})

    def test_remove_friend_and_character_cascade_cleanup_memories_and_checkpoints(self):
        from contextlib import closing
        import sqlite3
        from langgraph.checkpoint.sqlite import SqliteSaver
        from web import memory_store
        from web.views.friend.message.chat import service as chat_service

        user = User.objects.create_user(username='cascade_user', password='StrongPass!987')
        profile = UserProfile.objects.create(user=user)
        char_a = Character.objects.create(author=profile, name='角色A', profile='人设A')
        char_b = Character.objects.create(author=profile, name='角色B', profile='人设B')
        friend_a = Friend.objects.create(me=profile, character=char_a)
        friend_keep = Friend.objects.create(me=profile, character=char_b)

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            ckpt_db = tmp_path / 'checkpoints.sqlite3'
            mem_dir = tmp_path / 'memory_lancedb'
            with closing(sqlite3.connect(str(ckpt_db))) as conn:
                conn.execute('PRAGMA journal_mode=WAL;')
                saver = SqliteSaver(conn)
                saver.setup()
                for fid in (friend_a.id, friend_keep.id):
                    tid = f'friend-{fid}'
                    conn.execute(
                        "INSERT INTO checkpoints (thread_id, checkpoint_ns, checkpoint_id, parent_checkpoint_id, type, checkpoint, metadata) VALUES (?, '', '0001', NULL, 'json', ?, ?)",
                        (tid, b'ckpt', b'{}'),
                    )
                    conn.execute(
                        "INSERT INTO writes (thread_id, checkpoint_ns, checkpoint_id, task_id, task_path, idx, channel, type, value) VALUES (?, '', '0001', 't', '', 0, 'm', 'json', ?)",
                        (tid, b'wr'),
                    )
                conn.commit()

            rows = [
                {
                    'id': f'f{fid}:m1',
                    'friend_id': str(fid),
                    'item_id': 1,
                    'kind': 'fact',
                    'text': f'记忆-{fid}',
                    'created_ts': 1.0,
                    'salience': 1.0,
                    'vector': [0.1, 0.2, 0.3],
                }
                for fid in (friend_a.id, friend_keep.id)
            ]
            with patch.object(memory_store, 'MEMORY_LANCEDB_DIR', mem_dir), \
                    patch.object(graph_mod, 'CHECKPOINT_DB', ckpt_db):
                memory_store._open_memory_lancedb_table(create_with_rows=rows)
                graph_mod.get_thread_lock(f'friend-{friend_a.id}')
                chat_service._get_summary_lock(friend_a.id)

                client = APIClient()
                client.force_authenticate(user=user)
                resp = client.post('/api/friend/remove/', {'friend_id': friend_a.id}, format='json')
                self.assertEqual(resp.status_code, 200)
                self.assertEqual(resp.data.get('result'), 'success')
                self.assertFalse(Friend.objects.filter(pk=friend_a.id).exists())
                self.assertNotIn(f'friend-{friend_a.id}', graph_mod._THREAD_LOCKS)
                self.assertNotIn(friend_a.id, chat_service._SUMMARY_LOCKS)

                with closing(sqlite3.connect(str(ckpt_db))) as check_c:
                    self.assertEqual(
                        check_c.execute('SELECT count(*) FROM checkpoints WHERE thread_id = ?', (f'friend-{friend_a.id}',)).fetchone()[0],
                        0,
                    )
                    self.assertEqual(
                        check_c.execute('SELECT count(*) FROM writes WHERE thread_id = ?', (f'friend-{friend_a.id}',)).fetchone()[0],
                        0,
                    )
                    self.assertEqual(
                        check_c.execute('SELECT count(*) FROM checkpoints WHERE thread_id = ?', (f'friend-{friend_keep.id}',)).fetchone()[0],
                        1,
                    )

                tbl = memory_store._open_memory_lancedb_table()
                rem_fids = {r['friend_id'] for r in tbl.to_arrow().to_pylist()}
                self.assertEqual(rem_fids, {str(friend_keep.id)})

                # 删除角色 B 时应连带清理其下好友 friend_keep 的向量与检查点
                resp_char = client.post('/api/create/character/remove/', {'character_id': char_b.id}, format='json')
                self.assertEqual(resp_char.status_code, 200)
                self.assertEqual(resp_char.data.get('result'), 'success')
                self.assertFalse(Friend.objects.filter(pk=friend_keep.id).exists())
                with closing(sqlite3.connect(str(ckpt_db))) as check_c:
                    self.assertEqual(check_c.execute('SELECT count(*) FROM checkpoints').fetchone()[0], 0)
                rem_after = memory_store._open_memory_lancedb_table().to_arrow().to_pylist()
                self.assertEqual(rem_after, [])

    def test_compact_checkpoints_command_and_incremental_prune(self):
        from contextlib import closing
        import sqlite3
        from typing import Annotated, TypedDict
        from django.core.management import call_command
        from langgraph.checkpoint.sqlite import SqliteSaver
        from langgraph.graph import END, START, StateGraph, add_messages
        from langgraph.types import Command, interrupt

        class MiniState(TypedDict):
            messages: Annotated[list, add_messages]

        def gate_node(_state: MiniState):
            approved = interrupt({'fact': '用户每周五学日语'})
            return {'messages': [HumanMessage(content=f'approved={approved}')]}

        builder = StateGraph(MiniState)
        builder.add_node('gate', gate_node)
        builder.add_edge(START, 'gate')
        builder.add_edge('gate', END)

        user = User.objects.create_user(username='compact_user', password='StrongPass!987')
        profile = UserProfile.objects.create(user=user)
        char = Character.objects.create(author=profile, name='整理测试角色', profile='人设')
        live_friend = Friend.objects.create(me=profile, character=char)

        with tempfile.TemporaryDirectory() as tmpdir:
            ckpt_db = Path(tmpdir) / 'checkpoints.sqlite3'
            with closing(sqlite3.connect(str(ckpt_db), check_same_thread=False)) as conn:
                conn.execute('PRAGMA journal_mode=WAL;')
                saver = SqliteSaver(conn)
                saver.setup()
                app = builder.compile(checkpointer=saver)
                cfg = {'configurable': {'thread_id': f'friend-{live_friend.id}'}}

                for turn in range(4):
                    app.invoke({'messages': [HumanMessage(f'round-{turn}')]}, cfg)
                    app.invoke(Command(resume=True), cfg)
                # 第 5 轮停留在确认门中断状态
                app.invoke({'messages': [HumanMessage('round-interrupt')]}, cfg)
                conn.execute(
                    "INSERT INTO checkpoints (thread_id, checkpoint_ns, checkpoint_id, parent_checkpoint_id, type, checkpoint, metadata) VALUES ('friend-99999', '', 'orphan-1', NULL, 'json', ?, ?)",
                    (b'orphan' * 512, b'{}'),
                )
                conn.execute(
                    "INSERT INTO writes (thread_id, checkpoint_ns, checkpoint_id, task_id, task_path, idx, channel, type, value) VALUES ('friend-99999', '', 'orphan-1', 't', '', 0, 'm', 'json', ?)",
                    (b'w',),
                )
                conn.commit()

            with patch.object(graph_mod, 'CHECKPOINT_DB', ckpt_db):
                # dry-run 不修改数据库
                call_command('compact_checkpoints', '--keep-last=3', '--dry-run')
                with closing(sqlite3.connect(str(ckpt_db))) as c:
                    self.assertGreater(c.execute('SELECT count(*) FROM checkpoints').fetchone()[0], 5)
                    self.assertEqual(c.execute("SELECT count(*) FROM checkpoints WHERE thread_id='friend-99999'").fetchone()[0], 1)

                # 真实裁剪并 VACUUM
                call_command('compact_checkpoints', '--keep-last=3')
                with closing(sqlite3.connect(str(ckpt_db))) as c:
                    self.assertEqual(c.execute("SELECT count(*) FROM checkpoints WHERE thread_id='friend-99999'").fetchone()[0], 0)
                    self.assertEqual(c.execute("SELECT count(*) FROM writes WHERE thread_id='friend-99999'").fetchone()[0], 0)
                    self.assertEqual(c.execute('SELECT count(*) FROM checkpoints WHERE thread_id=?', (f'friend-{live_friend.id}',)).fetchone()[0], 3)

                # 裁剪后仍可从确认门继续恢复对话
                with closing(sqlite3.connect(str(ckpt_db), check_same_thread=False)) as verify_conn:
                    resumed = builder.compile(checkpointer=SqliteSaver(verify_conn)).invoke(Command(resume='saved'), cfg)
                    self.assertTrue(any('approved=saved' in str(m.content) for m in resumed['messages']))

                # 在线轻量按单好友裁剪
                pruned, _ = graph_mod.prune_friend_checkpoints(live_friend.id, keep_last=2)
                self.assertGreaterEqual(pruned, 1)
                with closing(sqlite3.connect(str(ckpt_db))) as c:
                    self.assertEqual(c.execute('SELECT count(*) FROM checkpoints WHERE thread_id=?', (f'friend-{live_friend.id}',)).fetchone()[0], 2)

    def test_reconcile_stale_pending_documents_on_boot_and_list_poll(self):
        from datetime import timedelta
        from django.utils.timezone import now
        from web.apps import _is_serving_argv
        from web.documents.utils.publication import reconcile_stale_pending_documents

        self.assertTrue(_is_serving_argv(['/opt/aifriends/.venv/bin/gunicorn', 'backend.wsgi:application']))
        self.assertTrue(_is_serving_argv(['manage.py', 'runserver', '8000']))
        self.assertFalse(_is_serving_argv(['manage.py', 'compact_checkpoints']))
        self.assertFalse(_is_serving_argv(['manage.py', 'test']))

        user = User.objects.create_user(username='pending_heal_user', password='StrongPass!987')
        profile = UserProfile.objects.create(user=user)
        fresh_doc = KnowledgeDocument.objects.create(
            owner=profile,
            character=None,
            title='新上传文档',
            source_name='fresh.md',
            file=SimpleUploadedFile('fresh.md', b'# fresh'),
            file_type='md',
            file_size=7,
            version_group='global:fresh.md',
            version=1,
            is_active=False,
            status='pending',
        )
        stale_doc = KnowledgeDocument.objects.create(
            owner=profile,
            character=None,
            title='遗留僵死文档',
            source_name='stale.md',
            file=SimpleUploadedFile('stale.md', b'# stale'),
            file_type='md',
            file_size=7,
            version_group='global:stale.md',
            version=1,
            is_active=False,
            status='pending',
        )
        KnowledgeDocument.objects.filter(pk=stale_doc.pk).update(update_time=now() - timedelta(hours=2))

        client = APIClient()
        client.force_authenticate(user=user)
        resp = client.get('/api/knowledge/documents/')
        self.assertEqual(resp.status_code, 200)

        fresh_doc.refresh_from_db()
        stale_doc.refresh_from_db()
        self.assertEqual(fresh_doc.status, 'pending')
        self.assertEqual(stale_doc.status, 'failed')
        self.assertIn('超时', stale_doc.error_message)

        # 模拟重启收口（max_age_seconds=0）清理残留的 pending 记录
        reconciled = reconcile_stale_pending_documents(
            max_age_seconds=0,
            reason='服务重启导致后台入库中断，请删除后重新上传',
        )
        self.assertEqual(reconciled, 1)
        fresh_doc.refresh_from_db()
        self.assertEqual(fresh_doc.status, 'failed')
        self.assertIn('重启', fresh_doc.error_message)

    def test_tts_debug_logger_rotates_on_max_bytes(self):
        from web.views.friend.message.chat import chat as chat_mod

        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / 'tts_debug.log'
            chat_mod.close_tts_debug_logger()
            with patch.object(chat_mod, '_DEBUG_LOG', log_path), \
                    patch.object(chat_mod, '_DEBUG_LOG_MAX_BYTES', 180), \
                    patch.object(chat_mod, '_DEBUG_LOG_BACKUP_COUNT', 2):
                try:
                    for idx in range(18):
                        chat_mod._dbg(f'line-{idx:02d}-payload-abcdefg')
                finally:
                    chat_mod.close_tts_debug_logger()

            self.assertTrue(log_path.exists())
            self.assertTrue((Path(tmpdir) / 'tts_debug.log.1').exists())
            self.assertTrue((Path(tmpdir) / 'tts_debug.log.2').exists())
            self.assertFalse((Path(tmpdir) / 'tts_debug.log.3').exists())

    def test_qqbot_per_user_serial_lock_and_burst_queue_guard(self):
        import importlib.util

        bot_path = Path(__file__).resolve().parents[2] / 'qqbot' / 'bot.py'
        spec = importlib.util.spec_from_file_location('qqbot_bot_lock_test_mod', bot_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        async def run_scenario():
            started_u1 = []
            finished_u1 = []
            active_u1 = 0
            max_active_u1 = 0
            u1_first_entered = asyncio.Event()
            release_u1_first = asyncio.Event()
            u2_finished = asyncio.Event()
            sent_notices = []

            async def fake_send(_ws, uid, text='', **_kwargs):
                sent_notices.append((uid, text))

            async def fake_chat(_ws, _client, uid, text):
                nonlocal active_u1, max_active_u1
                if uid == 'u1':
                    active_u1 += 1
                    max_active_u1 = max(max_active_u1, active_u1)
                    started_u1.append(text)
                    try:
                        if text == 'm1':
                            u1_first_entered.set()
                            await release_u1_first.wait()
                        finished_u1.append(text)
                    finally:
                        active_u1 -= 1
                else:
                    u2_finished.set()

            with patch.object(mod, 'MAX_QUEUED_PER_USER', 2), \
                    patch.object(mod, 'send_private_msg', side_effect=fake_send), \
                    patch.object(mod, 'handle_chat', side_effect=fake_chat):
                ev = lambda uid, msg: {
                    'post_type': 'message',
                    'message_type': 'private',
                    'user_id': uid,
                    'self_id': 'bot_self',
                    'message': msg,
                }
                t1 = asyncio.create_task(mod.dispatch_event(None, None, ev('u1', 'm1')))
                await u1_first_entered.wait()

                # m2 排队等待，m3 超出每用户排队上限被温馨拦截，u2 完全并发不受影响，/帮助 不受聊天锁阻塞
                t2 = asyncio.create_task(mod.dispatch_event(None, None, ev('u1', 'm2')))
                t3 = asyncio.create_task(mod.dispatch_event(None, None, ev('u1', 'm3')))
                tu2 = asyncio.create_task(mod.dispatch_event(None, None, ev('u2', 'hi')))
                thelp = asyncio.create_task(mod.dispatch_event(None, None, ev('u1', '/帮助')))

                await asyncio.wait_for(asyncio.gather(t3, tu2, thelp), timeout=1.0)
                self.assertTrue(u2_finished.is_set())
                self.assertEqual(started_u1, ['m1'])

                release_u1_first.set()
                await asyncio.wait_for(asyncio.gather(t1, t2), timeout=1.0)

            return started_u1, finished_u1, max_active_u1, sent_notices

        started, finished, max_active, notices = asyncio.run(run_scenario())
        self.assertEqual(max_active, 1)
        self.assertEqual(started, ['m1', 'm2'])
        self.assertEqual(finished, ['m1', 'm2'])
        self.assertTrue(any(uid == 'u1' and '还在回复中' in msg for uid, msg in notices))
        self.assertTrue(any(uid == 'u1' and '操作指令' in msg for uid, msg in notices))
        self.assertEqual(mod._USER_LOCKS, {})
        self.assertEqual(mod._USER_QUEUE_DEPTH, {})

    def test_sync_backup_s3_signs_and_uploads_via_http(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        import importlib.util

        script_path = Path(__file__).resolve().parents[2] / 'deploy' / 'sync_backup_s3.py'
        spec = importlib.util.spec_from_file_location('sync_backup_s3_test_mod', script_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        captured = {}

        class Handler(BaseHTTPRequestHandler):
            def do_PUT(self):
                length = int(self.headers.get('Content-Length') or 0)
                captured['path'] = self.path
                captured['auth'] = self.headers.get('Authorization', '')
                captured['sha256'] = self.headers.get('x-amz-content-sha256', '')
                captured['body'] = self.rfile.read(length)
                self.send_response(200)
                self.end_headers()

            def log_message(self, format, *args):
                return

        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
        srv_thread.start()
        try:
            port = server.server_address[1]
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp = Path(tmpdir)
                archive = tmp / 'aifriends_data_20261228.tar.gz'
                payload = b'fake-tar-gz-payload-bytes-0123456789'
                archive.write_bytes(payload)

                env_file = tmp / '.env'
                env_file.write_text(
                    '\n'.join([
                        f'BACKUP_S3_ENDPOINT=http://127.0.0.1:{port}',
                        'BACKUP_S3_REGION=ap-guangzhou',
                        'BACKUP_S3_BUCKET=my-bucket',
                        'BACKUP_S3_ACCESS_KEY=ak_test',
                        'BACKUP_S3_SECRET_KEY=sk_test',
                        'BACKUP_S3_PREFIX=aifriends-backups/',
                        'BACKUP_S3_ADDRESSING_STYLE=path',
                    ]),
                    encoding='utf-8',
                )
                cfg = mod.load_s3_config(env_file)
                uploaded_url = mod.upload_backup_file(archive, cfg)
                self.assertTrue(uploaded_url.endswith('/my-bucket/aifriends-backups/aifriends_data_20261228.tar.gz'))
                self.assertEqual(captured['path'], '/my-bucket/aifriends-backups/aifriends_data_20261228.tar.gz')
                self.assertIn('AWS4-HMAC-SHA256 Credential=ak_test/', captured['auth'])
                self.assertEqual(captured['sha256'], hashlib.sha256(payload).hexdigest())
                self.assertEqual(captured['body'], payload)

                # virtual-hosted 模式（如腾讯云 COS / 阿里云 OSS S3 域名）不重复拼 bucket
                virt_url, virt_headers = mod.build_signed_put_request(
                    archive,
                    {
                        **cfg,
                        'endpoint': 'https://cos.ap-guangzhou.myqcloud.com',
                        'addressing_style': 'virtual',
                    },
                )
                self.assertEqual(
                    virt_url,
                    'https://my-bucket.cos.ap-guangzhou.myqcloud.com/aifriends-backups/aifriends_data_20261228.tar.gz',
                )
                self.assertEqual(virt_headers['Host'], 'my-bucket.cos.ap-guangzhou.myqcloud.com')

                dedup_url, dedup_headers = mod.build_signed_put_request(
                    archive,
                    {
                        **cfg,
                        'endpoint': 'https://my-bucket.cos.ap-guangzhou.myqcloud.com',
                        'addressing_style': 'virtual',
                    },
                )
                self.assertEqual(dedup_headers['Host'], 'my-bucket.cos.ap-guangzhou.myqcloud.com')
                self.assertEqual(dedup_url, virt_url)
        finally:
            server.shutdown()
            server.server_close()
            srv_thread.join(timeout=1)
