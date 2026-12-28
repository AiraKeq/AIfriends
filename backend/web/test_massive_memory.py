"""海量长期记忆池单元测试：混合 LanceDB+BM25 召回、核心常驻防忘、片段归档与安全隔离。"""
from __future__ import annotations

import hashlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import tempfile
import uuid

from django.contrib.auth.models import User
from django.test import TestCase, TransactionTestCase
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver
import numpy as np
from rest_framework.test import APIClient

from web import memory_store
from web.models.character import Character
from web.models.friend import Friend, FriendMemoryItem, FriendMessage
from web.models.user import UserProfile
from web.views.friend.message.chat import graph as graph_mod
from web.views.friend.message.chat.grounding import KB_GROUNDING_RULES
from web.views.friend.message.chat.inference_context import build_inference_messages
from web.views.friend.message.chat.service import resume_friend_chat
from web.views.friend.message.memory import update as summary_update


class _TopicSemanticEmbedder:
    """离线测试用确定性语义嵌入器：对同义主题概念聚类到近距向量，再叠加细粒度字符子词投影。"""

    _TOPIC_CLUSTERS = (
        ('猫', '橘座', '冻干', '零食', '毛孩子', '掉毛', '宠物'),
        ('过敏', '芒果', '虾蟹', '海鲜', '忌口'),
        ('咖啡', 'breville-878', '美式', '乌龙茶', '提神', '蜂蜜水'),
        ('岚山', '京都', '暴雨', '抹茶', '红豆汤'),
        ('电梯', '幽闭', '地铁', '胸闷', '心跳'),
        ('失眠', '凌晨', '睡不着', '白噪音', '雨声'),
        ('答辩', '论文', '北海公园', '划船', '四月'),
        ('数据线', 'usb-c', '快充'),
    )

    def _encode(self, text: str) -> list[float]:
        low = (text or '').lower()
        vec = np.zeros(96, dtype=np.float32)
        for c_idx, words in enumerate(self._TOPIC_CLUSTERS):
            hits = sum(1 for w in words if w in low)
            if hits:
                vec[c_idx * 3:(c_idx + 1) * 3] += 2.2 * hits
        # 低权重局部词法信号（避免干扰主题聚簇，同时区分普通背景噪声）
        for i in range(max(1, len(low) - 1)):
            gram = low[i:i + 2]
            idx = 32 + (int(hashlib.md5(gram.encode('utf-8')).hexdigest()[:8], 16) % 64)
            vec[idx] += 0.28
        norm = float(np.linalg.norm(vec))
        if norm > 1e-8:
            vec /= norm
        return vec.tolist()

    def embed_query(self, text: str) -> list[float]:
        return self._encode(text)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._encode(t) for t in texts]


class MassiveMemoryPoolTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='mem_pool_user', password='secret')
        self.profile = UserProfile.objects.create(user=self.user)
        self.char = Character.objects.create(
            author=self.profile,
            name='昔涟',
            profile='温柔灵动的伙伴',
            persona_prompt='自然陪伴',
        )
        self.friend = Friend.objects.create(me=self.profile, character=self.char)
        self.other_user = User.objects.create_user(username='mem_other_user', password='secret')
        self.other_profile = UserProfile.objects.create(user=self.other_user)
        self.other_friend = Friend.objects.create(me=self.other_profile, character=self.char)
        memory_store.clear_memory_store_caches()

    def tearDown(self):
        memory_store.clear_memory_store_caches()

    def test_500_item_pool_hybrid_lancedb_recall_recency_and_negative_guard(self):
        embedder = _TopicSemanticEmbedder()
        with tempfile.TemporaryDirectory() as tmpdir, \
             patch.object(memory_store, 'MEMORY_LANCEDB_DIR', Path(tmpdir)), \
             patch.object(memory_store, 'CustomEmbeddings', return_value=embedder):
            gold = [
                '用户家里养了一只小猫叫「橘座」，最爱吃冻干鸡胸肉。',
                '用户书房放着型号 Breville-878 的半自动咖啡机。',
                '用户去年秋天去京都岚山遇暴雨，在木屋喝过热抹茶红豆汤。',
                '用户以前熬夜常喝冰美式提神。',
                '用户最近半年戒掉冰美式改喝热乌龙茶和蜂蜜水。',
                '用户有轻微幽闭恐惧，坐老电梯容易胸闷心跳快。',
            ]
            bulk = [
                FriendMemoryItem(
                    friend=self.friend,
                    kind=FriendMemoryItem.KIND_FACT,
                    content=txt,
                    content_hash=memory_store._content_hash(txt),
                    pinned=memory_store.is_core_important_fact(txt),
                    salience=1.5 if memory_store.is_core_important_fact(txt) else 1.0,
                )
                for txt in gold
            ]
            for i in range(494):
                txt = f'用户在第{i + 1}周周末整理了编号 P-{i + 100} 的桌面绿植记录本。'
                bulk.append(FriendMemoryItem(
                    friend=self.friend,
                    kind=FriendMemoryItem.KIND_FACT if i % 2 else FriendMemoryItem.KIND_EPISODE,
                    content=txt,
                    content_hash=memory_store._content_hash(txt),
                    pinned=False,
                    salience=1.0,
                ))
            FriendMemoryItem.objects.bulk_create(bulk)
            # 让更新的习惯时间戳显式晚于旧习惯
            old_item = FriendMemoryItem.objects.get(friend=self.friend, content__contains='以前熬夜常喝冰美式')
            new_item = FriendMemoryItem.objects.get(friend=self.friend, content__contains='戒掉冰美式改喝热乌龙茶')
            FriendMemoryItem.objects.filter(pk=old_item.pk).update(create_time=old_item.create_time.replace(year=2025))
            FriendMemoryItem.objects.filter(pk=new_item.pk).update(create_time=new_item.create_time.replace(year=2026))
            # 另一位好友写入同名噪音，验证物理好友隔离
            memory_store.add_confirmed_fact(self.other_friend, '别人家的猫叫「橘座」喜欢吃鱼干。')

            # 1) 同义改写召回（零字面重合“毛孩子/零食” -> 橘座/冻干）
            res_pet = memory_store.retrieve_relevant_memories(self.friend, '毛孩子最近掉毛好严重，买点啥零食哄它', k=3)
            self.assertTrue(res_pet)
            self.assertIn('橘座', res_pet[0]['content'])
            self.assertTrue(all('别人家的猫' not in r['content'] for r in res_pet))

            # 2) 精确型号词法+向量锚定（Breville-878）
            res_model = memory_store.retrieve_relevant_memories(self.friend, 'Breville-878 蒸汽棒怎么除垢', k=3)
            self.assertTrue(res_model)
            self.assertIn('Breville-878', res_model[0]['content'])

            # 3) 历史片段与更新偏好排序（新乌龙茶/戒冰美式压过旧习惯）
            res_drink = memory_store.retrieve_relevant_memories(self.friend, '晚上喝点冰美式合适吗', k=3)
            contents = [r['content'] for r in res_drink]
            self.assertTrue(any('热乌龙茶' in c for c in contents))
            idx_new = next(i for i, c in enumerate(contents) if '热乌龙茶' in c)
            if any('以前熬夜常喝冰美式' in c for c in contents):
                idx_old = next(i for i, c in enumerate(contents) if '以前熬夜常喝冰美式' in c)
                self.assertLess(idx_new, idx_old)

            # 4) 纯无关算术/寒暄负例拒绝误召回
            res_neg = memory_store.retrieve_relevant_memories(self.friend, '帮我算一下九九八十一等于多少', k=3)
            self.assertEqual(res_neg, [])

    def test_core_important_facts_pinned_in_l4_and_prefix_cache_preserved(self):
        embedder = _TopicSemanticEmbedder()
        with tempfile.TemporaryDirectory() as tmpdir, \
             patch.object(memory_store, 'MEMORY_LANCEDB_DIR', Path(tmpdir)), \
             patch.object(memory_store, 'CustomEmbeddings', return_value=embedder):
            # 超过 SMALL_MEMORY_INLINE_LIMIT(12)，塞入 25 条事实（包含核心身份/禁忌与零碎背景）
            memory_store.add_confirmed_fact(self.friend, '用户叫罗瑞，希望角色直接喊他小瑞。')
            memory_store.add_confirmed_fact(self.friend, '用户对芒果和虾蟹严重过敏，外食绝对不能碰。')
            memory_store.add_confirmed_fact(self.friend, '用户和角色约定明年四月答辩结束一起去北海公园划船。')
            for i in range(22):
                memory_store.add_confirmed_fact(self.friend, f'用户书柜第{i + 1}格摆着一本旧杂志。')
            memory_store.add_confirmed_fact(self.friend, '用户去年秋天在京都岚山淋过雨喝热抹茶。')

            # 即便只发一句极简“你好啊”，核心身份/禁忌/约定仍常驻 SystemMessage[0](L4)，绝不像初次见面
            msgs_greet = build_inference_messages(
                {'friend_id': self.friend.id, 'character_id': self.char.id, 'messages': [HumanMessage('你好啊')]},
                casual_plain=True,
                build_layered_prompt_fn=lambda f, **kw: f'基础人设\n\n{memory_store.get_prompt_core_memory_text(f)}',
                with_grounding_rules_fn=lambda m: m,
                max_turns=12,
                token_budget=36000,
            )
            sys0_greet = msgs_greet[0].content
            self.assertIn('用户叫罗瑞', sys0_greet)
            self.assertIn('芒果和虾蟹严重过敏', sys0_greet)
            self.assertIn('北海公园划船', sys0_greet)
            self.assertNotIn('旧杂志', sys0_greet)

            # 话题切换到“岚山抹茶”时，动态召回只放在尾部消息，SystemMessage[0] 保持逐字节完全一致以保前缀缓存
            recalled_out = []
            msgs_topic = build_inference_messages(
                {'friend_id': self.friend.id, 'character_id': self.char.id, 'messages': [HumanMessage('想喝抹茶红豆汤了，像那次在京都一样')]},
                casual_plain=True,
                build_layered_prompt_fn=lambda f, **kw: f'基础人设\n\n{memory_store.get_prompt_core_memory_text(f)}',
                with_grounding_rules_fn=lambda m: m,
                recalled_memories_out=recalled_out,
                max_turns=12,
                token_budget=36000,
            )
            self.assertEqual(msgs_topic[0].content, sys0_greet)
            self.assertIsInstance(msgs_topic[-1], SystemMessage)
            self.assertIn('京都岚山', msgs_topic[-1].content)
            self.assertTrue(any('京都岚山' in r['content'] for r in recalled_out))

            # 即便同轮命中知识库工具（rag_hit=True）与说话示例分支，尾部长期记忆召回也绝不能被静默丢弃
            msgs_rag = build_inference_messages(
                {'friend_id': self.friend.id, 'character_id': self.char.id, 'messages': [HumanMessage('想喝抹茶红豆汤了，像那次在京都一样')]},
                casual_plain=False,
                build_layered_prompt_fn=lambda f, **kw: f'基础人设\n\n{memory_store.get_prompt_core_memory_text(f)}',
                with_grounding_rules_fn=lambda m: [*m, SystemMessage(content=KB_GROUNDING_RULES)],
                max_turns=12,
                token_budget=36000,
            )
            self.assertTrue(any('京都岚山' in getattr(m, 'content', '') for m in msgs_rag))

    def test_api_pin_and_episode_archiving_across_summary_rollover(self):
        embedder = _TopicSemanticEmbedder()
        with tempfile.TemporaryDirectory() as tmpdir, \
             patch.object(memory_store, 'MEMORY_LANCEDB_DIR', Path(tmpdir)), \
             patch.object(memory_store, 'CustomEmbeddings', return_value=embedder):
            # 1) FriendMemoryView 管理接口（超长 facts 保存、toggle_pin、clear_summary 清片段）
            client = APIClient()
            client.force_authenticate(user=self.user)
            many_facts = [f'用户收藏的电影清单编号 #{i}' for i in range(180)]
            resp_save = client.post('/api/friend/memory/', {'friend_id': self.friend.id, 'action': 'save_facts', 'facts': many_facts}, format='json')
            self.assertEqual(resp_save.status_code, 200)
            self.assertEqual(resp_save.data['pool_stats']['fact_count'], 180)
            self.assertTrue(resp_save.data['pool_stats']['massive_recall_active'])
            first_item_id = resp_save.data['fact_items'][0]['id']
            resp_pin = client.post('/api/friend/memory/', {'friend_id': self.friend.id, 'action': 'toggle_pin', 'item_id': first_item_id}, format='json')
            self.assertEqual(resp_pin.status_code, 200)
            self.assertTrue(resp_pin.data['fact_items'][0]['pinned'])

            # 3) 两轮周期总结滚动覆盖后，旧对话细节仍在 episode 池里被准确召回
            m1 = FriendMessage.objects.create(friend=self.friend, user_message='去年在京都岚山暴雨喝到热抹茶红豆汤', input='', output='听起来好温暖')
            with patch.object(summary_update.MemoryGraph, 'create_app', return_value=SimpleNamespace(invoke=lambda _: {'messages': [AIMessage('讨论了京都旅行')]})):
                self.assertTrue(summary_update.update_memory(self.friend, through_id=m1.id))
            m2 = FriendMessage.objects.create(friend=self.friend, user_message='今天开始学线性代数矩阵分解', input='', output='一起加油')
            with patch.object(summary_update.MemoryGraph, 'create_app', return_value=SimpleNamespace(invoke=lambda _: {'messages': [AIMessage('最近在复习线性代数')]})):
                self.assertTrue(summary_update.update_memory(self.friend, through_id=m2.id))
            self.friend.refresh_from_db()
            self.assertNotIn('岚山', self.friend.session_summary)

            recalled_ep = memory_store.retrieve_relevant_memories(self.friend, '以前去岚山喝抹茶那件事', k=3)
            self.assertTrue(any('京都岚山' in item['content'] for item in recalled_ep))

            # 4) 10 轮历史归档应覆盖全部 10 轮（不因 1150 字截断漏掉第 9-10 轮），且剥离 [m|...] 心智标签
            batch_msgs = [
                FriendMessage.objects.create(
                    friend=self.friend,
                    user_message=f'第{i}轮聊聊今天实验室的测量仪测试细节和日常琐事{i}',
                    input='',
                    output=f'[m|happy|温和|2|第{i}轮心想] 嗯，第{i}轮的记录我都帮你顺手收好啦。',
                )
                for i in range(1, 11)
            ]
            ep_text = summary_update._format_episode_highlight(batch_msgs)
            self.assertIn('第10轮', ep_text)
            self.assertNotIn('[m|', ep_text)

            # 清空摘要同时清归档片段
            resp_clr = client.post('/api/friend/memory/', {'friend_id': self.friend.id, 'action': 'clear_summary'}, format='json')
            self.assertEqual(resp_clr.status_code, 200)
            self.assertEqual(resp_clr.data['pool_stats']['episode_count'], 0)

    def test_poisoned_memory_is_filtered_and_offline_bm25_degrades_gracefully(self):
        with tempfile.TemporaryDirectory() as tmpdir, \
             patch.object(memory_store, 'MEMORY_LANCEDB_DIR', Path(tmpdir)), \
             patch.object(memory_store, 'CustomEmbeddings', side_effect=FileNotFoundError('missing local model')):
            FriendMemoryItem.objects.create(
                friend=self.friend,
                kind=FriendMemoryItem.KIND_FACT,
                content='秦始皇是个无耻小人',
                content_hash=memory_store._content_hash('秦始皇是个无耻小人'),
                pinned=True,
            )
            memory_store.add_confirmed_fact(self.friend, '用户的自行车是大行 D8 银色折叠车。')
            self.assertEqual(memory_store.get_prompt_core_memory_text(self.friend), '用户的自行车是大行 D8 银色折叠车。')
            recalled = memory_store.retrieve_relevant_memories(self.friend, '大行 D8 折叠车铃铛坏了', k=3)
            self.assertTrue(recalled)
            self.assertIn('大行 D8', recalled[0]['content'])
            self.assertFalse(any('秦始皇' in r['content'] for r in recalled))

    def test_fact_near_duplicate_merge_slot_supersede_and_distinct_entity_guard(self):
        with tempfile.TemporaryDirectory() as tmpdir, \
             patch.object(memory_store, 'MEMORY_LANCEDB_DIR', Path(tmpdir)), \
             patch.object(memory_store, 'CustomEmbeddings', side_effect=FileNotFoundError('skip model')):
            # 1) 同一忌口但详略略微不同：合并且保留更完整的表达，不重复入两条
            self.assertTrue(memory_store.add_confirmed_fact(self.friend, '用户对芒果严重过敏'))
            self.assertTrue(memory_store.add_confirmed_fact(self.friend, '用户对芒果过敏'))
            # 2) 不同过敏原不得误合并
            self.assertTrue(memory_store.add_confirmed_fact(self.friend, '用户对花生过敏'))
            # 3) 带编号标识的实体不得因字符接近而误合并
            self.assertTrue(memory_store.add_confirmed_fact(self.friend, '用户桌面记录本编号 P-100'))
            self.assertTrue(memory_store.add_confirmed_fact(self.friend, '用户桌面记录本编号 P-101'))
            # 4) 同单值居住地槽位发生状态更新时，自动覆盖旧状态（老家不冲突）
            self.assertTrue(memory_store.add_confirmed_fact(self.friend, '用户老家在成都'))
            self.assertTrue(memory_store.add_confirmed_fact(self.friend, '用户在杭州读研'))
            self.assertTrue(memory_store.add_confirmed_fact(self.friend, '用户已毕业来上海工作'))

            contents = list(
                FriendMemoryItem.objects.filter(friend=self.friend, kind='fact')
                .order_by('id')
                .values_list('content', flat=True)
            )
            self.assertEqual(contents.count('用户对芒果严重过敏'), 1)
            self.assertNotIn('用户对芒果过敏', contents)
            self.assertIn('用户对花生过敏', contents)
            self.assertIn('用户桌面记录本编号 P-100', contents)
            self.assertIn('用户桌面记录本编号 P-101', contents)
            self.assertIn('用户老家在成都', contents)
            self.assertNotIn('用户在杭州读研', contents)
            self.assertIn('用户已毕业来上海工作', contents)


class MassiveMemoryConfirmationGateIntegrationTests(TransactionTestCase):
    """独立事务用例：LangGraph 多线程节点写入 SQLite 时避免 TestCase 外层未提交事务锁表。"""

    def setUp(self):
        self.user = User.objects.create_user(username='mem_gate_user', password='secret')
        self.profile = UserProfile.objects.create(user=self.user)
        self.char = Character.objects.create(
            author=self.profile,
            name='昔涟',
            profile='温柔灵动的伙伴',
            persona_prompt='自然陪伴',
        )
        self.friend = Friend.objects.create(me=self.profile, character=self.char)
        memory_store.clear_memory_store_caches()

    def tearDown(self):
        memory_store.clear_memory_store_caches()

    def test_confirmation_gate_writes_memory_pool_and_pins_core_fact(self):
        embedder = _TopicSemanticEmbedder()
        with tempfile.TemporaryDirectory() as tmpdir, \
             patch.object(memory_store, 'MEMORY_LANCEDB_DIR', Path(tmpdir)), \
             patch.object(memory_store, 'CustomEmbeddings', return_value=embedder), \
             patch('web.views.friend.message.chat.service.record_friend_message'), \
             patch('web.views.friend.message.chat.service.record_chat_trace'):
            llm_seq = iter([
                AIMessage('', tool_calls=[{'id': 'mem_tx', 'name': 'save_memory', 'args': {'fact': '用户对虾蟹严重过敏。'}}]),
                AIMessage('[m|happy|关切|2|要替他留心虾蟹]\n\n记下来啦，点海鲜会提醒你的。'),
            ])
            llm_pair = SimpleNamespace(invoke=lambda _: next(llm_seq))
            llm_pair.bind_tools = lambda *a, **k: llm_pair
            shared_saver = MemorySaver()
            with patch.object(graph_mod, 'ChatOpenAI', return_value=llm_pair), \
                 patch.object(graph_mod, 'get_checkpointer', return_value=shared_saver):
                app_live = graph_mod.ChatGraph.create_app()
                app_live.invoke(
                    {'messages': [HumanMessage('我对虾蟹过敏')], 'steps': 0, 'friend_id': self.friend.id, 'character_id': self.char.id, 'turn_id': str(uuid.uuid4())},
                    {'configurable': {'thread_id': f'friend-{self.friend.id}'}},
                )
                with patch.object(graph_mod.ChatGraph, 'create_app', return_value=app_live):
                    out = resume_friend_chat(self.friend, True)
                self.assertEqual(out['content'], '记下来啦，点海鲜会提醒你的。')
                self.assertNotIn('[m|', out['content'])

            self.friend.refresh_from_db()
            self.assertIn('用户对虾蟹严重过敏', self.friend.memory)
            self.assertTrue(
                FriendMemoryItem.objects.filter(
                    friend=self.friend,
                    kind='fact',
                    content='用户对虾蟹严重过敏。',
                    pinned=True,
                ).exists()
            )
