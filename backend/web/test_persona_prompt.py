"""五层系统提示词的单元测试。"""
import os
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase

from web import persona
from web.models.character import Character
from web.models.friend import Friend
from web.models.user import UserProfile
from web.views.friend.message.chat.graph import refresh_system_memory_sections
from web.views.friend.message.chat.service import build_system_prompt


class LayeredPromptTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='persona_user', password='pw')
        self.profile = UserProfile.objects.create(user=self.user)
        self.character = Character.objects.create(
            author=self.profile,
            name='小满',
            profile='嘴硬心软的旧书店老板，说话慢，偶尔吐槽。',
            photo='character/photos/default.png',
            background_image='character/background_image/default.png',
            persona_spec={
                'address': '老板',
                'relationship': '常来店里蹭书的老朋友',
                'tone': ['慢条斯理', '偶尔毒舌'],
                'catchphrases': ['行吧', '你又说这个'],
                'emotion_style': '用抱怨表达关心，不直接说想',
                'forbidden': ['不要叫他小朋友'],
                'examples': [
                    {'user': '今天不想上班', 'assistant': '行吧，那来店里坐会儿，书管够，班不管。'},
                ],
            },
        )
        self.friend = Friend.objects.create(
            me=self.profile,
            character=self.character,
            memory='用户叫罗瑞，在准备实习',
            session_summary='昨天聊过面试紧张的事',
        )

    def test_layers_are_ordered(self):
        prompt = build_system_prompt(self.friend)
        headings = ['【核心契约】', '【说话风格】', '【角色人格】', '【场景规则】',
                    '【用户授权记忆（已确认事实）】', '【近期对话摘要】']
        positions = [prompt.find(heading) for heading in headings]
        self.assertTrue(all(position >= 0 for position in positions), prompt[:300])
        self.assertEqual(positions, sorted(positions), '五层顺序不能乱')

    def test_contract_and_style_have_no_probability_rules(self):
        prompt = build_system_prompt(self.friend)
        self.assertIn('不是助手', prompt)
        self.assertIn('不要列点', prompt)
        self.assertIn('作为一个AI', prompt)  # 禁用词表里出现
        self.assertIn('可以只回一两个字', prompt)
        self.assertIn('那早点睡', prompt)
        self.assertNotIn('30%概率', prompt)
        self.assertNotIn('60%概率', prompt)
        self.assertNotIn('平均两三句', prompt)

    def test_persona_spec_is_rendered(self):
        prompt = build_system_prompt(self.friend)
        self.assertIn('称呼：你平时称呼对方为「老板」', prompt)
        self.assertIn('口头禅：行吧、你又说这个', prompt)
        self.assertIn('禁区：不要叫他小朋友', prompt)
        self.assertIn('今天不想上班', prompt)
        self.assertIn('嘴硬心软的旧书店老板', prompt)

    def test_memory_sections_can_be_refreshed_in_place(self):
        prompt = build_system_prompt(self.friend)
        refreshed = refresh_system_memory_sections(prompt, '用户喜欢雨天', '刚聊完实习面试')
        self.assertIn('用户喜欢雨天', refreshed)
        self.assertIn('刚聊完实习面试', refreshed)
        self.assertNotIn('用户叫罗瑞，在准备实习', refreshed)
        self.assertEqual(refreshed.count('【用户授权记忆（已确认事实）】'), 1)
        self.assertEqual(refreshed.count('【近期对话摘要】'), 1)

    def test_legacy_style_is_opt_in(self):
        prompt = build_system_prompt(self.friend)
        self.assertNotIn('【补充风格', prompt)

    def test_legacy_prompt_can_be_restored_by_env(self):
        with patch.dict(os.environ, {'CHAT_PROMPT_LAYERS': 'v1'}, clear=False):
            prompt = build_system_prompt(self.friend)
        self.assertIn('【角色性格】', prompt)
        self.assertNotIn('【核心契约】', prompt)

    def test_persona_spec_persists_as_json(self):
        self.character.refresh_from_db()
        self.assertEqual(self.character.persona_spec['address'], '老板')

    def test_empty_persona_spec_falls_back_to_profile(self):
        self.character.persona_spec = {}
        block = persona.persona_block(self.character)
        self.assertIn('【角色人格】', block)
        self.assertIn('嘴硬心软的旧书店老板', block)
        self.assertNotIn('称呼：', block)

    def test_examples_are_limited_to_three(self):
        self.character.persona_spec = {
            'examples': [
                {'user': f'问题{i}', 'assistant': f'回答{i}'} for i in range(5)
            ],
        }
        block = persona.persona_block(self.character)
        self.assertIn('问题0', block)
        self.assertIn('问题2', block)
        self.assertNotIn('问题3', block)

    def test_advisor_and_companion_styles_are_separated(self):
        advisor = Character.objects.create(
            author=self.profile,
            name='百炼语音技术顾问',
            profile='熟悉阿里云百炼语音合成与声音复刻的技术顾问。',
            photo='character/photos/default.png',
            background_image='character/background_image/default.png',
        )
        advisor_friend = Friend.objects.create(me=self.profile, character=advisor)
        advisor_prompt = build_system_prompt(advisor_friend)
        companion_prompt = build_system_prompt(self.friend)

        self.assertEqual(persona.resolve_style_mode(advisor), 'advisor')
        self.assertEqual(persona.resolve_style_mode(self.character), 'companion')
        self.assertIn('把结论、条件、原因和边界说透', advisor_prompt)
        self.assertNotIn('实在无需展开时，才可以只回一两个字', advisor_prompt)
        self.assertIn('人之间的交流是带有情感的', companion_prompt)

        # 显式 style_mode 覆盖自动推断
        advisor.persona_spec = {'style_mode': 'companion'}
        self.assertEqual(persona.resolve_style_mode(advisor), 'companion')

    def test_profanity_is_sanitized_without_breaking_normal_words(self):
        spec = persona.normalize_persona_spec({
            'tone': ['靠，真离谱', '直白'],
            'examples': [
                {'user': '外卖撒了', 'assistant': '草，退了吗'},
                {'user': '服务器挂了', 'assistant': '卧槽，看日志'},
                {'user': '稿子呢', 'assistant': '草稿还在改，草莓味奶茶先放着'},
            ],
        })
        self.assertEqual(spec['tone'], ['靠，真离谱', '直白'])
        self.assertEqual(spec['examples'][0]['assistant'], '服了，退了吗')
        self.assertEqual(spec['examples'][1]['assistant'], '离谱，看日志')
        self.assertEqual(spec['examples'][2]['assistant'], '草稿还在改，草莓味奶茶先放着')

    def test_persona_generator_parses_cleans_and_falls_back(self):
        from types import SimpleNamespace
        from web.persona_generator import generate_persona_spec

        fake_llm = SimpleNamespace(
            invoke=lambda _msgs: SimpleNamespace(
                content=(
                    '```json\n'
                    '{"address": "", "relationship": "熟人", "tone": ["直接", "松弛", "短碎", "多余"], '
                    '"catchphrases": ["行吧", "少来", "多余"], "emotion_style": "直接反应", '
                    '"forbidden": ["别用客服腔"], '
                    '"examples": ['
                    '{"user": "外卖难吃", "assistant": "草，哪家的"}, '
                    '{"user": "睡了", "assistant": "睡吧"}, '
                    '{"user": "累了", "assistant": "歇会儿"}, '
                    '{"user": "第四条", "assistant": "应被截断"}'
                    ']}\n```'
                )
            )
        )
        spec = generate_persona_spec('林夏', '说话随便松弛的老同学', llm_client=fake_llm)
        self.assertEqual(spec['style_mode'], 'companion')
        self.assertEqual(len(spec['tone']), 3)
        self.assertEqual(len(spec['catchphrases']), 2)
        self.assertEqual(len(spec['examples']), 3)
        self.assertEqual(spec['examples'][0]['assistant'], '服了，哪家的')

        broken_llm = SimpleNamespace(invoke=lambda _msgs: SimpleNamespace(content='not-json'))
        fallback_spec = generate_persona_spec('AIFriends 架构助手', '讲解系统架构', llm_client=broken_llm)
        self.assertEqual(fallback_spec, {'style_mode': 'advisor'})

    def test_graph_sampling_decouples_companion_from_advisor_and_rag(self):
        from types import SimpleNamespace
        from langgraph.checkpoint.memory import MemorySaver
        from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
        from web.views.friend.message.chat import graph as graph_mod

        created_configs = []
        called_clients = []

        class FakeBound:
            def __init__(self, tag):
                self.tag = tag

            def stream(self, _msgs, **_kw):
                return iter([])

        class FakeLLM:
            def __init__(self, **kwargs):
                created_configs.append(kwargs)
                self.tag = f"temp={kwargs.get('temperature')}"

            def bind_tools(self, _tools, **_kw):
                return FakeBound(self.tag)

        advisor_char = Character.objects.create(
            author=self.profile,
            name='架构技术顾问',
            profile='技术顾问',
            photo='character/photos/default.png',
            background_image='character/background_image/default.png',
        )
        advisor_friend = Friend.objects.create(me=self.profile, character=advisor_char)

        def fake_invoke(llm_obj, _msgs, writer=None):
            called_clients.append(getattr(llm_obj, 'tag', 'unknown'))
            return AIMessage(content='在')

        with patch.object(graph_mod, 'get_checkpointer', return_value=MemorySaver()), \
             patch.object(graph_mod, 'ChatOpenAI', side_effect=lambda **kw: FakeLLM(**kw)), \
             patch.object(graph_mod, 'invoke_chat_model', side_effect=fake_invoke):
            app = graph_mod.ChatGraph.create_app()
            app.invoke(
                {
                    'messages': [SystemMessage(content='sys'), HumanMessage(content='在吗')],
                    'steps': 0, 'friend_id': self.friend.id, 'character_id': self.character.id,
                    'kb_scope': 'global_only', 'kb_references': [], 'kb_snippets': [],
                    'kb_sources': [], 'kb_status': None, 'kb_searched_this_turn': False,
                    'kb_results': [], 'kb_retry_turn': False, 'tool_history': [],
                    'last_turn_trace': None, 'answer_ready': False, 'turn_id': 't1',
                },
                {'configurable': {'thread_id': 'test-comp'}},
            )
            app.invoke(
                {
                    'messages': [SystemMessage(content='sys'), HumanMessage(content='架构啥样')],
                    'steps': 0, 'friend_id': advisor_friend.id, 'character_id': advisor_char.id,
                    'kb_scope': 'global_only', 'kb_references': [], 'kb_snippets': [],
                    'kb_sources': [], 'kb_status': None, 'kb_searched_this_turn': False,
                    'kb_results': [], 'kb_retry_turn': False, 'tool_history': [],
                    'last_turn_trace': None, 'answer_ready': False, 'turn_id': 't2',
                },
                {'configurable': {'thread_id': 'test-adv'}},
            )

        self.assertTrue(any(cfg.get('temperature') == 0.75 and cfg.get('frequency_penalty') == 0.35 for cfg in created_configs))
        self.assertEqual(called_clients, ['temp=0.75', 'temp=None'])

    def test_character_api_persists_and_previews_persona_spec(self):
        import json
        from types import SimpleNamespace
        from django.core.files.uploadedfile import SimpleUploadedFile
        from rest_framework.test import APIClient

        client = APIClient()
        client.force_authenticate(user=self.user)

        fake_llm = SimpleNamespace(
            invoke=lambda _msgs: SimpleNamespace(
                content='{"address":"老周","relationship":"球友","tone":["直白"],"catchphrases":[],"emotion_style":"短句接话","forbidden":[],"examples":[{"user":"走吗","assistant":"走"}]}'
            )
        )
        with patch('web.persona_generator._build_generator_llm', return_value=fake_llm):
            prev_res = client.post(
                '/api/create/character/persona_preview/',
                {'name': '大川', 'profile': '爱打篮球的同事'},
                format='json',
            )
        self.assertEqual(prev_res.status_code, 200)
        self.assertTrue(prev_res.data['generated'])
        self.assertEqual(prev_res.data['persona_spec']['address'], '老周')

        tiny_png = (
            b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
            b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc```\x00\x00\x00\x04\x00\x01'
            b'\x27\x34\x27\x0a\x00\x00\x00\x00IEND\xaeB`\x82'
        )
        custom_spec = {
            'style_mode': 'companion',
            'address': '老张',
            'relationship': '合租室友',
            'tone': ['干脆'],
            'catchphrases': [],
            'emotion_style': '说完就停',
            'forbidden': ['别用客服腔'],
            'examples': [{'user': '外卖撒了', 'assistant': '草，拍个照退了'}],
        }
        create_res = client.post(
            '/api/create/character/create/',
            {
                'name': '大川',
                'profile': '爱打篮球的室友',
                'photo': SimpleUploadedFile('p.png', tiny_png, content_type='image/png'),
                'background_image': SimpleUploadedFile('b.png', tiny_png, content_type='image/png'),
                'persona_spec': json.dumps(custom_spec, ensure_ascii=False),
            },
            format='multipart',
        )
        self.assertEqual(create_res.status_code, 201)
        char_id = create_res.data['character_id']
        created = Character.objects.get(id=char_id)
        try:
            self.assertEqual(created.persona_spec['address'], '老张')
            self.assertEqual(created.persona_spec['examples'][0]['assistant'], '服了，拍个照退了')

            get_res = client.get(f'/api/create/character/get_single/?character_id={char_id}')
            self.assertEqual(get_res.status_code, 200)
            self.assertEqual(get_res.data['character']['persona_spec']['address'], '老张')

            updated_spec = {**custom_spec, 'address': '川哥'}
            upd_res = client.post(
                '/api/create/character/update/',
                {
                    'character_id': char_id,
                    'name': '大川',
                    'profile': '爱打篮球的室友',
                    'persona_spec': json.dumps(updated_spec, ensure_ascii=False),
                },
                format='multipart',
            )
            self.assertEqual(upd_res.status_code, 200)
            created.refresh_from_db()
            self.assertEqual(created.persona_spec['address'], '川哥')
        finally:
            if created.photo:
                created.photo.delete(save=False)
            if created.background_image:
                created.background_image.delete(save=False)

    def test_existing_checkpoint_hot_reloads_updated_persona_and_style(self):
        from types import SimpleNamespace
        from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
        from langgraph.checkpoint.memory import MemorySaver
        from web.views.friend.message.chat import graph as graph_mod

        captured_system = []

        def fake_invoke(llm_obj, messages, writer=None):
            captured_system.append(messages[0].content)
            return AIMessage(content='我在呢')

        llm = SimpleNamespace(bind_tools=lambda _tools, **_kw: SimpleNamespace())
        cfg = {'configurable': {'thread_id': f'hot-reload-{self.friend.id}'}}

        with patch.object(graph_mod, 'get_checkpointer', return_value=MemorySaver()), \
             patch.object(graph_mod, 'ChatOpenAI', return_value=llm), \
             patch.object(graph_mod, 'invoke_chat_model', side_effect=fake_invoke):
            app = graph_mod.ChatGraph.create_app()
            # 模拟历史老会话存档中还存着旧版概率规则提示词
            app.invoke(
                {
                    'messages': [SystemMessage(content='旧版提示：30%概率只说一句话\n【角色性格】\n你好'), HumanMessage('你好')],
                    'steps': 0, 'friend_id': self.friend.id, 'character_id': self.character.id,
                },
                cfg,
            )
            # 更新角色人设与示范对话后，老会话下一轮应直接热同步最新规则与 persona_spec
            self.character.persona_spec = {
                'style_mode': 'companion',
                'address': '阿瑞',
                'examples': [{'user': '累了', 'assistant': '都忙到这会儿，先休息一下吧'}],
            }
            self.character.save(update_fields=['persona_spec'])
            app.invoke(
                {
                    'messages': [HumanMessage('在干嘛')],
                    'steps': 0, 'friend_id': self.friend.id, 'character_id': self.character.id,
                },
                cfg,
            )

        self.assertEqual(len(captured_system), 2)
        self.assertNotIn('30%概率只说一句话', captured_system[1])
        self.assertIn('人之间的交流是带有情感的', captured_system[1])
        self.assertIn('称呼：你平时称呼对方为「阿瑞」', captured_system[1])
        self.assertIn('都忙到这会儿，先休息一下吧', captured_system[1])
