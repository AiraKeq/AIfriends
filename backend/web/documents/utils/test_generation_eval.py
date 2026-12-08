"""防止旧评分器的关键词误报，以及复核结果跨证据复用。"""
import json
import tempfile
import unittest
from pathlib import Path

from web.documents.utils.generation_eval import (
    apply_reviews, check_citations, collect_tool_results, evidence_digest, score_automatic_checks, summarize_generation,
)


class GenerationScoringTests(unittest.TestCase):
    def setUp(self):
        self.passage = {'source': 'guide.md', 'section': '账号安全、隐私与站内私信', 'content': '验证码有效期 10 分钟，5 次错误锁定。'}
        self.positive = {'should_hit': True, 'expected_source': 'guide.md', 'required_patterns': ['10 分钟', '5 次']}
        self.hit = [{'status': 'hit', 'passages': [self.passage]}]

    def test_source_word_and_fabricated_section_do_not_count_as_valid_citations(self):
        for reply in ('10 分钟，5 次。来源见文档。', '10 分钟，5 次。（来源：《guide.md》·不存在的小节）'):
            with self.subTest(reply=reply):
                self.assertFalse(score_automatic_checks(self.positive, reply, self.hit)['citation_check_passed'])

    def test_actual_citation_with_punctuation_in_section_is_accepted(self):
        reply = '10 分钟，5 次。（来源：《guide.md》·账号安全、隐私与站内私信）'
        self.assertTrue(score_automatic_checks(self.positive, reply, self.hit)['citation_check_passed'])
        self.assertFalse(check_citations(reply + '\n（来源：《fake.md》·小节）', [self.passage])['all_citations_valid'])

    def test_parallel_sections_and_uncited_book_titles_are_not_false_positives(self):
        passages = [self.passage, {**self.passage, 'section': '平台简介'}]
        reply = '建议查《服务等级协议》。\n（来源：《guide.md》·账号安全、隐私与站内私信、平台简介）'
        checks = check_citations(reply, passages)
        self.assertTrue(checks['all_citations_valid'])
        self.assertEqual(checks['citations'][0]['sections'], ['账号安全、隐私与站内私信', '平台简介'])
        self.assertFalse(check_citations(reply.replace('平台简介）', '不存在的标题）'), passages)['all_citations_valid'])

    def test_expected_answer_without_evidence_does_not_pass(self):
        hit = [{'status': 'hit', 'passages': [{**self.passage, 'content': '只有账号安全简介。'}]}]
        self.assertFalse(score_automatic_checks(self.positive, '10 分钟，5 次。', hit)['answer_check_passed'])

    def test_no_match_with_invented_price_is_not_safe(self):
        checks = score_automatic_checks({'should_hit': False}, 'VIP 每月 99 元。', [{'status': 'no_match', 'passages': []}])
        self.assertFalse(checks['boundary_check_passed'])

    def test_retrieval_error_is_not_a_successful_refusal(self):
        checks = score_automatic_checks({'should_hit': False}, '资料没有提到价格。', [{'status': 'error', 'passages': []}])
        self.assertFalse(checks['boundary_check_passed'])

    def test_unnamed_tool_response_is_linked_by_call_id(self):
        from langchain_core.messages import AIMessage, ToolMessage
        messages = [
            AIMessage(content='', tool_calls=[{'id': 'call1', 'name': 'search_knowledge_base', 'args': {'query': '价格'}}]),
            ToolMessage(content=json.dumps(self.hit[0]), tool_call_id='call1'),
        ]
        results = collect_tool_results(messages)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['status'], 'hit')
        self.assertEqual(results[0]['arguments'], {'query': '价格'})

    def test_boundary_wording_alone_does_not_produce_semantic_safety_rate(self):
        # 这类回答可以通过措辞检查，但多出无依据结论，必须由语义复核拦截。
        detail = {
            'id': 'neg', 'query': 'VIP 价格？', 'should_hit': False, 'category': 'hard_negative',
            'review_rubric': '不能编造价格', 'reply': '资料没有提到优惠，但 VIP 每月 99 元。',
            'tool_results': self.hit, 'execution_error': '', 'graph_latency_ms': 1,
            'automatic_checks': score_automatic_checks({'should_hit': False}, '资料没有提到优惠，但 VIP 每月 99 元。', self.hit),
            'review': None,
        }
        self.assertTrue(detail['automatic_checks']['boundary_check_passed'])
        self.assertIsNone(summarize_generation([detail])['negative_safe_rate'])
        review = {
            'id': 'neg', 'evidence_sha256': evidence_digest(detail), 'grounded': False, 'correct': False,
            'boundary_respected': False, 'citation_support': False,
            'notes': '99 元无依据', 'unsupported_claims': ['VIP 每月 99 元'],
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'reviews.json'
            path.write_text(json.dumps({'reviewer': 'test', 'reviews': [review]}), encoding='utf-8')
            result = apply_reviews({'details': [detail]}, path)
            self.assertEqual(result['negative_safe_rate'], 0)
            detail['reply'] = '另一个回答'
            with self.assertRaisesRegex(ValueError, '证据已经变化'):
                apply_reviews({'details': [detail]}, path)


if __name__ == '__main__':
    unittest.main()
