import json
import tempfile
import uuid
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from langchain_core.messages import AIMessage, HumanMessage
from rest_framework.test import APIClient

from web.chat_runtime import iter_chat_events
from web.models.character import Character
from web.models.friend import Friend, FriendMessage
from web.models.knowledge import ChatTraceLog
from web.models.user import UserProfile
from web.views.friend.message.chat.chat import MessageChatView


def _dummy_img(name: str) -> SimpleUploadedFile:
    return SimpleUploadedFile(name, b'\x89PNG\r\n\x1a\n', content_type='image/png')


class DemoAndTraceTests(TestCase):
    def setUp(self):
        self._media_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._media_dir.cleanup)
        self._media_override = override_settings(MEDIA_ROOT=self._media_dir.name)
        self._media_override.enable()
        self.addCleanup(self._media_override.disable)
        self.owner_user = User.objects.create_user(username='owner1', password='Password123!')
        self.owner_profile = UserProfile.objects.create(user=self.owner_user)
        self.normal_char = Character.objects.create(
            author=self.owner_profile,
            name='普通角色',
            profile='普通角色简介',
            photo=_dummy_img('n_a.png'),
            background_image=_dummy_img('n_b.png'),
            is_demo=False,
        )
        call_command('seed_demo_data', skip_index=True)
        self.demo_char = Character.objects.filter(is_demo=True).order_by('id').first()
        self.client = APIClient()

    def test_seed_demo_data_idempotent_and_homepage_order(self):
        before = Character.objects.filter(is_demo=True).count()
        self.assertEqual(before, 2)
        retired_char = Character.objects.create(
            author=self.demo_char.author,
            name='Agent 面试陪练官',
            profile='旧版退役演示角色',
            photo=_dummy_img('old_a.png'),
            background_image=_dummy_img('old_b.png'),
            is_demo=True,
        )
        call_command('seed_demo_data', skip_index=True)
        self.assertFalse(Character.objects.filter(pk=retired_char.pk).exists())
        self.assertEqual(Character.objects.filter(is_demo=True).count(), 2)

        res = self.client.get('/api/homepage/index/')
        self.assertEqual(res.status_code, 200)
        chars = res.data['characters']
        self.assertTrue(all(c['is_demo'] for c in chars[:2]))
        self.assertFalse(chars[-1]['is_demo'])

        arch_char = next(c for c in chars[:2] if c['name'] == 'AIFriends 架构助手')
        companion_char = next(c for c in chars[:2] if c['name'] == '星汐')
        self.assertGreaterEqual(arch_char['kb_doc_count'], 1)
        self.assertTrue(arch_char['demo_prompts'])
        self.assertEqual(companion_char['kb_doc_count'], 0)
        self.assertTrue(companion_char['demo_prompts'])

        arch_obj = Character.objects.get(pk=arch_char['id'])
        companion_obj = Character.objects.get(pk=companion_char['id'])
        self.assertEqual((arch_obj.persona_spec or {}).get('style_mode'), 'advisor')
        self.assertEqual((companion_obj.persona_spec or {}).get('style_mode'), 'companion')

    def test_demo_start_and_guest_scope_isolation(self):
        bad = self.client.post('/api/demo/start/', {'character_id': self.normal_char.id}, format='json')
        self.assertEqual(bad.status_code, 404)

        res = self.client.post('/api/demo/start/', {'character_id': self.demo_char.id}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['result'], 'success')
        token = res.data['guest_token']
        session_id = res.data['guest_session_id']
        friend_id = res.data['friend']['id']

        res_again = self.client.post('/api/demo/start/', {
            'character_id': self.demo_char.id,
            'guest_session_id': session_id,
        }, format='json')
        self.assertEqual(res_again.status_code, 200)
        self.assertEqual(res_again.data['friend']['id'], friend_id)

        guest_client = APIClient()
        guest_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

        # 游客令牌禁止访问非试玩管理接口
        for blocked_url in (
            '/api/user/account/get_user_info/',
            '/api/create/character/get_list/',
            '/api/knowledge/documents/',
        ):
            r = guest_client.get(blocked_url)
            self.assertIn(r.status_code, (401, 403), blocked_url)

        # 禁止对非演示角色建立会话
        r_non_demo = guest_client.post('/api/friend/get_or_create/', {'character_id': self.normal_char.id}, format='json')
        self.assertEqual(r_non_demo.status_code, 403)

    @override_settings(DEMO_MAX_TURNS=2)
    def test_guest_chat_turn_limit_enforced(self):
        res = self.client.post('/api/demo/start/', {'character_id': self.demo_char.id}, format='json')
        token = res.data['guest_token']
        friend = Friend.objects.get(pk=res.data['friend']['id'])
        FriendMessage.objects.create(friend=friend, user_message='q1', input='q1', output='a1')
        FriendMessage.objects.create(friend=friend, user_message='q2', input='q2', output='a2')

        guest_client = APIClient()
        guest_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        r = guest_client.post('/api/friend/message/chat/', {
            'friend_id': friend.id,
            'message': 'q3',
            'request_id': str(uuid.uuid4()),
        }, format='json')
        self.assertEqual(r.status_code, 429)

    def test_iter_chat_events_forwards_status_and_content(self):
        class FakeApp:
            def stream(self, inputs, stream_mode=None, config=None):
                yield ('custom', {'status': 'searching_kb', 'label': '正在检索知识库：RRF'})
                yield ('custom', {'content': '你好'})
                yield ('updates', {'answer': {'messages': [AIMessage(content='你好')]}})

        events = list(iter_chat_events(FakeApp(), {}, {}))
        self.assertEqual(events[0], {'status': 'searching_kb', 'label': '正在检索知识库：RRF'})
        self.assertIn({'content': '你好'}, events)

    def test_event_stream_emits_trace_and_history_returns_trace(self):
        res = self.client.post('/api/demo/start/', {'character_id': self.demo_char.id}, format='json')
        token = res.data['guest_token']
        friend = Friend.objects.get(pk=res.data['friend']['id'])
        turn_id = uuid.uuid4()

        class FakeApp:
            def stream(self, inputs, stream_mode=None, config=None):
                yield ('custom', {'status': 'searching_kb', 'label': '正在检索知识库：RRF'})
                yield ('custom', {'content': '这是基于手册的回答。'})

            def get_state(self, config):
                return SimpleNamespace(
                    tasks=(),
                    values={
                        'last_turn_trace': {
                            'tool_calls': ['search_knowledge_base'],
                            'kb_status': 'hit',
                            'kb_scope': 'exclusive',
                            'kb_sources': ['aifriends_guide.md·第 1 节'],
                            'kb_results': [{'query': 'RRF', 'status': 'hit', 'latency_ms': 18}],
                            'kb_references': [{'source': 'aifriends_guide.md', 'section': '第 1 节', 'version': 1, 'doc_id': '1'}],
                            'kb_snippets': [{'source': 'aifriends_guide.md', 'section': '第 1 节', 'version': 1, 'doc_id': '1', 'excerpt': 'RRF 融合向量和 BM25 结果'}],
                        }
                    },
                )

        view = MessageChatView()
        config = {'configurable': {'thread_id': f'friend-{friend.id}'}, 'callbacks': []}
        inputs = {
            'turn_id': str(turn_id),
            'friend_id': friend.id,
            'messages': [HumanMessage('RRF 怎么实现')],
        }

        with patch.object(MessageChatView, 'tts_loop', return_value=None):
            chunks = list(view.event_stream(FakeApp(), inputs, config, friend, 'RRF 怎么实现'))

        data_frames = [
            json.loads(c[6:].strip())
            for c in chunks
            if c.startswith('data: ') and not c.strip().endswith('[DONE]')
        ]
        self.assertTrue(any(f.get('status') == 'searching_kb' for f in data_frames))
        trace_frames = [f for f in data_frames if f.get('event') == 'trace']
        self.assertEqual(len(trace_frames), 1)
        trace = trace_frames[0]['trace']
        self.assertEqual(trace['kb_status'], 'hit')
        self.assertEqual(trace['kb_snippets'][0]['excerpt'], 'RRF 融合向量和 BM25 结果')
        self.assertEqual(trace['remaining_turns'], 4)

        # 历史接口应携带 ChatTraceLog 中的 trace
        self.assertTrue(ChatTraceLog.objects.filter(turn_id=turn_id, stage='chat').exists())
        guest_client = APIClient()
        guest_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        hist = guest_client.get('/api/friend/message/get_history/', {'friend_id': friend.id, 'last_message_id': 0})
        self.assertEqual(hist.status_code, 200)
        msgs = hist.data['messages']
        self.assertEqual(len(msgs), 1)
        self.assertEqual(msgs[0]['trace']['kb_sources'], ['aifriends_guide.md·第 1 节'])
        self.assertEqual(msgs[0]['trace']['tool_calls'], ['search_knowledge_base'])
