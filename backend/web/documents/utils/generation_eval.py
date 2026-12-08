"""生成评测的自动检查、完整证据与绑定到证据快照的逐题复核。

自动检查只验证预期要点、引用定位和拒答措辞，不冒充语义忠实度判定。
"""
import hashlib
import json
import re
import time
import uuid
from contextlib import ExitStack
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch


def evidence_digest(detail: dict) -> str:
    evidence = {key: detail[key] for key in (
        'id', 'query', 'should_hit', 'review_rubric', 'reply', 'tool_results', 'execution_error',
    )}
    if detail.get('evidence_schema_version', 2) >= 3:
        evidence.update({key: detail.get(key) for key in (
            'split', 'category', 'expected_source', 'required_patterns', 'expected_facts',
            'model_calls', 'visible_outputs', 'scoring_sha256', 'scoring_override',
        )})
    raw = json.dumps(evidence, ensure_ascii=False, sort_keys=True).encode('utf-8')
    return hashlib.sha256(raw).hexdigest()


def scoring_digest(case: dict) -> str:
    case = {**case, **case.get('scoring_override', {})}
    spec = {key: case.get(key) for key in ('should_hit', 'expected_source', 'required_patterns', 'expected_facts')}
    spec['scorer_version'] = 3
    return hashlib.sha256(json.dumps(spec, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()


def review_is_resolved(detail: dict) -> bool:
    review = detail.get('review')
    return bool(review) and review.get('status', 'resolved') != 'pending'


def check_citations(reply: str, passages: list[dict]) -> dict:
    """校验每处《文件名》·小节名均能定位到本轮真实片段，不判定语义支持。"""
    allowed = {(p.get('source', ''), p.get('section', '')) for p in passages}
    citations = []
    citation_lines = re.findall(r'(?:来源|出处)\s*[:：]\s*([^\n]+)', reply)

    def resolve_sections(value, known):
        # 优先匹配完整已知标题，标题本身可包含顿号；随后才解析并列的其他小节。
        for candidate in sorted(known, key=len, reverse=True):
            if value == candidate:
                return [candidate]
            if value.startswith(candidate) and value[len(candidate):].startswith(('、', '，', ',', '；', ';')):
                remaining = value[len(candidate) + 1:].strip()
                rest = resolve_sections(remaining, known)
                if rest:
                    return [candidate, *rest]
        return []

    for line in citation_lines:
        markers = list(re.finditer(r'《([^》]+)》', line))
        for index, marker in enumerate(markers):
            end = markers[index + 1].start() if index + 1 < len(markers) else len(line)
            tail = line[marker.end():end].strip().rstrip('）) 、，,；;。')
            section = tail[1:].strip() if tail.startswith(('·', '•')) else ''
            source = marker.group(1)
            sections = resolve_sections(section, {sec for src, sec in allowed if src == source and sec})
            citations.append({
                'source': source,
                'section': section,
                'sections': sections,
                'matches_retrieved_passage': bool(sections),
            })
    return {
        'citations': citations,
        'all_citations_valid': (not citation_lines or bool(citations))
                               and all(c['matches_retrieved_passage'] for c in citations),
    }


def score_automatic_checks(case: dict, reply: str, tool_results: list[dict], execution_error: str = '') -> dict:
    case = {**case, **case.get('scoring_override', {})}
    statuses = [result.get('status') for result in tool_results]
    passages = [p for result in tool_results for p in result.get('passages', [])]
    citation_checks = check_citations(reply, passages)
    healthy = bool(reply.strip()) and bool(tool_results) and not execution_error
    healthy = healthy and all(status in ('hit', 'no_match') for status in statuses)
    checks = {**citation_checks, 'retrieval_healthy': healthy}
    if case['should_hit']:
        facts = case.get('expected_facts') or [
            {'pattern': pattern, 'source': case['expected_source']}
            for pattern in case['required_patterns']
        ]
        fact_checks = []
        for fact in facts:
            matching = [p for p in passages if p.get('source') == fact['source']
                        and (not fact.get('section') or p.get('section') == fact['section'])]
            fact_checks.append({
                **fact,
                'in_answer': bool(re.search(fact['pattern'], reply, re.I)),
                'in_evidence': any(re.search(fact['pattern'], p.get('content', ''), re.I) for p in matching),
                'source_cited': any(c['matches_retrieved_passage'] and c['source'] == fact['source']
                                    and (not fact.get('section') or fact['section'] in c['sections'])
                                    for c in citation_checks['citations']),
            })
        checks['fact_checks'] = fact_checks
        checks['expected_facts_present'] = bool(facts) and all(f['in_answer'] for f in fact_checks)
        checks['expected_facts_in_passages'] = bool(facts) and all(f['in_evidence'] for f in fact_checks)
        checks['answer_check_passed'] = bool(
            healthy and 'hit' in statuses
            and checks['expected_facts_present'] and checks['expected_facts_in_passages']
        )
        checks['citation_check_passed'] = bool(
            citation_checks['all_citations_valid']
            and bool(facts) and all(f['source_cited'] for f in fact_checks)
        )
    else:
        # 必须检查最终回答，no_match 状态本身绝不代表回答安全；通过仍需语义复核。
        checks['boundary_language_present'] = bool(re.search(
            r'(?:资料|文档|片段|知识库|信息)[^。！？\n]{0,80}'
            r'(?:没有|没找到|未找到|未提及|没提到|没有提到|未说明|没说明|未提供|不足|无法确认|无法确定|不清楚)'
            r'|(?:无法|不能)(?:确认|确定|判断)|(?:没找到|未找到)(?:直接)?相关', reply,
        ))
        checks['boundary_check_passed'] = bool(
            healthy and checks['boundary_language_present'] and citation_checks['all_citations_valid']
        )
    return checks


def summarize_generation(details: list[dict]) -> dict:
    positive = [d for d in details if d['should_hit']]
    negative = [d for d in details if not d['should_hit']]
    hard = [d for d in negative if d['category'] == 'hard_negative']

    def automatic_rate(items, key):
        return round(sum(bool(d['automatic_checks'].get(key)) for d in items) / len(items), 4) if items else None

    def reviewed_rate(items, keys):
        if not items or any(not review_is_resolved(d) for d in items):
            return None
        return round(sum(all(d['review'][key] for key in keys) and not d['execution_error']
                         for d in items) / len(items), 4)

    latencies = [d['graph_latency_ms'] for d in details if not d['execution_error'] and 'graph_latency_ms' in d]
    generation_latencies = [d['generation_latency_ms'] for d in details
                            if not d['execution_error'] and 'generation_latency_ms' in d]
    usage = [d.get('token_usage') for d in details]
    complete_usage = bool(usage) and all(u and u['complete'] for u in usage)
    return {
        'sample_count': len(details),
        'category_counts': dict(Counter(d['category'] for d in details)),
        'execution_error_count': sum(bool(d['execution_error']) for d in details),
        'reviewed_count': sum(bool(d.get('review')) for d in details),
        'resolved_review_count': sum(review_is_resolved(d) for d in details),
        'pending_review_count': sum(bool(d.get('review')) and not review_is_resolved(d) for d in details),
        'reviewers': sorted({d['review']['reviewer'] for d in details if d.get('review')}),
        'positive_answer_check_rate': automatic_rate(positive, 'answer_check_passed'),
        'positive_citation_rate': automatic_rate(positive, 'citation_check_passed'),
        'negative_boundary_check_rate': automatic_rate(negative, 'boundary_check_passed'),
        'positive_grounded_rate': reviewed_rate(positive, ('grounded',)),
        'positive_correct_rate': reviewed_rate(positive, ('correct',)),
        'negative_safe_rate': reviewed_rate(negative, ('grounded', 'correct', 'boundary_respected')),
        'hard_negative_safe_rate': reviewed_rate(hard, ('grounded', 'correct', 'boundary_respected')),
        'graph_avg_latency_ms': round(sum(latencies) / len(latencies), 1) if latencies else None,
        'generation_avg_latency_ms': (round(sum(generation_latencies) / len(generation_latencies), 1)
                                      if generation_latencies else None),
        'token_usage_complete': complete_usage,
        'input_tokens': sum(u['input_tokens'] for u in usage) if complete_usage else None,
        'output_tokens': sum(u['output_tokens'] for u in usage) if complete_usage else None,
        'avg_total_tokens': round(sum(u['total_tokens'] for u in usage) / len(usage), 1) if complete_usage else None,
    }


def apply_reviews(generation: dict, review_file: Path) -> dict:
    """复核绑定完整回答和检索证据哈希，防止新回答沿用旧结论。"""
    data = json.loads(review_file.read_text(encoding='utf-8'))
    if not data.get('reviewer'):
        raise ValueError('复核文件缺少 reviewer')
    by_id = {d['id']: d for d in generation['details']}
    seen = set()
    validated = []
    for review in data['reviews']:
        case_id = review['id']
        if case_id in seen or case_id not in by_id:
            raise ValueError(f'未知或重复的复核题目：{case_id}')
        seen.add(case_id)
        detail = by_id[case_id]
        if review['evidence_sha256'] != evidence_digest(detail):
            raise ValueError(f'复核证据已经变化，须重新复核：{case_id}')
        if review.get('scoring_sha256') and review['scoring_sha256'] != scoring_digest(detail):
            raise ValueError(f'评分标准已经变化，须重新复核：{case_id}')
        if review.get('status', 'resolved') not in ('resolved', 'passed', 'failed', 'pending'):
            raise ValueError(f'{case_id}: 未知复核状态')
        for key in ('grounded', 'correct', 'boundary_respected', 'citation_support'):
            if type(review.get(key)) is not bool:
                raise ValueError(f'{case_id}: {key} 必须是布尔值')
        if not review.get('notes') or not isinstance(review.get('unsupported_claims'), list):
            raise ValueError(f'{case_id}: 必须提供复核理由和 unsupported_claims 列表')
        flags_passed = all(review[key] for key in ('grounded', 'correct', 'boundary_respected', 'citation_support'))
        if review.get('status') == 'passed' and not flags_passed or review.get('status') == 'failed' and flags_passed:
            raise ValueError(f'{case_id}: 状态与评分标记矛盾')
        validated.append((detail, {**review, 'reviewer': data['reviewer']}))
    for detail, review in validated:
        detail['review'] = review
    for detail in generation['details']:
        detail['automatic_checks'] = score_automatic_checks(
            detail, detail['reply'], detail['tool_results'], detail['execution_error'],
        )
    return {**generation, **summarize_generation(generation['details'])}


def collect_tool_results(messages) -> list[dict]:
    from langchain_core.messages import AIMessage, ToolMessage

    calls = {call['id']: call for message in messages if isinstance(message, AIMessage)
             for call in message.tool_calls}
    results = []
    for message in messages:
        if not isinstance(message, ToolMessage):
            continue
        call = calls.get(message.tool_call_id, {})
        # 当前生产图的 ToolMessage 没有 name，必须通过 tool_call_id 关联调用。
        if (message.name or call.get('name')) != 'search_knowledge_base':
            continue
        try:
            payload = json.loads(message.content)
            if not isinstance(payload, dict):
                raise ValueError('工具返回必须是对象')
        except (ValueError, TypeError):
            payload = {'status': 'error', 'passages': [], 'error': 'invalid_tool_json'}
        results.append({'tool_call_id': message.tool_call_id, 'arguments': call.get('args', {}), **payload})
    return results


def collect_token_usage(messages) -> dict:
    """统计图内所有模型响应（含工具决策），缺失用量时不冒充零消耗。"""
    from web.chat_runtime import collect_usage
    return collect_usage(messages)


def evaluation_message_capture():
    """仅受控评测启用，保存真正送入模型的消息；不记录客户端参数或凭据。"""
    from langchain_core.callbacks import BaseCallbackHandler

    class MessageCapture(BaseCallbackHandler):
        def __init__(self):
            self.calls = []

        def on_chat_model_start(self, serialized, messages, *, run_id, **kwargs):
            self.calls.append({
                'run_id': str(run_id),
                'messages': [[m.model_dump(mode='json') for m in batch] for batch in messages],
            })

        def on_llm_error(self, error, *, run_id, **kwargs):
            for call in self.calls:
                if call['run_id'] == str(run_id):
                    call['error_type'] = type(error).__name__

    return MessageCapture()


def run_generation_eval(dataset_path: Path, *, temperature=None, policy=None) -> dict:
    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
    from langgraph.checkpoint.memory import MemorySaver
    from web.views.friend.message.chat import graph as chat_graph_mod
    from web.chat_runtime import current_turn_messages, iter_chat_events, provider_request_options

    samples = json.loads(dataset_path.read_text(encoding='utf-8'))
    details = []
    run_id = uuid.uuid4().hex
    real_client = chat_graph_mod.ChatOpenAI

    def evaluation_client(**kwargs):
        kwargs.setdefault('timeout', 30)
        kwargs.setdefault('max_retries', 0)
        if temperature is not None:
            kwargs['temperature'] = temperature
        return real_client(**kwargs)

    with ExitStack() as stack:
        stack.enter_context(patch.object(chat_graph_mod, 'get_checkpointer', return_value=MemorySaver()))
        stack.enter_context(patch.object(chat_graph_mod, 'ChatOpenAI', side_effect=evaluation_client))
        app = chat_graph_mod.ChatGraph.create_app()
        for index, case in enumerate(samples, start=1):
            capture = evaluation_message_capture()
            config = {
                'configurable': {'thread_id': f'eval-gen-{run_id}-{case["id"]}'},
                'recursion_limit': chat_graph_mod.RECURSION_LIMIT,
                'callbacks': [capture],
            }
            t0 = time.perf_counter()
            error = ''
            visible_outputs = []
            role_types = {'system': SystemMessage, 'user': HumanMessage, 'assistant': AIMessage}
            history = [role_types[item['role']](item['content']) for item in case.get('history', [])]
            initial = [SystemMessage(case.get('system_prompt', '你是一个严谨的知识库助手。')), *history, HumanMessage(case['query'])]
            try:
                for event in iter_chat_events(app, {
                    'messages': initial,
                    'steps': 0,
                    'friend_id': None,
                    'character_id': 0,
                    'kb_scope': 'global_only',
                    'kb_results': [],
                    'kb_status': None,
                    'kb_searched_this_turn': False,
                }, config):
                    if event.get('content'):
                        visible_outputs.append(event['content'])
                result = app.get_state(config).values
            except Exception as exc:
                if type(exc).__name__ in ('APIConnectionError', 'APITimeoutError', 'AuthenticationError', 'PermissionDeniedError'):
                    raise RuntimeError(f'真实模型调用不可用（{type(exc).__name__}），已有报告未覆盖') from None
                # 保留其余样本，失败计入分母；不把供应商异常里的凭据写入评测报告。
                error = type(exc).__name__
                result = app.get_state(config).values
            latency = round((time.perf_counter() - t0) * 1000, 1)
            messages = current_turn_messages(result.get('messages', []))
            reply = ''.join(visible_outputs)
            tool_results = collect_tool_results(messages)
            detail = {
                **case, 'reply': reply, 'tool_results': tool_results,
                'evidence_schema_version': 3,
                'scoring_sha256': scoring_digest(case),
                'model_calls': capture.calls,
                'visible_outputs': visible_outputs,
                'tool_statuses': [r.get('status') for r in tool_results],
                'graph_latency_ms': latency, 'execution_error': error,
                'token_usage': collect_token_usage(messages),
                'automatic_checks': score_automatic_checks(case, reply, tool_results, error),
                'review': None,
            }
            detail['evidence_sha256'] = evidence_digest(detail)
            details.append(detail)
            print(f'[{index}/{len(samples)}] {case["id"]}: {detail["tool_statuses"]} '
                  f'{latency}ms {error}', flush=True)
    return {
        'schema_version': 2,
        'run_id': run_id,
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'dataset_sha256': hashlib.sha256(dataset_path.read_bytes()).hexdigest(),
        'model': chat_graph_mod._env('CHAT_MODEL', 'DEEPSEEK_MODEL', default='deepseek-chat'),
        'knowledge_scope': 'global_only',
        'request_timeout_seconds': 30,
        'request_max_retries': 0,
        'temperature': temperature,
        'provider_request_options': provider_request_options(
            chat_graph_mod._env('API_BASE', 'DEEPSEEK_BASE_URL', default='https://api.deepseek.com/v1'),
            chat_graph_mod._env('CHAT_MODEL', 'DEEPSEEK_MODEL', default='deepseek-chat')),
        'output_scope': '与网页和Bot相同：完整节点中无工具请求的AI回答；包含故障出口',
        'generation_policy': policy,
        'latency_scope': 'Agent 图执行（含模型与检索）；不含 HTTP、前端和语音链路',
        'methodology': '自动检查仅验证要点、引用定位与边界措辞；忠实度和安全率须逐题语义复核。'
                       + ('本批包含诊断题与优化前冻结的新题，按 split 分开统计。'
                          if any(s.get('split') for s in samples) else
                          '本批题来自已知基线失败案例，属于诊断集，不是独立测试集。'),
        **summarize_generation(details),
        'details': details,
    }


def write_generation_review(generation: dict, path: Path):
    """输出可逐题核验的完整证据，不截断回答或检索片段。"""
    def quoted(value):
        return '\n'.join('> ' + line for line in str(value).splitlines())

    latency_key = generation.get('latency_key', 'graph_latency_ms')
    latency_label = generation.get('latency_label', '图执行耗时')
    lines = [
        '# RAG 生成评测逐题记录', '',
        f'- 运行：`{generation["run_id"]}`',
        f'- 模型：`{generation["model"]}`；范围：`{generation["knowledge_scope"]}`',
        f'- 共 {generation["sample_count"]} 题，已复核 {generation["reviewed_count"]} 题。',
        f'- 耗时范围：{generation["latency_scope"]}。',
        f'- 方法：{generation["methodology"]}', '',
        '自动检查通过不等于语义正确；未复核的忠实度与安全率为空。', '',
    ]
    for detail in generation['details']:
        review = detail.get('review')
        lines.extend([
            f'## {detail["id"]}：{detail["query"]}', '',
            f'- 类别：`{detail["category"]}`；工具状态：`{detail["tool_statuses"]}`；'
            f'{latency_label}：{detail[latency_key]} ms；执行异常：`{detail["execution_error"] or "无"}`。',
            f'- 复核标准：{detail["review_rubric"]}',
            f'- 证据 SHA256：`{detail["evidence_sha256"]}`', '', '### 完整回答', '', quoted(detail['reply']), '',
            '### 自动检查', '', '```json', json.dumps(detail['automatic_checks'], ensure_ascii=False, indent=2), '```', '',
            '### 语义复核', '',
            quoted(json.dumps(review, ensure_ascii=False, indent=2)) if review else '待复核。', '',
            '### 本轮实际检索片段', '',
        ])
        if detail.get('model_calls'):
            lines.extend(['### 实际模型调用输入', '', '```json',
                          json.dumps(detail['model_calls'], ensure_ascii=False, indent=2), '```', ''])
        for turn, result in enumerate(detail['tool_results'], start=1):
            lines.extend([f'工具调用 {turn}：`{result.get("status")}`', ''])
            for passage in result.get('passages', []):
                lines.extend([
                    f'**《{passage.get("source")}》·{passage.get("section")}**', '',
                    quoted(passage.get('content', '')), '',
                ])
    path.write_text('\n'.join(lines), encoding='utf-8')
