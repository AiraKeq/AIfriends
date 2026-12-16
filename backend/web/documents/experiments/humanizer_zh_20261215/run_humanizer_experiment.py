"""Humanizer-zh 对话去 AI 味对照实验（不改生产库与生产代码）。

三组对照臂（均采用线上真实 Proto D 单次流式协议 + 心智标签）：
  1. arm0_prod_baseline       : 现有生产 persona.py (v2) + 现有边界话术 + 默认采样参数
  2. arm1_humanizer_cal       : 聊天适配版 Humanizer-zh 精简提示 + 校准示范 + 人设化边界话术（零额外延迟）
  3. arm2_humanizer_sampling  : arm1 + 采样参数探索（temperature=0.75, frequency_penalty=0.35）

实测输出：
  - 首字可见延迟（ms）、总耗时、Token 开销、[m|...] 标签泄漏、RAG 正负例与 4 题探针触发率
  - 调用 audit_ai_flavor.py 计算“短反应占比 / 舒适区挤堆 / 句尾追问率 / 套话命中 / 前缀自重复”
  - 匿名三盲裁判对比（随机打乱 X/Y/Z 顺序，避免先入为主偏见）

2026-12-15 修订（退役）：
  本文件的 arm1/arm2 采用“短句=真人感”的 HUMANIZER_CHAT_GLOBAL_STYLE，且盲评 Prompt 偏向
  “像微信/群聊/B 站短消息”。这与 AIFriends 现行风格冲突：人说话是有情感的，生硬短词只会体现冷漠
  （见同目录 chat_humanizer_guide.md 修订版）。这两个短句臂与旧盲评口径已退役，仅保留用于历史复现；
  不要再把它们当作线上风格或评测基线。现行复用方式：chat_humanizer_guide.md（离线规则）
  + audit_ai_flavor.py（离线体检）+ web/persona_generator.py（离线 persona_spec 校准）。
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
from langgraph.checkpoint.memory import MemorySaver

EXP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = EXP_DIR.parents[3]
ROOT_DIR = BACKEND_DIR.parent
DATASET_PATH = EXP_DIR / 'dataset_humanizer.json'
GEN_DATASET_PATH = BACKEND_DIR / 'web' / 'documents' / 'generation_dataset.json'

sys.path.insert(0, str(BACKEND_DIR))

from web.documents.experiments.humanizer_zh_20261215.audit_ai_flavor import audit_texts  # noqa: E402
from web.documents.experiments.persona_humanlikeness_20261214.run_ablation import evaluate_turn_checks  # noqa: E402

# 【已退役 2026-12-15】旧版短句风格提示：仅保留作历史复现。
# 它把“1~8 字短句、少问句”当成真人感，与 AIFriends 现行暖风格冲突，不要再作为 L1 替代或评测对照。
HUMANIZER_CHAT_GLOBAL_STYLE = """【说话风格（真人聊天节奏）】
像熟人在微信里随手发语音或打字，不写台词，不写说明书。
一、长短必须有真实起伏
- 平时随口搭话经常只要 1 到 8 个字（比如“在”“行”“笑死”“哪个牌子”“没咋地”“太惨了”），单条不超过 {max_chars} 字。
- 没话可接就简短回一句停住，不必凑够两句话，更不要强行找下一轮话题。
二、去掉 AI 味和“陪聊三件套”
- 禁止每轮按“先安抚评价 + 再转折叮嘱 + 末尾问一句”的固定格式说话。
- 多数时候用陈述句直接反应，不要在句尾顺手抛反问或试探（“怎么样”“对吧”“开心了吗”“忙啥呢”）。
- 别用“哎哟/嘿”开头装热心，少用“其实/不过/说实话/听起来/倒是/就是有点”这类书面过渡词。
- 禁止“不是…而是…”假对比、三段排比、长“的”字定语、破折号、括号动作描写和表情符号（语音念不出来）。
- 不编造没发生的经历和没查到的数字；不知道或没查到就直说，别用“可用信息有限”等免责套话。"""


def build_calibrated_prompt(friend, *, use_humanizer: bool) -> str:
    from web.persona import CORE_CONTRACT, build_system_prompt, persona_block, reply_max_chars, scene_block, state_block

    if not use_humanizer:
        return build_system_prompt(friend)
    character = friend.character
    blocks = [
        CORE_CONTRACT.format(name=character.name),
        HUMANIZER_CHAT_GLOBAL_STYLE.format(max_chars=reply_max_chars()),
        persona_block(character),
        scene_block(),
        state_block(getattr(friend, 'memory', ''), getattr(friend, 'session_summary', '')),
    ]
    return '\n\n'.join(block for block in blocks if block)


def make_arm_friend(scenario: dict, *, calibrated: bool):
    char_data = scenario['character']
    spec_key = 'persona_spec_calibrated' if calibrated else 'persona_spec_baseline'
    character = SimpleNamespace(
        id=9001,
        name=char_data['name'],
        profile=char_data['profile'],
        persona_spec=char_data.get(spec_key) or {},
        knowledge_scope=scenario.get('knowledge_scope') or 'global_only',
    )
    return SimpleNamespace(
        id=9001,
        character_id=9001,
        character=character,
        memory=scenario.get('memory') or '',
        session_summary=scenario.get('session_summary') or '',
    )


def build_temporal_str(turn: dict) -> str:
    return f'当前本地时间：{turn["current_time"]}，{turn["gap_desc"]}'


def run_arm(arm: str, scenarios: list[dict], rag_cases: list[dict]) -> dict:
    from langchain_openai import ChatOpenAI
    from web.chat_runtime import collect_usage, iter_chat_events
    from web.views.friend.message.chat import graph as graph_mod
    from web.views.friend.message.chat.voice_emotion import EmotionPrefixParser

    use_humanizer = arm in ('arm1_humanizer_cal', 'arm2_humanizer_sampling')
    use_sampling = (arm == 'arm2_humanizer_sampling')

    orig_chat_openai_init = ChatOpenAI.__init__

    def patched_chat_openai_init(self, *args, **kwargs):
        if use_sampling:
            kwargs.setdefault('temperature', 0.75)
            kwargs.setdefault('frequency_penalty', 0.35)
        return orig_chat_openai_init(self, *args, **kwargs)

    results = []
    rag_probes = []

    with ExitStack() as stack:
        stack.enter_context(patch.object(graph_mod, 'get_checkpointer', return_value=MemorySaver()))
        if use_sampling:
            stack.enter_context(patch.object(ChatOpenAI, '__init__', patched_chat_openai_init))

        app = graph_mod.ChatGraph.create_app()

        for scenario in scenarios:
            friend = make_arm_friend(scenario, calibrated=use_humanizer)
            config = {'configurable': {'thread_id': f'{arm}-{scenario["id"]}'}}

            seed_messages = [SystemMessage(content=build_calibrated_prompt(friend, use_humanizer=use_humanizer))]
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

                # 当启用 use_humanizer 且进入 RAG 时，微调一下边界提示口吻（把无命中兜底从固定句子改成按人设直说）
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
                    'turn_id': turn.get('id') or f'{scenario["id"]}_t{idx+1}',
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
                print(
                    f'[{arm}] {scenario["id"]} t{idx+1}: {total_ms}ms (首字 {first_visible_ms}ms) | {output}',
                    flush=True,
                )

            results.append({
                'scenario_id': scenario['id'],
                'category': scenario['category'],
                'description': scenario.get('description', scenario['id']),
                'character_name': friend.character.name,
                'turns': scenario_turns,
            })

        # 独立 RAG 触发准确率探针（检验精简提示词和温度参数会不会误伤工具触发）
        probe_friend = make_arm_friend(scenarios[3], calibrated=use_humanizer)
        for rc in rag_cases:
            cfg = {'configurable': {'thread_id': f'probe-{arm}-{rc["id"]}'}}
            t0 = time.perf_counter()
            res = app.invoke({
                'messages': [
                    SystemMessage(content=build_calibrated_prompt(probe_friend, use_humanizer=use_humanizer)),
                    HumanMessage(content=rc['query']),
                ],
                'steps': 0, 'friend_id': None, 'character_id': None, 'kb_scope': 'global_only',
                'kb_references': [], 'kb_snippets': [], 'kb_sources': [], 'kb_status': None,
                'kb_searched_this_turn': False, 'kb_results': [], 'kb_retry_turn': False,
                'tool_history': [], 'last_turn_trace': None, 'answer_ready': False,
                'turn_id': f'probe-{arm}-{rc["id"]}',
                'voice_emotion_enabled': False, 'mind_monologue_enabled': True,
                'temporal_hint': '当前本地时间：2026-12-15 17:40，新对话开始',
            }, cfg)
            ms = int((time.perf_counter() - t0) * 1000)
            trace = res.get('last_turn_trace') or {}
            called_kb = 'search_knowledge_base' in (trace.get('tool_calls') or [])
            rag_probes.append({
                'id': rc['id'],
                'called_kb': called_kb,
                'kb_status': trace.get('kb_status'),
                'ms': ms,
                'output': str(res['messages'][-1].content or ''),
            })
            print(f'[RAG探针:{arm}:{rc["id"]}] 触发检索={called_kb} 状态={trace.get("kb_status")} 耗时={ms}ms', flush=True)

    all_turns = [t for sc in results for t in sc['turns']]
    outputs = [t['output'] for t in all_turns]
    flavor_audit = audit_texts(outputs, label=arm)
    return {
        'arm': arm,
        'latency_and_safety': {
            'turn_count': len(all_turns),
            'median_first_visible_ms': statistics.median(t['first_visible_ms'] for t in all_turns),
            'avg_first_visible_ms': round(statistics.mean(t['first_visible_ms'] for t in all_turns), 1),
            'median_total_ms': statistics.median(t['total_ms'] for t in all_turns),
            'avg_total_tokens': round(statistics.mean((t['usage'] or {}).get('total_tokens', 0) for t in all_turns), 1),
            'mind_tag_leaks': sum(1 for t in all_turns if t['checks'].get('mind_tag_leak')),
            'rag_probe_trigger_rate': round(sum(1 for p in rag_probes if p['called_kb']) / max(1, len(rag_probes)) * 100, 1),
        },
        'flavor_audit': flavor_audit,
        'scenarios': results,
        'rag_probes': rag_probes,
    }


def blind_judge_arms(arms_data: dict, seed: int = 20261215) -> dict:
    """匿名三盲对比裁判：随机打乱三个实验臂的回复为 A/B/C，请评审基于真人微信/B站语感盲选最优与打分。"""
    from langchain_openai import ChatOpenAI

    rng = random.Random(seed)
    judge_llm = ChatOpenAI(
        model=os.getenv('CHAT_MODEL') or os.getenv('DEEPSEEK_MODEL') or 'deepseek-chat',
        openai_api_key=os.getenv('API_KEY') or os.getenv('DEEPSEEK_API_KEY'),
        openai_api_base=os.getenv('API_BASE') or os.getenv('DEEPSEEK_BASE_URL') or 'https://api.deepseek.com/v1',
        temperature=0.0,
        timeout=30,
        extra_body={'thinking': {'type': 'disabled'}},
    )

    arm_names = list(arms_data.keys())
    win_counts = {a: 0 for a in arm_names}
    score_sums = {a: 0.0 for a in arm_names}
    details = []

    base_scenarios = arms_data[arm_names[0]]['scenarios']
    for s_idx, sc in enumerate(base_scenarios):
        for t_idx, turn in enumerate(sc['turns']):
            labels = ['选项甲', '选项乙', '选项丙']
            shuffled_arms = list(arm_names)
            rng.shuffle(shuffled_arms)
            label_to_arm = dict(zip(labels, shuffled_arms))

            cands_text = []
            for lb in labels:
                a_name = label_to_arm[lb]
                out = arms_data[a_name]['scenarios'][s_idx]['turns'][t_idx]['output']
                cands_text.append(f'{lb}：{out}')

            prompt = (
                '你是一位严格的中文对话真实感盲评裁判，专门识别“AI 陪聊套路味”。\n'
                '请从以下三个匿名回复中，判断哪个最像现实中活生生的人（如 B 站评论区或微信熟人聊天）随口回的消息，\n'
                '哪个最像编剧台词/AI 客服固定三件套（先安抚评价+再转折叮嘱+句尾追问）。\n'
                f'场景：{sc.get("description", sc.get("scenario_id", ""))}（角色：{sc["character_name"]}）\n'
                f'用户说：{turn["user"]}\n\n'
                + '\n'.join(cands_text)
                + '\n\n请严格输出纯 JSON（不要加 markdown 代码块）：\n'
                '{"best": "选项甲/选项乙/选项丙之一", "scores": {"选项甲": 1到5整数, "选项乙": 1到5整数, "选项丙": 1到5整数}, "reason": "不超过35字中文对比点评"}'
            )
            try:
                raw = str(judge_llm.invoke([HumanMessage(content=prompt)]).content or '').strip()
                raw = raw.removeprefix('```json').removeprefix('```').removesuffix('```').strip()
                parsed = json.loads(raw)
                best_lb = parsed.get('best')
                best_arm = label_to_arm.get(best_lb)
                if best_arm:
                    win_counts[best_arm] += 1
                mapped_scores = {}
                for lb, arm_name in label_to_arm.items():
                    val = float((parsed.get('scores') or {}).get(lb, 3))
                    score_sums[arm_name] += val
                    mapped_scores[arm_name] = val
                details.append({
                    'turn_id': turn['turn_id'],
                    'user': turn['user'],
                    'winner': best_arm,
                    'scores': mapped_scores,
                    'reason': parsed.get('reason', ''),
                })
            except Exception as exc:
                details.append({'turn_id': turn['turn_id'], 'error': str(exc)})

    total_judged = sum(1 for d in details if 'winner' in d) or 1
    return {
        'total_judged_turns': total_judged,
        'win_counts': win_counts,
        'win_rates_pct': {a: round(win_counts[a] / total_judged * 100, 1) for a in arm_names},
        'avg_scores': {a: round(score_sums[a] / total_judged, 2) for a in arm_names},
        'details': details,
    }


def main():
    import socket
    import django
    from dotenv import load_dotenv

    print('注意：本文件中的短句风格实验臂已退役（2026-12-15），仅作历史复现，请勿用作线上风格或评测基线。', flush=True)

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    load_dotenv(ROOT_DIR / '.env', override=True)

    # 快速检测外网连通性，避免在断网沙箱里长时间等待模型超时重试
    try:
        from urllib.parse import urlparse
        api_base = os.getenv('API_BASE') or os.getenv('DEEPSEEK_BASE_URL') or 'https://api.deepseek.com/v1'
        parsed = urlparse(api_base)
        host = parsed.hostname or 'api.deepseek.com'
        port = parsed.port or (443 if parsed.scheme == 'https' else 80)
        with socket.create_connection((host, port), timeout=2):
            pass
    except OSError as exc:
        print(f'无法连接模型接口（{host}:{port}：{exc}），请在允许外网的环境重新运行本实验。')
        sys.exit(2)

    django.setup()

    from web.views.friend.message.chat import graph as graph_mod
    # 预热知识库检索器，避免冷启动模型加载算进首轮对比延迟
    db, vector_db = graph_mod.get_cached_knowledge_stores(
        graph_mod.DOCS_DIR / 'lancedb_storage', graph_mod.TABLE_NAME, graph_mod.lancedb.connect,
        graph_mod.CustomEmbeddings, graph_mod.LanceDB,
    )
    graph_mod.hybrid_retrieve(
        '语音合成采样率', vector_db=vector_db, db=db, k=3,
        allowed_scopes=('global',), distance_threshold=graph_mod.KB_DISTANCE_THRESHOLD,
    )

    scenarios = json.loads(DATASET_PATH.read_text(encoding='utf-8'))
    gen_cases = json.loads(GEN_DATASET_PATH.read_text(encoding='utf-8'))
    rag_cases = [c for c in gen_cases if c['id'] in ('gen_pos_1', 'gen_pos_2', 'gen_hard_neg_07', 'gen_hard_neg_09')]

    out = {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'arms': {},
    }
    result_path = EXP_DIR / 'humanizer_experiment_results.json'
    for arm in ('arm0_prod_baseline', 'arm1_humanizer_cal', 'arm2_humanizer_sampling'):
        print(f'\n>>> 开始运行实验组：{arm}', flush=True)
        out['arms'][arm] = run_arm(arm, scenarios, rag_cases)
        result_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    print('\n>>> 开始执行匿名三盲对比评审...', flush=True)
    out['blind_judge'] = blind_judge_arms(out['arms'])

    result_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'\n实验全部完成，完整结果已保存：{result_path}')
    for arm, data in out['arms'].items():
        print(f'\n[{arm}] 性能与安全:', data['latency_and_safety'])
        print(f'[{arm}] 语言体检:', data['flavor_audit'])
    print('\n[三盲评审胜率]:', out['blind_judge']['win_rates_pct'])
    print('[三盲平均打分]:', out['blind_judge']['avg_scores'])


if __name__ == '__main__':
    main()
