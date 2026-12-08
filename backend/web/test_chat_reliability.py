"""故障与并发边界的本地回归；模型响应均为模拟，不调用外部服务。"""
from types import SimpleNamespace
from contextlib import ExitStack
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from rest_framework.test import APIClient

from web.chat_context import ContextBudgetExceeded, message_token_upper_bound, trim_messages_for_inference
from web.models.character import Character
from web.models.friend import Friend, FriendMessage
from web.models.user import UserProfile
from web.views.friend.message.memory import update as summary_update


class ContextBudgetTests(SimpleTestCase):
    def test_budget_discards_whole_old_turn_and_keeps_tool_pairs(self):
        current = [HumanMessage('当前问题'), AIMessage('', tool_calls=[
            {'id': 'c1', 'name': 'get_time', 'args': {}},
        ]), ToolMessage('12:00', tool_call_id='c1'), SystemMessage('只回答必要事实')]
        head = SystemMessage('重要规则')
        messages = [head, HumanMessage('旧问题' * 200), AIMessage('旧回复'), *current]
        budget = message_token_upper_bound([head, *current])
        result = trim_messages_for_inference(messages, token_budget=budget)
        self.assertEqual(result, [head, *current])
        self.assertEqual(len(messages), 7)

    def test_oversized_current_turn_is_rejected_without_cutting_evidence(self):
        messages = [SystemMessage('规则'), HumanMessage('长输入' * 200)]
        with self.assertRaises(ContextBudgetExceeded):
            trim_messages_for_inference(messages, token_budget=100)
        self.assertEqual(messages[-1].content, '长输入' * 200)

    def test_tool_arguments_are_part_of_the_budget(self):
        small = AIMessage('', tool_calls=[{'id': 'c', 'name': 'search', 'args': {'q': '短'}}])
        large = small.model_copy(update={'tool_calls': [{'id': 'c', 'name': 'search', 'args': {'q': '长' * 500}}]})
        self.assertGreater(message_token_upper_bound([large]), message_token_upper_bound([small]) + 1000)


class MemorySummaryConsistencyTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='summary_owner')
        profile = UserProfile.objects.create(user=self.user)
        character = Character.objects.create(author=profile, name='测试角色', profile='温柔',
                                             photo='test.png', background_image='test.png')
        self.friend = Friend.objects.create(me=profile, character=character, memory='已授权事实', session_summary='旧摘要')
        self.message = FriendMessage.objects.create(friend=self.friend, user_message='新问题', input='', output='新回答')
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def clear_summary(self):
        response = self.client.post('/api/friend/memory/', {'friend_id': self.friend.id, 'action': 'clear_summary'}, format='json')
        self.assertEqual(response.status_code, 200)

    def test_clear_during_generation_rejects_stale_result(self):
        def invoke(_):
            self.clear_summary()
            return {'messages': [AIMessage('过期摘要')]}
        with patch.object(summary_update.MemoryGraph, 'create_app', return_value=SimpleNamespace(invoke=invoke)):
            self.assertFalse(summary_update.update_memory(self.friend))
        self.friend.refresh_from_db()
        self.assertEqual(self.friend.session_summary, '')
        self.assertEqual(self.friend.summary_message_id, self.message.id)
        self.assertEqual(self.friend.memory, '已授权事实')

    def test_queued_job_from_before_clear_does_not_call_model(self):
        revision = self.friend.summary_revision
        self.clear_summary()
        with patch.object(summary_update.MemoryGraph, 'create_app') as create:
            self.assertFalse(summary_update.update_memory(self.friend, expected_revision=revision, through_id=self.message.id))
            create.assert_not_called()

    def test_duplicate_job_is_skipped(self):
        fake = SimpleNamespace(invoke=lambda _: {'messages': [AIMessage('有效新摘要')]})
        with patch.object(summary_update.MemoryGraph, 'create_app', return_value=fake) as create:
            self.assertTrue(summary_update.update_memory(self.friend, through_id=self.message.id))
            self.assertFalse(summary_update.update_memory(self.friend, through_id=self.message.id))
            self.assertEqual(create.call_count, 1)
        self.friend.refresh_from_db()
        self.assertEqual(self.friend.summary_message_id, self.message.id)
        self.assertEqual(self.friend.memory, '已授权事实')

    def test_new_job_after_clear_excludes_cleared_messages(self):
        self.clear_summary()
        newer = FriendMessage.objects.create(friend=self.friend, user_message='清空后的问题', input='', output='新内容')
        captured = []
        def invoke(inputs):
            captured.extend(inputs['messages'])
            return {'messages': [AIMessage('清空后的摘要')]}
        with patch.object(summary_update.MemoryGraph, 'create_app', return_value=SimpleNamespace(invoke=invoke)):
            self.assertTrue(summary_update.update_memory(self.friend, through_id=newer.id))
        self.assertIn('清空后的问题', captured[-1].content)
        self.assertNotIn('user: 新问题', captured[-1].content)

    def test_newer_worker_result_cannot_be_overwritten_by_older_worker(self):
        newer = FriendMessage.objects.create(friend=self.friend, user_message='更新的问题', input='', output='更新的回答')
        def invoke_old(_):
            fake = SimpleNamespace(invoke=lambda _: {'messages': [AIMessage('更新摘要')]})
            with patch.object(summary_update.MemoryGraph, 'create_app', return_value=fake):
                self.assertTrue(summary_update.update_memory(self.friend, through_id=newer.id))
            return {'messages': [AIMessage('旧任务结果')]}
        with patch.object(summary_update.MemoryGraph, 'create_app', return_value=SimpleNamespace(invoke=invoke_old)):
            self.assertFalse(summary_update.update_memory(self.friend, through_id=self.message.id))
        self.friend.refresh_from_db()
        self.assertEqual(self.friend.session_summary, '更新摘要')
        self.assertEqual(self.friend.summary_message_id, newer.id)


class AgentFailureRecoveryTests(SimpleTestCase):
    def make_graph(self, stack, script, captured):
        from langgraph.checkpoint.memory import MemorySaver
        from web.views.friend.message.chat import graph as graph_mod
        remaining = iter(script)
        def invoke(messages):
            captured.append(list(messages))
            return next(remaining)
        llm = SimpleNamespace(invoke=invoke)
        llm.bind_tools = lambda _, **kwargs: llm
        stack.enter_context(patch.object(graph_mod, 'ChatOpenAI', return_value=llm))
        stack.enter_context(patch.object(graph_mod, 'get_checkpointer', return_value=MemorySaver()))
        return graph_mod.ChatGraph.create_app()

    @staticmethod
    def tool_call(name, args, id='t1'):
        return AIMessage('', tool_calls=[{'id': id, 'name': name, 'args': args}])

    def test_missing_memory_argument_is_a_tool_error_without_confirmation(self):
        import json
        captured = []
        with ExitStack() as stack:
            app = self.make_graph(stack, [self.tool_call('save_memory', {}), AIMessage('参数缺失，未保存')], captured)
            result = app.invoke({'messages': [HumanMessage('记一下')], 'steps': 0, 'friend_id': None},
                                {'configurable': {'thread_id': 'missing-argument'}})
        errors = [json.loads(m.content) for m in result['messages'] if isinstance(m, ToolMessage)]
        self.assertEqual(errors[0]['error'], 'invalid_arguments')
        self.assertFalse(result.get('pending_fact'))
        self.assertEqual(len(captured), 2)

    def test_tool_execution_error_does_not_expose_exception_text(self):
        import json
        from web.views.friend.message.chat import graph as graph_mod
        captured = []
        with ExitStack() as stack:
            stack.enter_context(patch.object(graph_mod, 'localtime', side_effect=RuntimeError('internal-secret')))
            app = self.make_graph(stack, [self.tool_call('get_time', {}), AIMessage('暂时查不了时间')], captured)
            result = app.invoke({'messages': [HumanMessage('几点了')], 'steps': 0, 'friend_id': None},
                                {'configurable': {'thread_id': 'execution-error'}})
        message = next(m for m in result['messages'] if isinstance(m, ToolMessage))
        self.assertEqual(json.loads(message.content)['error'], 'execution_error')
        self.assertNotIn('internal-secret', message.content)

    def test_invalid_query_uses_fault_exit_and_does_not_report_no_match(self):
        captured = []
        with ExitStack() as stack:
            app = self.make_graph(stack, [self.tool_call('search_knowledge_base', {'query': 123})], captured)
            result = app.invoke({'messages': [HumanMessage('查资料')], 'steps': 0, 'friend_id': None},
                                {'configurable': {'thread_id': 'invalid-query'}})
        self.assertEqual(len(captured), 1)
        self.assertEqual(result['last_turn_trace']['kb_status'], 'error')
        self.assertIn('暂时查不了', result['messages'][-1].content)

    def test_fallback_uses_same_turn_window_and_keeps_pending_tool_response(self):
        from web.views.friend.message.chat import graph as graph_mod
        captured = []
        history = [SystemMessage('规则'), HumanMessage('OLD-SENTINEL'), AIMessage('旧回答')]
        for i in range(15):
            history.extend([HumanMessage(f'旧问题{i}'), AIMessage('旧回复')])
        history.append(HumanMessage('几点了'))
        with ExitStack() as stack:
            stack.enter_context(patch.object(graph_mod, 'MAX_TOOL_ROUNDS', 1))
            stack.enter_context(patch.object(graph_mod, 'CHAT_HISTORY_WINDOW_TURNS', 2))
            app = self.make_graph(stack, [self.tool_call('get_time', {}), self.tool_call('get_time', {}, 't2'), AIMessage('最终回答')], captured)
            result = app.invoke({'messages': history, 'steps': 0, 'friend_id': None},
                                {'configurable': {'thread_id': 'bounded-fallback'}})
        self.assertEqual(len(captured), 3)
        self.assertTrue(all(sum(isinstance(m, HumanMessage) for m in batch) <= 2 for batch in captured))
        self.assertNotIn('OLD-SENTINEL', str(captured[-1]))
        self.assertIn('OLD-SENTINEL', str(result['messages']))
        self.assertEqual([m.tool_call_id for m in captured[-1] if isinstance(m, ToolMessage)], ['t1', 't2'])

    def test_oversized_input_returns_local_answer_without_model_call(self):
        from web.views.friend.message.chat import graph as graph_mod
        captured = []
        with ExitStack() as stack:
            stack.enter_context(patch.object(graph_mod, 'CHAT_INPUT_TOKEN_BUDGET', 3000))
            app = self.make_graph(stack, [], captured)
            result = app.invoke({'messages': [HumanMessage('超长输入' * 3000)], 'steps': 0, 'friend_id': None},
                                {'configurable': {'thread_id': 'oversized-turn'}})
        self.assertEqual(captured, [])
        self.assertTrue(result['messages'][-1].additional_kwargs['deterministic'])
        self.assertIn('上下文预算', result['messages'][-1].content)
