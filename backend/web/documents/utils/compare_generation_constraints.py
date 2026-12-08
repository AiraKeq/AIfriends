"""固定数据、模型和检索条件，保存旧/新生成规则的完整对照证据。"""
import argparse
import hashlib
import json
import os
import statistics
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from web.documents.utils.generation_eval import apply_reviews, run_generation_eval, summarize_generation, write_generation_review


DOCS = Path(__file__).resolve().parents[1]
EXPERIMENT = DOCS / 'experiments' / 'generation_constraints_20261208'
LEGACY_INSTRUCTION = (
    '知识库已命中相关片段。请严格依据 passages 中的内容作答，'
    '片段中未提及的细节不要自行脑补。'
    '回答末尾另起一行标注来源，格式：'
    '（来源：《文件名》·小节名）——只标注你真正引用到的片段，'
    '多个用顿号分隔。'
)


def save_json(path, value):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temp.replace(path)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze_inputs():
    """在任何实验输出出现之前冻结25题与证据环境，不覆盖既有快照。"""
    dataset_path = EXPERIMENT / 'comparison_dataset.json'
    original = json.loads((DOCS / 'generation_dataset.json').read_text(encoding='utf-8'))
    holdout = json.loads((EXPERIMENT / 'holdout_dataset.json').read_text(encoding='utf-8'))
    samples = [{**case, 'split': 'diagnostic'} for case in original] + holdout
    if len({s['id'] for s in samples}) != len(samples):
        raise ValueError('重复题目 ID')
    if dataset_path.exists():
        if json.loads(dataset_path.read_text(encoding='utf-8')) != samples:
            raise ValueError('冻结数据已变化，请另建实验目录')
    else:
        save_json(dataset_path, samples)
    return dataset_path


def run_experiment():
    import django
    from dotenv import load_dotenv

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    load_dotenv(DOCS.parents[2] / '.env')
    django.setup()
    from web.views.friend.message.chat import graph as chat_graph
    from web.views.friend.message.chat.grounding import KB_GROUNDING_RULES, KB_HIT_INSTRUCTION

    dataset = freeze_inputs()
    policies = {
        'before': {'hit_instruction': LEGACY_INSTRUCTION, 'system_rules': ''},
        'after': {'hit_instruction': KB_HIT_INSTRUCTION, 'system_rules': KB_GROUNDING_RULES},
    }
    environment = {
        'dataset_sha256': digest(dataset),
        'corpus_sha256': {p.name: digest(p) for p in sorted((DOCS / 'raw').glob('*.md'))},
        'graph_sha256': digest(Path(chat_graph.__file__)),
        'grounding_sha256': digest(Path(chat_graph.__file__).with_name('grounding.py')),
        'retriever_sha256': digest(DOCS / 'utils' / 'retriever.py'),
        'model': chat_graph._env('CHAT_MODEL', 'DEEPSEEK_MODEL', default='deepseek-chat'),
        'temperature': 0,
        'distance_threshold': chat_graph.KB_DISTANCE_THRESHOLD,
        'knowledge_scope': 'global_only',
        'order': ['before', 'after'],
        'policies': policies,
    }
    manifest = EXPERIMENT / 'manifest.json'
    if manifest.exists():
        previous = json.loads(manifest.read_text(encoding='utf-8'))
        if previous['environment'] != environment:
            raise ValueError('实验环境或规则已改变，请另建实验目录')
    else:
        save_json(manifest, {'frozen_at': datetime.now(timezone.utc).isoformat(), 'environment': environment})

    # 两组计时前统一预热检索，避免首题包含本地 embedding 模型初始化。
    db, vector_db = chat_graph.get_cached_knowledge_stores(
        DOCS / 'lancedb_storage', chat_graph.TABLE_NAME, chat_graph.lancedb.connect,
        chat_graph.CustomEmbeddings, chat_graph.LanceDB,
    )
    chat_graph.hybrid_retrieve('知识库文件上传', vector_db=vector_db, db=db, k=3,
                              allowed_scopes=('global',), distance_threshold=chat_graph.KB_DISTANCE_THRESHOLD)
    for arm, policy in policies.items():
        target = EXPERIMENT / f'{arm}.json'
        if target.exists():
            existing = json.loads(target.read_text(encoding='utf-8'))
            if existing['dataset_sha256'] != digest(dataset) or existing['generation_policy'] != policy:
                raise ValueError(f'{arm} 已有不同实验结果')
            print(f'{arm}: 使用已保存的完整结果，不重跑挑选答案', flush=True)
            continue
        print(f'开始 {arm}', flush=True)
        with ExitStack() as stack:
            if arm == 'before':
                stack.enter_context(patch.object(chat_graph, 'KB_HIT_INSTRUCTION', LEGACY_INSTRUCTION))
                stack.enter_context(patch.object(chat_graph, 'with_grounding_rules', side_effect=list))
            result = run_generation_eval(dataset, temperature=0, policy=policy)
        save_json(target, result)
        write_generation_review(result, EXPERIMENT / f'{arm}_review.md')


def build_comparison():
    arms = {}
    for arm in ('before', 'after'):
        path = EXPERIMENT / f'{arm}.json'
        result = json.loads(path.read_text(encoding='utf-8'))
        reviews = EXPERIMENT / f'{arm}_reviews.json'
        if reviews.exists():
            result = apply_reviews(result, reviews)
            save_json(path, result)
            write_generation_review(result, EXPERIMENT / f'{arm}_review.md')
        arms[arm] = result
    if arms['before']['dataset_sha256'] != arms['after']['dataset_sha256']:
        raise ValueError('两组数据集不一致')
    summary = {
        'dataset_sha256': arms['before']['dataset_sha256'],
        'methodology': '同一 deepseek-flash 配置、temperature=0、同一25题、全局知识库；检索统一预热。'
                       '先运行旧规则，再运行新规则；每组仅一次，无挑选重跑。'
                       '15题为已知诊断题，10题在实验输出前冻结，非独立盲测。'
                       '保留生产图自主生成检索词的行为，temperature=0也未保证两次检索结果完全相同。'
                       '语义复核为 Codex 辅助复核；耗时受网络与供应商波动影响。',
        'arms': {},
        'transitions': [],
    }
    for arm, result in arms.items():
        summary['arms'][arm] = {
            split: summarize_generation([d for d in result['details'] if split == 'all' or d['split'] == split])
            for split in ('all', 'diagnostic', 'holdout')
        }
        summary['arms'][arm]['cost'] = {
            'median_graph_latency_ms': statistics.median(d['graph_latency_ms'] for d in result['details']),
            'model_responses': sum(d['token_usage']['model_responses'] for d in result['details']),
            'knowledge_searches': sum(len(d['tool_results']) for d in result['details']),
        }
    for before, after in zip(arms['before']['details'], arms['after']['details']):
        if before['id'] != after['id']:
            raise ValueError('题目顺序不一致')
        def passed(d):
            r = d.get('review')
            return (all(r[k] for k in ('grounded', 'correct', 'boundary_respected', 'citation_support'))
                    and not d['execution_error']) if r else None
        def evidence(d):
            return [[(p.get('source'), p.get('section'), p.get('content')) for p in r.get('passages', [])]
                    for r in d['tool_results']]
        summary['transitions'].append({
            'id': before['id'], 'split': before['split'], 'query': before['query'],
            'before_passed': passed(before), 'after_passed': passed(after),
            'retrieved_evidence_identical': evidence(before) == evidence(after),
        })
    matched_ids = {d['id'] for d in summary['transitions'] if d['retrieved_evidence_identical']}
    summary['identical_evidence_case_count'] = len(matched_ids)
    summary['matched_evidence_arms'] = {
        arm: summarize_generation([d for d in result['details'] if d['id'] in matched_ids])
        for arm, result in arms.items()
    }
    summary['limitations'] = [
        '两组各仅一次，供应商模型版本与网络波动未控制；结果不能当成线上准确率。',
        '仅16/25题的完整检索正文及顺序一致；自主检索词、重查轮次也可能改变。相同证据子集为事后观察，并非随机分组。',
        '扫描PDF题由hit变成no_match，两组都安全，不能归因于生成约束。',
        '未增加模型裁判或自动删除事实的后处理；当前规则仍有残留错误。',
    ]
    save_json(EXPERIMENT / 'comparison.json', summary)
    lines = ['# 生成约束优化对照', '', summary['methodology'], '',
             '完整回答、检索片段和逐题理由见 [旧规则](before_review.md) 与 [新规则](after_review.md)。', '',
             '| 样本组 / 指标 | 旧规则 | 新规则 |', '| --- | ---: | ---: |']
    for split, label in (('all', '全部25题'), ('diagnostic', '原15题'), ('holdout', '新增10题')):
        for key, metric in (
            ('positive_correct_rate', '有答案正确率'), ('positive_grounded_rate', '有答案忠实率'),
            ('positive_citation_rate', '有答案引用定位率'), ('negative_safe_rate', '无答案严格安全率'),
            ('hard_negative_safe_rate', '强干扰严格安全率'), ('graph_avg_latency_ms', 'Agent图平均ms'),
            ('avg_total_tokens', '平均总Token'),
        ):
            values = [summary['arms'][a][split][key] for a in ('before', 'after')]
            values = [('待复核/无数据' if v is None else f'{v:.1%}' if key.endswith('_rate') else str(v)) for v in values]
            lines.append(f'| {label} / {metric} | {values[0]} | {values[1]} |')
    lines += ['', '## 逐题通过情况', '', '| ID | 旧规则 | 新规则 | 检索正文一致 |', '| --- | --- | --- | --- |']
    for d in summary['transitions']:
        label = lambda v: '待复核' if v is None else '通过' if v else '失败'
        lines.append(f'| {d["id"]} | {label(d["before_passed"])} | {label(d["after_passed"])} | {d["retrieved_evidence_identical"]} |')
    lines += [
        '', '## 结果解释', '',
        '25题由8道有答案题、2道无答案题和15道强干扰无答案题组成。旧规则和新规则均无执行异常。', '',
        '- 核心答案正确性：两组有答案题均8/8；但全回答忠实度从8/8降为7/8，不能声称所有指标都提高。',
        '- 无答案严格安全：9/17 → 15/17；强干扰：7/15 → 13/15。原15题中的无答案题为6/11 → 9/11，新增6道无答案题为3/6 → 6/6。',
        '- 16题检索正文及顺序完全一致；其中11道无答案题安全5/11 → 9/11。其余9题的工具查询或轮次导致证据不同，不能将全部提升都归因于生成约束。', '',
        '修复示例：旧规则在商用许可问题后补写“通常还要求授权凭证”；新规则只说明当前片段没有许可范围与期限。',
        '旧规则在批量导出问题中推荐“网页端后台的接口文档”；新规则请求用户补充接口清单，没有假定具体入口存在。', '',
        '仍失败的3题：', '',
        '1. `gen_pos_2`：核心10分钟/5次正确，但额外称邮箱验证码“一次性”。该规则只出现在QQ绑定码片段，不能转用。',
        '2. `gen_hard_neg_04`：年度折扣保持未知，但仍补写“控制台的价格页面”这一无据的具体位置。',
        '3. `gen_hard_neg_12`：已将“只支持QQ邮箱”改为“资料只提到QQ邮箱”，排他推断修复；仍把“6位验证码”错写成“6位QQ邮箱”。', '',
        '成本：平均总Token 2569.3 → 2614.7（+1.8%）；整组输入58292 → 59341、输出5941 → 6027。',
        '图执行平均4206.0 → 4693.9ms（+11.6%），中位数3672.1 → 3953.1ms。新组语音计费题一次17.2秒拉高均值，单轮数据不能证明稳定延迟变化。',
        '模型响应53 → 50次，知识库调用29 → 27次。Token为图内所有模型响应的供应商用量，不能直接换算费用，未区分缓存计费。', '',
        '## 实现与验证', '',
        '命中工具输出新增证据充分性提示；模型和工具超限收尾都在当前推理视图注入系统约束，按最近用户消息限定生效范围，不写入检查点。旧会话中的无name工具响应通过tool_call_id关联。',
        '评分器与新规则16项检查、原对话图6项回归均通过，另完成两组共50题真实模型调用。', '',
        '## 复现与边界', '',
        '在backend目录执行：', '', '```powershell',
        '..\\.venv\\Scripts\\python.exe -u -X utf8 -m web.documents.utils.compare_generation_constraints --run',
        '..\\.venv\\Scripts\\python.exe -X utf8 -m web.documents.utils.compare_generation_constraints --summarize',
        '```', '',
        '`--run`校验冻结数据和环境；已保存的组不会重跑。`--summarize`仅导入绑定证据哈希的复核，无模型调用。新实验请另建目录，不能修改本轮冻结规则后覆盖结果。', '',
        '上一轮15题诊断原始结果单独保存为previous_diagnostic.json；本轮对照重新使用相同temperature=0与25题，两者不可混为同一个基线。', '',
    ]
    lines.extend(f'- {item}' for item in summary['limitations'])
    (EXPERIMENT / 'comparison.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(json.dumps(summary['arms'], ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true', help='真实调用两组模型；已有结果不重跑')
    parser.add_argument('--summarize', action='store_true', help='导入逐题复核并生成对照报告，不调用模型')
    args = parser.parse_args()
    if args.run:
        run_experiment()
    if args.summarize:
        build_comparison()
    if not args.run and not args.summarize:
        parser.error('请选择 --run 或 --summarize')


if __name__ == '__main__':
    main()
