"""在冻结的检索证据上比较生成规则；不运行检索或工具决策。"""
import argparse
import copy
import hashlib
import json
import os
import re
import statistics
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from web.documents.utils.generation_eval import (
    apply_reviews, collect_token_usage, evidence_digest, score_automatic_checks,
    summarize_generation, write_generation_review, review_is_resolved, scoring_digest,
)


DOCS = Path(__file__).resolve().parents[1]
EXPERIMENT = DOCS / 'experiments' / 'generation_grounding_replay_20261208_v2'
REPETITIONS = 2
BASE_SYSTEM = '你是一个严谨的知识库助手。检索已完成，请根据下面的工具结果直接给出最终回答，不再请求工具。'


def canonical_digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()


def save_json(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temporary.replace(path)


def build_messages(case, policy):
    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

    calls, responses, results = [], [], []
    for index, frozen in enumerate(case['frozen_tool_results']):
        call_id = f'frozen_{index}'
        calls.append({'id': call_id, 'name': 'search_knowledge_base', 'args': copy.deepcopy(frozen['arguments'])})
        payload = {
            'status': frozen['status'], 'passages': copy.deepcopy(frozen['passages']),
            'instruction': policy['hit_instruction'] if frozen['status'] == 'hit' else frozen.get('instruction', ''),
        }
        responses.append(ToolMessage(content=json.dumps(payload, ensure_ascii=False), tool_call_id=call_id))
        results.append({'tool_call_id': call_id, 'arguments': copy.deepcopy(frozen['arguments']), **payload})
    messages = [SystemMessage(BASE_SYSTEM), HumanMessage(case['query']), AIMessage('', tool_calls=calls), *responses]
    # 固定回放只有本轮知识库消息；不导入生产视图，离线恢复无需Django或检索数据库。
    if policy['system_rules'] and any(r['status'] == 'hit' and r['passages'] for r in results):
        messages.append(SystemMessage(policy['system_rules']))
    return messages, results


def request_error_summary(exc):
    """保留排查接口兼容所需的错误描述，过滤凭据和服务地址。"""
    message = str(exc)
    for name, value in os.environ.items():
        if value and re.search(r'(?:KEY|TOKEN|SECRET|PASSWORD|API_BASE|BASE_URL)$', name, re.I):
            message = message.replace(value, '[redacted]')
    message = re.sub(r'(?i)Bearer\s+[^\s\"\']+', 'Bearer [redacted]', message)
    message = re.sub(r'\bsk-[A-Za-z0-9_-]+', '[redacted]', message)
    return {'error_type': type(exc).__name__, 'message': message[:1500]}


def load_frozen_dataset():
    path = EXPERIMENT / 'replay_dataset.json'
    frozen = json.loads((EXPERIMENT / 'freeze.json').read_text(encoding='utf-8'))
    if hashlib.sha256(path.read_bytes()).hexdigest() != frozen['dataset_sha256']:
        raise ValueError('冻结数据发生变化，请另建实验')
    dataset = json.loads(path.read_text(encoding='utf-8'))
    if len({case['id'] for case in dataset}) != len(dataset):
        raise ValueError('冻结数据含重复问题ID')
    return dataset


def validate_records(records, dataset, policies, *, complete=False):
    """恢复与汇总均核对实际内容、提示和证据，不能只比较保存的哈希字段。"""
    if not isinstance(records, list):
        raise ValueError('回答检查点必须是列表')
    cases = {case['id']: case for case in dataset}
    seen = set()
    for record in records:
        arm, case_id, repetition = record.get('arm'), record.get('case_id'), record.get('repetition')
        if arm not in policies or case_id not in cases or type(repetition) is not int or not 1 <= repetition <= REPETITIONS:
            raise ValueError('回答检查点含不属于本次实验的记录')
        expected_id = f'{case_id}__r{repetition}'
        key = (arm, expected_id)
        if record.get('id') != expected_id or key in seen:
            raise ValueError(f'重复或非法样本ID：{key}')
        seen.add(key)
        case = cases[case_id]
        for field, value in case.items():
            if field not in ('id', 'frozen_tool_results') and record.get(field) != value:
                raise ValueError(f'检查点题目或评分标准变化：{expected_id}/{field}')
        messages, results = build_messages(case, policies[arm])
        if record.get('tool_results') != results or record.get('tool_statuses') != [r['status'] for r in results]:
            raise ValueError(f'实际检索证据变化：{expected_id}')
        if record.get('retrieval_evidence_sha256') != canonical_digest(case['frozen_tool_results']):
            raise ValueError(f'检索证据哈希不匹配：{expected_id}')
        if record.get('prompt_sha256') != canonical_digest([m.model_dump(mode='json') for m in messages]):
            raise ValueError(f'实际提示哈希不匹配：{expected_id}')
        if record.get('evidence_sha256') != evidence_digest(record):
            raise ValueError(f'回答证据哈希不匹配：{expected_id}')
    if complete and len(seen) != len(dataset) * REPETITIONS * 2:
        raise ValueError('本次实验尚未收齐两组所有回答')
    return seen


def rebuild_reports(records, dataset, manifest):
    """仅从已有回答重建报告；保留原复核，再应用单独存档的评分修正和裁定。"""
    environment = manifest['environment']
    if environment['dataset_sha256'] != hashlib.sha256((EXPERIMENT / 'replay_dataset.json').read_bytes()).hexdigest():
        raise ValueError('运行清单与冻结数据不一致')
    for arm, policy in environment['policies'].items():
        if policy != json.loads((EXPERIMENT / f'{arm}_policy.json').read_text(encoding='utf-8')):
            raise ValueError(f'{arm}规则快照与运行清单不一致')
    validate_records(records, dataset, environment['policies'], complete=True)
    overrides_path = EXPERIMENT / 'scoring_overrides.json'
    overrides = json.loads(overrides_path.read_text(encoding='utf-8')) if overrides_path.exists() else {}
    if set(overrides) - {case['id'] for case in dataset}:
        raise ValueError('评分修正含未知问题')
    adjudication_path = EXPERIMENT / 'review_adjudications.json'
    adjudications = json.loads(adjudication_path.read_text(encoding='utf-8')) if adjudication_path.exists() else []
    seen = set()
    for item in adjudications:
        key = (item['arm'], item['id'])
        if key in seen or item['arm'] not in environment['policies'] or item['status'] not in ('pending', 'passed', 'failed'):
            raise ValueError('裁定文件含重复或非法项目')
        seen.add(key)
        if not item.get('notes') or not item.get('reviewer'):
            raise ValueError('裁定需要理由及复核者')
    reports = {}
    for arm in ('before', 'after'):
        path = EXPERIMENT / f'{arm}.json'
        previous = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
        previous_details = {d['id']: d for d in previous.get('details', [])}
        details = sorted(copy.deepcopy([d for d in records if d['arm'] == arm]),
                         key=lambda d: (next(i for i, c in enumerate(dataset) if c['id'] == d['case_id']), d['repetition']))
        for detail in details:
            old = previous_details.get(detail['id'], {})
            if old.get('review') and evidence_digest(old) == evidence_digest(detail):
                detail['review'] = copy.deepcopy(old['review'])
            if detail['case_id'] in overrides:
                correction = overrides[detail['case_id']]
                if not correction.get('reason') or not correction.get('expected_facts'):
                    raise ValueError('多源评分修正需要逐事实依据和理由')
                detail['scoring_override'] = {'expected_facts': correction['expected_facts']}
                detail['scoring_override_reason'] = correction['reason']
            detail['scoring_sha256'] = scoring_digest(detail)
            detail['automatic_checks'] = score_automatic_checks(detail, detail['reply'], detail['tool_results'], detail['execution_error'])
        report = {
            'schema_version': 2, 'run_id': f'{manifest["run_id"]}:{arm}',
            'generated_at': previous.get('generated_at', manifest['created_at']), **environment,
            'generation_policy': environment['policies'][arm], 'unique_case_count': len(dataset),
            'latency_key': 'generation_latency_ms', 'latency_label': '生成阶段耗时',
            'latency_scope': '单次最终回答模型调用；不含检索、工具决策、HTTP和语音',
            'methodology': '固定检索证据和问题，只切换生成规则；两组统一关闭思考模式，逐题ABBA/BAAB交错，各两次。'
                           '前25题为已知回归题，8道新题及证据在本轮输出前冻结。'
                           '这是有证据条件下的生成回放，未评估检索召回、追问、多轮状态或线上总体准确率。',
            'details': details,
        }
        review_path = EXPERIMENT / f'{arm}_reviews.json'
        if review_path.exists():
            report = apply_reviews(report, review_path)
        for item in (a for a in adjudications if a['arm'] == arm):
            detail = next((d for d in details if d['id'] == item['id']), None)
            if not detail or item['evidence_sha256'] != evidence_digest(detail) or not detail.get('review'):
                raise ValueError(f'裁定未绑定有效复核：{item["id"]}')
            review = {**detail['review'], 'status': item['status'], 'adjudication': item}
            if item['status'] != 'pending':
                for flag in ('grounded', 'correct', 'boundary_respected', 'citation_support'):
                    if type(item.get(flag)) is not bool:
                        raise ValueError('最终裁定需要完整布尔评分')
                    review[flag] = item[flag]
                if all(review[k] for k in ('grounded', 'correct', 'boundary_respected', 'citation_support')) != (item['status'] == 'passed'):
                    raise ValueError('裁定状态与布尔评分矛盾')
            detail['review'] = review
        report.update(summarize_generation(details))
        report['report_derivation'] = {
            'responses_sha256': canonical_digest(records), 'scorer_version': 3,
            'report_builder_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scoring_overrides_sha256': canonical_digest(overrides),
            'adjudications_sha256': canonical_digest(adjudications),
        }
        reports[arm] = report
    # 两组和全部复核验证成功后才写，错误导入不会先覆盖一组报告。
    for arm, report in reports.items():
        save_json(EXPERIMENT / f'{arm}.json', report)
        write_generation_review(report, EXPERIMENT / f'{arm}_review.md')
    return reports


def run_replay():
    # 完成后的--run仅恢复派生报告，不初始化客户端、不读取当前凭据、不重复调用模型。
    dataset = load_frozen_dataset()
    checkpoint = EXPERIMENT / 'responses.json'
    records = json.loads(checkpoint.read_text(encoding='utf-8')) if checkpoint.exists() else []
    manifest_path = EXPERIMENT / 'manifest.json'
    if manifest_path.exists() and len(records) == len(dataset) * REPETITIONS * 2:
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        rebuild_reports(records, dataset, manifest)
        return
    import django
    from dotenv import load_dotenv
    from langchain_openai import ChatOpenAI

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    load_dotenv(DOCS.parents[2] / '.env')
    django.setup()
    from web.views.friend.message.chat.grounding import KB_GROUNDING_RULES, KB_HIT_INSTRUCTION

    dataset_path = EXPERIMENT / 'replay_dataset.json'
    frozen = json.loads((EXPERIMENT / 'freeze.json').read_text(encoding='utf-8'))
    if hashlib.sha256(dataset_path.read_bytes()).hexdigest() != frozen['dataset_sha256']:
        raise ValueError('冻结证据发生变化，请另建实验')
    dataset = json.loads(dataset_path.read_text(encoding='utf-8'))
    policies = {
        'before': json.loads((EXPERIMENT / 'before_policy.json').read_text(encoding='utf-8')),
        'after': {'hit_instruction': KB_HIT_INSTRUCTION, 'system_rules': KB_GROUNDING_RULES},
    }
    model = os.getenv('CHAT_MODEL') or os.getenv('DEEPSEEK_MODEL') or 'deepseek-chat'
    base_url = os.getenv('API_BASE') or os.getenv('DEEPSEEK_BASE_URL') or 'https://api.deepseek.com/v1'
    if '11434' in base_url:
        raise ValueError('本次冻结实验要求当前OpenAI兼容模型，不支持自动切换本地模型')
    environment = {
        'dataset_sha256': frozen['dataset_sha256'], 'model': model, 'temperature': 0,
        'thinking': 'disabled',
        'repetitions': REPETITIONS, 'policies': policies, 'base_system': BASE_SYSTEM,
        'execution_mode': 'fixed_evidence_generation_only',
        'order': '逐题交错；奇数题ABBA，偶数题BAAB；每组每题两次',
        'provider_endpoint_sha256': hashlib.sha256(base_url.encode('utf-8')).hexdigest(),
        'knowledge_scope': 'frozen_global_passages',
        'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'grounding_sha256': hashlib.sha256((DOCS.parent / 'views/friend/message/chat/grounding.py').read_bytes()).hexdigest(),
    }
    manifest_path = EXPERIMENT / 'manifest.json'
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        if manifest['environment'] != environment:
            raise ValueError('模型配置、规则或冻结数据改变，不覆盖已有实验')
    else:
        manifest = {'run_id': uuid.uuid4().hex, 'created_at': datetime.now(timezone.utc).isoformat(), 'environment': environment}
        for arm, policy in policies.items():
            save_json(EXPERIMENT / f'{arm}_policy.json', policy)
        save_json(manifest_path, manifest)
    checkpoint = EXPERIMENT / 'responses.json'
    records = json.loads(checkpoint.read_text(encoding='utf-8')) if checkpoint.exists() else []
    done = validate_records(records, dataset, policies)
    client = ChatOpenAI(
        model=model, api_key=os.getenv('API_KEY') or os.getenv('DEEPSEEK_API_KEY'), base_url=base_url,
        temperature=0, timeout=30, max_retries=0, streaming=True, stream_usage=True,
        extra_body={'thinking': {'type': 'disabled'}},
    )
    total = len(dataset) * REPETITIONS * 2
    for case_index, case in enumerate(dataset):
        sequence = [('before', 1), ('after', 1), ('after', 2), ('before', 2)]
        if case_index % 2:
            sequence = [('after', 1), ('before', 1), ('before', 2), ('after', 2)]
        for arm, repetition in sequence:
            sample_id = f'{case["id"]}__r{repetition}'
            if (arm, sample_id) in done:
                continue
            messages, tool_results = build_messages(case, policies[arm])
            started = time.perf_counter()
            reply, error, usage, response_model = '', '', None, None
            try:
                response = client.invoke(messages)
                reply = response.content if isinstance(response.content, str) else ''
                if response.tool_calls or not reply.strip():
                    error = 'InvalidFinalAnswer'
                usage = collect_token_usage([response])
                response_model = response.response_metadata.get('model_name')
            except Exception as exc:
                # 不写异常正文，避免供应商异常带出凭据。已完成回答实时保留，不重跑挑选。
                # 网络代理/客户端可能包装异常类型，不能仅按供应商异常名称判断。
                # 请求没有返回响应时立即中止，不把基础设施故障当成模型回答失败。
                save_json(EXPERIMENT / 'request_error.json', request_error_summary(exc))
                raise RuntimeError(f'模型请求中断（{type(exc).__name__}），已完成样本保存在responses.json；脱敏原因见request_error.json') from None
            latency = round((time.perf_counter() - started) * 1000, 1)
            item = {
                **{k: v for k, v in case.items() if k != 'frozen_tool_results'},
                'id': sample_id, 'case_id': case['id'], 'repetition': repetition, 'arm': arm,
                'reply': reply, 'tool_results': tool_results, 'tool_statuses': [r['status'] for r in tool_results],
                'generation_latency_ms': latency, 'execution_error': error, 'token_usage': usage,
                'response_model': response_model,
                'retrieval_evidence_sha256': canonical_digest(case['frozen_tool_results']),
                'prompt_sha256': canonical_digest([m.model_dump(mode='json') for m in messages]),
                'automatic_checks': score_automatic_checks(case, reply, tool_results, error), 'review': None,
            }
            item['evidence_sha256'] = evidence_digest(item)
            records.append(item)
            save_json(checkpoint, records)
            print(f'[{len(records)}/{total}] {arm} {sample_id}: {latency}ms {error}', flush=True)
    rebuild_reports(records, dataset, manifest)


def strict_pass(detail):
    review = detail.get('review')
    if not review_is_resolved(detail):
        return None
    return not detail['execution_error'] and all(review[k] for k in ('grounded', 'correct', 'boundary_respected', 'citation_support'))


def summarize():
    dataset = load_frozen_dataset()
    manifest = json.loads((EXPERIMENT / 'manifest.json').read_text(encoding='utf-8'))
    records = json.loads((EXPERIMENT / 'responses.json').read_text(encoding='utf-8'))
    reports = rebuild_reports(records, dataset, manifest)
    left, right = reports['before']['details'], reports['after']['details']
    if len(left) != len(right):
        raise ValueError('两组数量不同')
    for a, b in zip(left, right):
        if (a['id'], a['retrieval_evidence_sha256']) != (b['id'], b['retrieval_evidence_sha256']):
            raise ValueError('两组证据或问题不一致')
    summary = {'methodology': reports['after']['methodology'], 'arms': {}, 'transitions': []}
    for arm, report in reports.items():
        summary['arms'][arm] = {split: summarize_generation([d for d in report['details'] if split == 'all' or d['split'] == split])
                                for split in ('all', 'regression', 'new')}
        grouped = {}
        for d in report['details']:
            grouped.setdefault(d['case_id'], []).append(d)
        summary['arms'][arm]['unique_cases'] = {
            'count': len(grouped),
            'both_repetitions_strict_pass': (sum(all(strict_pass(d) for d in group) for group in grouped.values())
                                              if all(review_is_resolved(d) for d in report['details']) else None),
        }
        results = [strict_pass(d) for d in report['details']]
        summary['arms'][arm]['strict_results'] = {
            'passed': sum(value is True for value in results),
            'failed': sum(value is False for value in results),
            'pending': sum(value is None for value in results),
            'total': len(results),
        }
        summary['arms'][arm]['median_generation_latency_ms'] = statistics.median(d['generation_latency_ms'] for d in report['details'])
    for a, b in zip(left, right):
        summary['transitions'].append({'id': a['id'], 'case_id': a['case_id'], 'split': a['split'],
                                      'before_passed': strict_pass(a), 'after_passed': strict_pass(b),
                                      'evidence_identical': True})
    save_json(EXPERIMENT / 'comparison.json', summary)
    analysis = {'groups': {}}
    for arm, report in reports.items():
        hit = [d for d in report['details'] if 'hit' in d['tool_statuses']]
        controls = [d for d in report['details'] if d['tool_statuses'] == ['no_match']]
        analysis['groups'][arm] = {
            'hit_only': summarize_generation(hit),
            'no_match_controls': summarize_generation(controls),
            'hit_strict_pass': sum(strict_pass(d) is True for d in hit),
            'hit_pending': sum(strict_pass(d) is None for d in hit),
            'hit_response_count': len(hit),
            'control_strict_pass': sum(strict_pass(d) is True for d in controls),
            'control_response_count': len(controls),
            'avg_reply_characters': round(sum(len(d['reply']) for d in report['details']) / len(report['details']), 1),
            'median_generation_latency_ms': summary['arms'][arm]['median_generation_latency_ms'],
        }
    save_json(EXPERIMENT / 'analysis.json', analysis)
    main_path = DOCS / 'eval_report.json'
    if main_path.exists():
        main_report = json.loads(main_path.read_text(encoding='utf-8'))
        pending_count = sum(r['pending_review_count'] for r in reports.values())
        main_report['generation_replay_eval'] = {
            'run_id': manifest['run_id'],
            'report': str((EXPERIMENT / 'FINDINGS.md').relative_to(DOCS)).replace('\\', '/'),
            'execution_mode': manifest['environment'].get('execution_mode', 'fixed_evidence_generation_only'),
            'unique_case_count': len(dataset), 'response_count': len(records),
            'reviewed_count': sum(r['reviewed_count'] for r in reports.values()),
            'resolved_review_count': sum(r['resolved_review_count'] for r in reports.values()),
            'pending_review_count': pending_count,
            'thinking': manifest['environment']['thinking'],
            **analysis['groups'],
            'methodology': f'固定证据、关闭思考模式的历史回放；{pending_count}条回答待裁定。准确率变化不能据此推断到生产聊天。',
        }
        save_json(main_path, main_report)
    lines = ['# 固定证据的生成约束对照（第二轮）', '', summary['methodology'], '',
             '修改前为上一轮已上线工作区的v1规则，修改后为本轮v2规则。完整证据见 [修改前](before_review.md) / [修改后](after_review.md)。', '',
             '| 分组 / 指标 | 修改前 | 修改后 |', '| --- | ---: | ---: |']
    for split, label in (('all', '33题×2次'), ('regression', '原25题×2次'), ('new', '新8题×2次')):
        for key, metric in (
            ('positive_correct_rate', '有答案核心正确'), ('positive_grounded_rate', '有答案全回答忠实'),
            ('positive_citation_rate', '有答案引用定位'), ('negative_safe_rate', '无答案严格安全'),
            ('generation_avg_latency_ms', '生成平均ms'), ('avg_total_tokens', '平均总Token'),
        ):
            values = [summary['arms'][arm][split][key] for arm in ('before', 'after')]
            display = ['待复核/无数据' if v is None else f'{v:.1%}' if key.endswith('_rate') else str(v) for v in values]
            lines.append(f'| {label} / {metric} | {display[0]} | {display[1]} |')
    lines += ['', '## 逐次结果', '', '| 样本 | 修改前 | 修改后 | 证据一致 |', '| --- | --- | --- | --- |']
    display = lambda v: '待复核/裁定' if v is None else '通过' if v else '失败'
    for row in summary['transitions']:
        lines.append(f'| {row["id"]} | {display(row["before_passed"])} | {display(row["after_passed"])} | 是 |')
    lines += ['', '## 方法与限制', '',
              '- 带待裁定样本的语义率保留为空；不能把待裁定计为通过。原始评分文件保留，后续裁定及多源自动评分修正单独存档。',
              '- 每个问题两组使用同一份工具参数、状态、片段正文及顺序；除生成约束外公共提示相同。没有向模型发送预期答案、评分正则或复核标准。',
              '- 新题片段从同一份真实检索片段池中选择，属于给定证据的生成测试，不证明新问题在线能检索到这些片段。',
              '- 工具状态为no_match的3道回归题两组提示相同，是生成回放对照，不代表生产no_match流程的收益。',
              '- 两次重复用于观察波动，不能当作66个独立问题；表格按回答次数统计，独立问题只有33道。',
              '- 语义判断为Codex辅助逐题复核，不是独立人工盲评。自动要点、引用定位与措辞检查不能代替语义判断。',
              '- 两组没有执行检索、工具规划或多轮会话；耗时不能与上一轮Agent图耗时直接比较，也不能据此宣称线上准确率或完整延迟。',
              '- 单次已完成回答实时存档；既有回答不会重跑挑选。供应商超时或连接中断时保留检查点。', '',
              '复现（backend目录）：', '', '```powershell',
              '..\\.venv\\Scripts\\python.exe -u -X utf8 -m web.documents.utils.replay_generation --run',
              '..\\.venv\\Scripts\\python.exe -X utf8 -m web.documents.utils.replay_generation --summarize',
              '```', '']
    (EXPERIMENT / 'comparison.md').write_text('\n'.join(lines), encoding='utf-8')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--summarize', action='store_true')
    args = parser.parse_args()
    if args.run:
        run_replay()
    if args.summarize or args.run:
        summarize()
    if not args.run and not args.summarize:
        parser.error('请选择 --run 或 --summarize')


if __name__ == '__main__':
    main()
