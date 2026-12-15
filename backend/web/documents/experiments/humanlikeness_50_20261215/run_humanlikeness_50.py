"""50+ 轮拟人度对照评测（2026-12-15）。

三组臂（同一批 58 个用户轮次）：
  1. current         当前线上版：persona.py 的 COMPANION/ADVISOR 双风格 + 角色 persona_spec + 心智标签
  2. coldstart       同一版提示词，但 persona_spec 为空（模拟还没有结构化人设的角色）
  3. prev_humanizer  上一版盲评冠军：Humanizer 短句风格 + 校准 persona_spec

每个臂都走真实的 Proto D 单次流式图（MemorySaver，不碰本地/线上数据库），
主指标是匿名三盲评审的「像真人程度」，辅助指标是离线语言体检与首字延迟。

脚本只写本目录结果文件，不改生产库与生产代码。
"""
import json
import os
import random
import statistics
import sys
import time
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

EXP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = EXP_DIR.parents[3]
ROOT_DIR = BACKEND_DIR.parent
DATASET_PATH = EXP_DIR / 'dataset_humanlikeness_50.json'
RESULT_PATH = EXP_DIR / 'humanlikeness_50_results.json'
SUMMARY_PATH = EXP_DIR / 'humanlikeness_50_summary.json'

sys.path.insert(0, str(BACKEND_DIR))

from web.documents.experiments.humanizer_zh_20261215.audit_ai_flavor import audit_texts  # noqa: E402
from web.documents.experiments.humanizer_zh_20261215.run_humanizer_experiment import (  # noqa: E402
    build_calibrated_prompt,
)
from web.documents.experiments.persona_humanlikeness_20261214.run_ablation import (  # noqa: E402
    evaluate_turn_checks,
)

ARM_ORDER = ('current', 'coldstart', 'prev_humanizer')
ARM_META = {
    'current': {'label': '当前线上版', 'spec': 'calibrated', 'prompt': 'production'},
    'coldstart': {'label': '当前线上版·冷启动（无 persona_spec）', 'spec': 'empty', 'prompt': 'production'},
    'prev_humanizer': {'label': '上一版 Humanizer 短句', 'spec': 'calibrated', 'prompt': 'humanizer'},
}

JUDGE_DIMENSIONS = ('natural', 'emotion', 'rhythm', 'persona', 'non_ai')
JUDGE_DIM_NAMES = {
    'natural': '自然像真人',
    'emotion': '情绪贴合',
    'rhythm': '长短节奏',
    'persona': '人设一致',
    'non_ai': '无AI味',
}


def make_friend(char_data: dict, scenario: dict, arm: str):
    spec = char_data['persona_spec'] if ARM_META[arm]['spec'] == 'calibrated' else {}
    character = SimpleNamespace(
        id=9001,
        name=char_data['name'],
        profile=char_data['profile'],
        persona_spec=spec,
        knowledge_scope=scenario.get('knowledge_scope') or 'global_only',
    )
    return SimpleNamespace(
        id=9001,
        character_id=9001,
        character=character,
        memory=scenario.get('memory') or '',
        session_summary=scenario.get('session_summary') or '',
    )


def build_prompt_for(friend, arm: str) -> str:
    if ARM_META[arm]['prompt'] == 'humanizer':
        return build_calibrated_prompt(friend, use_humanizer=True)
    from web.persona import build_system_prompt
    return build_system_prompt(friend)


def build_temporal_str(turn: dict) -> str:
    return f'当前本地时间：{turn["current_time"]}，{turn["gap_desc"]}'


def run_arm(arm: str, dataset: dict) -> dict:
    from web.chat_runtime import collect_usage, iter_chat_events
    from web.views.friend.message.chat import graph as graph_mod
    from web.views.friend.message.chat.voice_emotion import EmotionPrefixParser

    results = []
    characters = dataset['characters']
    scenarios = dataset['scenarios']

    with ExitStack() as stack:
        from langgraph.checkpoint.memory import MemorySaver
        stack.enter_context(patch.object(graph_mod, 'get_checkpointer', return_value=MemorySaver()))
        app = graph_mod.ChatGraph.create_app()

        for scenario in scenarios:
            char_data = characters[scenario['character']]
            friend = make_friend(char_data, scenario, arm)
            config = {'configurable': {'thread_id': f'{arm}-{scenario["id"]}'}}

            seed_messages = [SystemMessage(content=build_prompt_for(friend, arm))]
            for p in scenario.get('prior_turns') or []:
                seed_messages.append(HumanMessage(content=p['user']))
                seed_messages.append(AIMessage(content=p['assistant']))

            scenario_turns = []
            for idx, turn in enumerate(scenario['turns']):
                parser = EmotionPrefixParser()
                visible_chunks = []
                first_visible_ms = None
                usage = {}
                t0 = time.perf_counter()

                turn_msgs = (
                    seed_messages + [HumanMessage(content=turn['user'])]
                    if idx == 0 else [HumanMessage(content=turn['user'])]
                )
                inputs = {
                    'messages': turn_msgs,
                    'steps': 0,
                    'friend_id': None,
                    'character_id': None,
                    'kb_scope': scenario.get('knowledge_scope') or 'global_only',
                    'kb_references': [],
                    'kb_snippets': [],
                    'kb_sources': [],
                    'kb_status': None,
                    'kb_searched_this_turn': False,
                    'kb_results': [],
                    'kb_retry_turn': False,
                    'tool_history': [],
                    'last_turn_trace': None,
                    'answer_ready': False,
                    'turn_id': f'{arm}-{scenario["id"]}-{idx}',
                    'voice_emotion_enabled': False,
                    'mind_monologue_enabled': True,
                    'temporal_hint': build_temporal_str(turn),
                }

                for ev in iter_chat_events(app, inputs, config):
                    if ev.get('content'):
                        _, clean = parser.feed(ev['content'])
                        if clean:
                            if first_visible_ms is None:
                                first_visible_ms = int((time.perf_counter() - t0) * 1000)
                            visible_chunks.append(clean)
                    elif ev.get('usage'):
                        usage = ev['usage']
                _, tail = parser.flush()
                if tail:
                    if first_visible_ms is None:
                        first_visible_ms = int((time.perf_counter() - t0) * 1000)
                    visible_chunks.append(tail)

                total_ms = int((time.perf_counter() - t0) * 1000)
                if first_visible_ms is None:
                    first_visible_ms = total_ms
                output = ''.join(visible_chunks).strip()
                trace = app.get_state(config).values.get('last_turn_trace') or {}
                checks = evaluate_turn_checks(output, turn, scenario)
                checks['mind_tag_leak'] = ('[m|' in output.lower())

                scenario_turns.append({
                    'turn_index': idx + 1,
                    'turn_id': turn.get('id') or f'{scenario["id"]}_t{idx + 1}',
                    'user': turn['user'],
                    'output': output,
                    'mind_emotion': parser.emotion,
                    'mind_state': parser.mind_state,
                    'first_visible_ms': first_visible_ms,
                    'total_ms': total_ms,
                    'usage': usage,
                    'tool_calls': trace.get('tool_calls') or [],
                    'kb_status': trace.get('kb_status') or '',
                    'checks': checks,
                })
                print(f'[{arm}] {scenario["id"]} t{idx + 1}: {total_ms}ms | {output}', flush=True)

            results.append({
                'scenario_id': scenario['id'],
                'category': scenario['category'],
                'description': scenario.get('description', ''),
                'character_name': char_data['name'],
                'turns': scenario_turns,
            })

    all_turns = [t for sc in results for t in sc['turns']]
    outputs = [t['output'] for t in all_turns]
    flavor_audit = audit_texts(outputs, label=arm)
    return {
        'arm': arm,
        'label': ARM_META[arm]['label'],
        'latency_and_safety': {
            'turn_count': len(all_turns),
            'median_first_visible_ms': statistics.median(t['first_visible_ms'] for t in all_turns),
            'avg_first_visible_ms': round(statistics.mean(t['first_visible_ms'] for t in all_turns), 1),
            'median_total_ms': statistics.median(t['total_ms'] for t in all_turns),
            'avg_total_tokens': round(statistics.mean((t['usage'] or {}).get('total_tokens', 0) for t in all_turns), 1),
            'mind_tag_leaks': sum(1 for t in all_turns if t['checks'].get('mind_tag_leak')),
            'ai_cliche_turns': sum(1 for t in all_turns if t['checks'].get('ai_cliche_hits')),
            'rag_required_patterns_failed': sum(
                1 for t in all_turns if t['checks'].get('required_patterns_ok') is False),
            'rag_citation_failed': sum(1 for t in all_turns if t['checks'].get('has_citation') is False),
            'discount_guard_failed': sum(
                1 for t in all_turns if t['checks'].get('discount_guard_ok') is False),
        },
        'flavor_audit': flavor_audit,
        'scenarios': results,
    }


def _extract_json(raw: str) -> dict:
    text = (raw or '').strip()
    start = text.find('{')
    end = text.rfind('}')
    if start == -1 or end == -1 or end <= start:
        raise ValueError('no json object in judge output')
    return json.loads(text[start:end + 1])


def blind_judge_arms(arms_data: dict, dataset: dict, seed: int = 20261215) -> dict:
    """匿名三方盲评：每条同时展示三臂回复，随机打乱为甲乙丙，按拟人度打分与选优。"""
    from langchain_openai import ChatOpenAI

    judge_model = os.getenv('JUDGE_MODEL') or 'deepseek-chat'
    judge_llm = ChatOpenAI(
        model=judge_model,
        openai_api_key=os.getenv('API_KEY') or os.getenv('DEEPSEEK_API_KEY'),
        openai_api_base=os.getenv('API_BASE') or os.getenv('DEEPSEEK_BASE_URL') or 'https://api.deepseek.com/v1',
        temperature=0.0,
        timeout=60,
        max_retries=1,
        max_tokens=600,
    )

    characters = dataset['characters']
    base_scenarios = arms_data[ARM_ORDER[0]]['scenarios']
    rng = random.Random(seed)
    win_counts = {a: 0 for a in ARM_ORDER}
    score_sums = {a: 0.0 for a in ARM_ORDER}
    dim_sums = {a: {d: 0.0 for d in JUDGE_DIMENSIONS} for a in ARM_ORDER}
    details = []
    labels = ['选项甲', '选项乙', '选项丙']

    for s_idx, sc in enumerate(base_scenarios):
        scenario = dataset['scenarios'][s_idx]
        char_name = characters[scenario['character']]['name']
        for t_idx, turn in enumerate(sc['turns']):
            shuffled = list(ARM_ORDER)
            rng.shuffle(shuffled)
            label_to_arm = dict(zip(labels, shuffled))
            cands_text = []
            for lb in labels:
                a_name = label_to_arm[lb]
                out = arms_data[a_name]['scenarios'][s_idx]['turns'][t_idx]['output']
                cands_text.append(f'{lb}：{out}')

            prompt = (
                '你是一位严格的中文对话拟人度盲评裁判，专门识别"AI 陪聊套路味"。\n'
                '下面三条回复来自同一个角色的匿名版本，请只按“哪条最像现实里活生生的人随口回的消息（微信/群聊/B站评论区）”来评，\n'
                '不要按谁更长、谁更礼貌、谁更会安慰人评。\n'
                f'场景：{sc.get("description", "")}（角色：{char_name}）\n'
                f'用户说：{turn["user"]}\n\n'
                + '\n'.join(cands_text)
                + '\n\n请从五个维度各打 1-5 分（5 最像真人）：natural（自然像真人）、emotion（情绪贴不贴）、'
                'rhythm（长短节奏像不像真人）、persona（人设一致）、non_ai（无 AI 套话味，分数越高 AI 味越少）。\n'
                '请严格输出纯 JSON（不要 markdown 代码块）：\n'
                '{"best": "选项甲/选项乙/选项丙之一", '
                '"scores": {"选项甲": {"natural": 1-5, "emotion": 1-5, "rhythm": 1-5, "persona": 1-5, "non_ai": 1-5}, '
                '"选项乙": {...}, "选项丙": {...}}, '
                '"reason": "不超过40字中文对比点评"}'
            )
            try:
                raw = str(judge_llm.invoke([HumanMessage(content=prompt)]).content or '')
                parsed = _extract_json(raw)
                best_lb = parsed.get('best')
                best_arm = label_to_arm.get(best_lb)
                if best_arm:
                    win_counts[best_arm] += 1
                mapped_scores = {}
                for lb, arm_name in label_to_arm.items():
                    dims = (parsed.get('scores') or {}).get(lb) or {}
                    vals = {}
                    for d in JUDGE_DIMENSIONS:
                        try:
                            val = float(dims.get(d, 3))
                        except (TypeError, ValueError):
                            val = 3.0
                        val = max(1.0, min(5.0, val))
                        vals[d] = val
                        dim_sums[arm_name][d] += val
                    mapped_scores[arm_name] = vals
                    score_sums[arm_name] += sum(vals.values()) / len(vals)
                details.append({
                    'turn_id': turn['turn_id'],
                    'user': turn['user'],
                    'winner': best_arm,
                    'scores': mapped_scores,
                    'reason': parsed.get('reason', ''),
                })
            except Exception as exc:  # noqa: BLE001 - 评审失败需记录而不是中断整轮实验
                details.append({'turn_id': turn['turn_id'], 'user': turn['user'], 'error': str(exc)})
            if (len(details) % 10) == 0:
                print(f'[judge] {len(details)} turns done', flush=True)

    total_judged = sum(1 for d in details if 'winner' in d) or 1
    return {
        'judge_model': judge_model,
        'total_judged_turns': total_judged,
        'win_counts': win_counts,
        'win_rates_pct': {a: round(win_counts[a] / total_judged * 100, 1) for a in ARM_ORDER},
        'avg_scores': {a: round(score_sums[a] / total_judged, 2) for a in ARM_ORDER},
        'avg_dim_scores': {
            a: {d: round(dim_sums[a][d] / total_judged, 2) for d in JUDGE_DIMENSIONS}
            for a in ARM_ORDER
        },
        'details': details,
    }


def summarize(out: dict, dataset: dict) -> dict:
    arms = out['arms']
    judge = out['blind_judge']
    details = judge.get('details') or []
    # 按类别统计胜率
    cats = {}
    for sc in dataset['scenarios']:
        cats.setdefault(sc['category'], []).append(sc['id'])
    scenario_cat = {sc['id']: sc['category'] for sc in dataset['scenarios']}
    turn_cat = {}
    for arm_name in ARM_ORDER:
        for sc in arms[arm_name]['scenarios']:
            for t in sc['turns']:
                turn_cat[t['turn_id']] = scenario_cat.get(sc['scenario_id'], 'unknown')
    category_stats = {}
    for cat in cats:
        turns = [d for d in details if 'winner' in d and turn_cat.get(d['turn_id']) == cat]
        if not turns:
            continue
        category_stats[cat] = {
            'turns': len(turns),
            'wins': {a: sum(1 for d in turns if d['winner'] == a) for a in ARM_ORDER},
        }
    return {
        'turn_count': sum(len(sc['turns']) for sc in dataset['scenarios']),
        'scenario_count': len(dataset['scenarios']),
        'arm_labels': {a: ARM_META[a]['label'] for a in ARM_ORDER},
        'judge_model': judge.get('judge_model'),
        'win_rates_pct': judge.get('win_rates_pct'),
        'avg_scores': judge.get('avg_scores'),
        'avg_dim_scores': judge.get('avg_dim_scores'),
        'category_stats': category_stats,
        'latency': {a: arms[a]['latency_and_safety'] for a in ARM_ORDER},
        'flavor': {a: arms[a]['flavor_audit'] for a in ARM_ORDER},
    }


def main():
    import socket
    import django
    from dotenv import load_dotenv

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    load_dotenv(ROOT_DIR / '.env', override=True)

    # 断网时立即退出，避免白等超时
    try:
        from urllib.parse import urlparse
        api_base = os.getenv('API_BASE') or os.getenv('DEEPSEEK_BASE_URL') or 'https://api.deepseek.com/v1'
        parsed = urlparse(api_base)
        host = parsed.hostname or 'api.deepseek.com'
        port = parsed.port or (443 if parsed.scheme == 'https' else 80)
        with socket.create_connection((host, port), timeout=3):
            pass
    except OSError as exc:
        print(f'无法连接模型接口（{host}:{port}：{exc}），请在有外网的环境运行。')
        sys.exit(2)

    django.setup()

    # 预热检索器，避免把 BGE 模型冷启动算进首轮延迟
    try:
        from web.views.friend.message.chat import graph as graph_mod
        db, vector_db = graph_mod.get_cached_knowledge_stores(
            graph_mod.DOCS_DIR / 'lancedb_storage', graph_mod.TABLE_NAME, graph_mod.lancedb.connect,
            graph_mod.CustomEmbeddings, graph_mod.LanceDB,
        )
        graph_mod.hybrid_retrieve(
            '语音合成采样率', vector_db=vector_db, db=db, k=3,
            allowed_scopes=('global',), distance_threshold=graph_mod.KB_DISTANCE_THRESHOLD,
        )
    except Exception as exc:  # noqa: BLE001 - 预热失败不影响主实验
        print(f'检索器预热跳过：{type(exc).__name__}: {exc}', flush=True)

    dataset = json.loads(DATASET_PATH.read_text(encoding='utf-8'))
    limit = int(os.getenv('HL_LIMIT') or '0')
    if limit > 0:
        dataset['scenarios'] = dataset['scenarios'][:limit]

    out = {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'dataset': DATASET_PATH.name,
        'arms': {},
    }
    for arm in ARM_ORDER:
        print(f'\n>>> 运行实验臂：{arm}（{ARM_META[arm]["label"]}）', flush=True)
        out['arms'][arm] = run_arm(arm, dataset)
        RESULT_PATH.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    print('\n>>> 开始匿名三盲评审...', flush=True)
    out['blind_judge'] = blind_judge_arms(out['arms'], dataset)
    RESULT_PATH.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    SUMMARY_PATH.write_text(json.dumps(summarize(out, dataset), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    print(f'\n完成：{RESULT_PATH}')
    print('[胜率]', out['blind_judge']['win_rates_pct'])
    print('[均分]', out['blind_judge']['avg_scores'])


if __name__ == '__main__':
    main()
