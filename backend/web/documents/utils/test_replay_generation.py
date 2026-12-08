"""固定证据回放的本地检查：不调用模型、不加载检索数据库。"""
import copy
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import django
from langchain_core.messages import AIMessage, ToolMessage

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from web.documents.utils.generation_eval import summarize_generation
from web.documents.utils.replay_generation import EXPERIMENT, build_messages, canonical_digest
from web.documents.utils import replay_generation
from web.views.friend.message.chat.grounding import KB_GROUNDING_RULES, KB_HIT_INSTRUCTION


class FrozenReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dataset = json.loads((EXPERIMENT / 'replay_dataset.json').read_text(encoding='utf-8'))
        cls.before = json.loads((EXPERIMENT / 'before_policy.json').read_text(encoding='utf-8'))
        cls.after = {'hit_instruction': KB_HIT_INSTRUCTION, 'system_rules': KB_GROUNDING_RULES}

    def test_two_arms_preserve_all_evidence_arguments_order_and_tool_pairs(self):
        original = copy.deepcopy(self.dataset)
        for case in self.dataset:
            a_messages, a_tools = build_messages(case, self.before)
            b_messages, b_tools = build_messages(case, self.after)
            normalized = lambda results: [{k: r[k] for k in ('arguments', 'status', 'passages')} for r in results]
            self.assertEqual(normalized(a_tools), case['frozen_tool_results'])
            self.assertEqual(normalized(a_tools), normalized(b_tools))
            for messages in (a_messages, b_messages):
                calls = [c['id'] for m in messages if isinstance(m, AIMessage) for c in m.tool_calls]
                responses = [m.tool_call_id for m in messages if isinstance(m, ToolMessage)]
                self.assertEqual(calls, responses)
        self.assertEqual(self.dataset, original)

    def test_no_match_control_has_identical_prompts(self):
        controls = [c for c in self.dataset if all(t['status'] == 'no_match' for t in c['frozen_tool_results'])]
        self.assertEqual(len(controls), 3)
        for case in controls:
            before, _ = build_messages(case, self.before)
            after, _ = build_messages(case, self.after)
            self.assertEqual([m.model_dump() for m in before], [m.model_dump() for m in after])

    def test_expected_answers_and_scoring_rubric_are_not_sent_to_model(self):
        case = copy.deepcopy(self.dataset[0])
        sentinel = 'SCORING_ONLY_DO_NOT_SEND_993715'
        case['review_rubric'] = sentinel
        case['required_patterns'] = [sentinel]
        case['expected_source'] = sentinel
        messages, _ = build_messages(case, self.after)
        self.assertNotIn(sentinel, json.dumps([m.model_dump() for m in messages], ensure_ascii=False))

    def test_evidence_digest_detects_content_and_order_changes(self):
        frozen = copy.deepcopy(self.dataset[0]['frozen_tool_results'])
        expected = canonical_digest(frozen)
        frozen[0]['passages'][0]['content'] += '变化'
        self.assertNotEqual(expected, canonical_digest(frozen))
        frozen = copy.deepcopy(self.dataset[0]['frozen_tool_results'])
        frozen[0]['passages'].reverse()
        self.assertNotEqual(expected, canonical_digest(frozen))

    def test_generation_latency_is_separate_from_graph_latency(self):
        detail = {
            'should_hit': False, 'category': 'hard_negative', 'review': None,
            'execution_error': '', 'automatic_checks': {}, 'generation_latency_ms': 12.5,
        }
        summary = summarize_generation([detail])
        self.assertIsNone(summary['graph_avg_latency_ms'])
        self.assertEqual(summary['generation_avg_latency_ms'], 12.5)
        self.assertIsNone(summary['negative_safe_rate'])

    def test_wrapped_network_failure_stops_and_keeps_only_completed_response(self):
        # 覆盖沙箱代理使用自定义异常名的情况，不能再把网络失败批量当成生成样本。
        class OpenAIConnectionError(Exception):
            pass

        import hashlib
        with tempfile.TemporaryDirectory(dir=EXPERIMENT) as directory:
            experiment = Path(directory)
            self.assertTrue(experiment.resolve().is_relative_to(EXPERIMENT.resolve()))
            for name in ('replay_dataset.json', 'before_policy.json'):
                (experiment / name).write_bytes((EXPERIMENT / name).read_bytes())
            (experiment / 'freeze.json').write_text(json.dumps({
                'dataset_sha256': hashlib.sha256((experiment / 'replay_dataset.json').read_bytes()).hexdigest(),
            }), encoding='utf-8')
            responses = [AIMessage('已完成的答案'), OpenAIConnectionError('SENSITIVE_ERROR_BODY')]
            from unittest.mock import Mock
            client = SimpleNamespace(invoke=Mock(side_effect=responses))
            with patch.object(replay_generation, 'EXPERIMENT', experiment), \
                    patch('langchain_openai.ChatOpenAI', return_value=client):
                with self.assertRaises(RuntimeError) as caught:
                    replay_generation.run_replay()
            self.assertNotIn('SENSITIVE_ERROR_BODY', str(caught.exception))
            self.assertEqual(client.invoke.call_count, 2)
            saved = json.loads((experiment / 'responses.json').read_text(encoding='utf-8'))
            self.assertEqual(len(saved), 1)
            self.assertEqual(saved[0]['reply'], '已完成的答案')
            self.assertFalse((experiment / 'after.json').exists())


if __name__ == '__main__':
    unittest.main()
