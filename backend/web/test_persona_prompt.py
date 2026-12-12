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
