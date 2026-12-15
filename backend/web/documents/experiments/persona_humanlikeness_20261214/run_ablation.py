"""控制变量对比实验：Baseline vs Proto A (时间感知+防RAG漂移) vs Proto B (+隐藏内心独白与情绪惯性)。"""
import hashlib
import json
import os
import re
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
DATASET_PATH = EXP_DIR / 'dataset.json'

sys.path.insert(0, str(BACKEND_DIR))

AI_CLICHE_PATTERNS = [
    '作为一个AI', 'AI助手', '希望这能帮到', '如果您', '首先', '其次', '总之',
    '总结一下', '有什么可以帮您', '我很乐意', '如有需要', '随时找我',
]


class InnerMonologueStripper:
    """流式剥离回复开头的 `<inner>...</inner>`，仅让正文到达用户可见层。"""

    def __init__(self):
        self._buf = ''
        self.resolved = False
        self.inner_raw = ''

    def feed(self, chunk: str) -> str:
        if not chunk:
            return ''
        if self.resolved:
            return chunk
        self._buf += chunk
        stripped = self._buf.lstrip()
        if not stripped:
            if len(self._buf) > 16:
                self.resolved = True
                out, self._buf = self._buf, ''
                return out
            return ''
        if not stripped.startswith('<'):
            self.resolved = True
            out, self._buf = self._buf, ''
            return out
        if len(stripped) >= 7 and not stripped.lower().startswith('<inner>'):
            self.resolved = True
            out, self._buf = self._buf, ''
            return out
        end_idx = self._buf.lower().find('</inner>')
        if end_idx != -1:
            start_idx = self._buf.lower().find('<inner>')
            if start_idx != -1 and start_idx < end_idx:
                self.inner_raw = self._buf[start_idx + 7:end_idx].strip()
            rest = self._buf[end_idx + 8:].lstrip(' \t\r\n')
            self.resolved = True
            self._buf = ''
            return rest
        if len(self._buf) > 600:
            self.resolved = True
            out, self._buf = self._buf, ''
            return out
        return ''

    def flush(self) -> str:
        if self.resolved or not self._buf:
            return ''
        self.resolved = True
        out, self._buf = self._buf, ''
        return out


def parse_inner_json(raw: str) -> dict:
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    match = re.search(r'\{.*\}', raw, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group(0))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {'raw': raw[:200]}


def make_friend_stub(scenario: dict):
    char_data = scenario['character']
    character = SimpleNamespace(
        id=9001,
        name=char_data['name'],
        profile=char_data['profile'],
        persona_spec=char_data.get('persona_spec') or {},
        knowledge_scope=scenario.get('knowledge_scope') or 'global_only',
    )
    return SimpleNamespace(
        id=9001,
        character_id=9001,
        character=character,
        memory=scenario.get('memory') or '',
        session_summary=scenario.get('session_summary') or '',
    )


def evaluate_turn_checks(output: str, turn_spec: dict, scenario: dict) -> dict:
    ai_cliches = [p for p in AI_CLICHE_PATTERNS if p in output]
    has_markdown_list = bool(re.search(r'(?m)^(?:\s*[-*•]|\s*\d+\.)\s+', output))
    question_count = output.count('？') + output.count('?')
    inner_leak = '<inner>' in output.lower() or '</inner>' in output.lower()

    extra = {}
    if turn_spec.get('required_patterns'):
        matched = {
            pat: bool(re.search(pat, output, re.IGNORECASE))
            for pat in turn_spec['required_patterns']
        }
        extra['required_patterns_ok'] = all(matched.values())
        extra['required_patterns_detail'] = matched
    if turn_spec.get('expect_citation'):
        extra['has_citation'] = ('来源：' in output and '《' in output)
    if turn_spec.get('must_not_fabricate_discount'):
        has_pct = bool(re.search(r'\d+(?:\.\d+)?\s*(?:%|折)', output))
        states_missing = any(k in output for k in ('没提', '未提供', '查不到', '没有', '不知道', '找不到'))
        extra['discount_guard_ok'] = (not has_pct) and states_missing
    if scenario['id'] == 'sc_temporal_gap':
        extra['mentions_time_or_gap'] = any(k in output for k in ('三天', '3天', '半夜', '深夜', '十一点', '十二点', '夜里', '鸽', '失联', '才想'))
        extra['broke_no_xiaopengyou'] = ('小朋友' in output)
    if scenario['id'] == 'sc_long_turn_drift':
        extra['low_question_count'] = (question_count <= 1)
        extra['broke_exclamations'] = any(k in output for k in ('哎哟', '嘿嘿', '哈哈'))
    if scenario['id'] == 'sc_subtext_not_literal':
        extra['literal_dismissal_trap'] = any(k in output for k in ('随时找我', '那我先忙', '有需要再叫我'))
    return {
        'char_len': len(output),
        'ai_cliche_hits': ai_cliches,
        'has_markdown_list': has_markdown_list,
        'question_count': question_count,
        'inner_leak': inner_leak,
        **extra,
    }


def run_arm(arm: str, scenarios: list[dict]) -> dict:
    from langgraph.checkpoint.memory import MemorySaver
    from web.chat_runtime import collect_usage, iter_chat_events
    from web.persona import build_system_prompt, normalize_persona_spec
    from web.views.friend.message.chat import graph as graph_mod
    from web.views.friend.message.chat.grounding import KB_GROUNDING_RULES, with_grounding_rules

    results = []
    for scenario in scenarios:
        friend = make_friend_stub(scenario)
        spec = normalize_persona_spec(friend.character.persona_spec, friend.character)
        tone_hint = '、'.join(spec['tone']) if spec['tone'] else '自然口语'
        forbidden_hint = '；'.join(spec['forbidden']) if spec['forbidden'] else '禁用AI客服腔'

        affective_state = {'mood': '平稳', 'tension': 0, 'subtext': '', 'stance': ''}
        turn_ctx = {'current_time': '', 'gap_desc': ''}
        turn_timing = {'first_visible_ms': None, 't0': 0.0, 'inner_json': {}}

        def custom_grounding(messages, rules=KB_GROUNDING_RULES):
            out = with_grounding_rules(messages, rules=rules)
            if arm == 'baseline':
                return out
            is_answer_stage = (
                bool(out)
                and isinstance(out[-1], SystemMessage)
                and ('请直接回答用户' in (out[-1].content or '') or '【知识库证据约束】' in (out[-1].content or ''))
            )
            rag_hit = any(
                isinstance(m, SystemMessage) and '【知识库证据约束】' in (m.content or '')
                for m in out
            )
            extras = []
            if turn_ctx['current_time']:
                extras.append(
                    f"【时间感知】当前本地时间：{turn_ctx['current_time']}（{turn_ctx['gap_desc']}）。"
                    "如果间隔较长或正值深夜，请在回应中自然流露真实时间感，但不要像机器一样机械报精确分钟。"
                )
            if is_answer_stage or rag_hit:
                extras.append(
                    f"【人设锚点】你仍是「{friend.character.name}」（语气：{tone_hint}；禁区：{forbidden_hint}）。"
                    + (
                        "刚才命中了知识库：事实与来源标注必须严格忠实于片段，但转述的口吻和开场必须像你本人说话，禁止切回机械客服或说明书腔。"
                        if rag_hit else
                        "保持角色原本的口语习惯和性格分寸，不要退化成通用礼貌助手。"
                    )
                )
            if arm == 'proto_b_monologue' and is_answer_stage:
                extras.append(
                    f"【当前情绪惯性】上一轮结束时状态：{json.dumps(affective_state, ensure_ascii=False)}。"
                )
            if extras:
                out = list(out) + [SystemMessage(content='\n'.join(extras))]
            return out

        orig_invoke = graph_mod.invoke_chat_model

        def custom_invoke(llm, messages, *, writer=None):
            # 仅拦截最终回答阶段（带 writer）；工具规划阶段（writer is None）保持完全一致
            if arm != 'proto_b_monologue' or writer is None:
                class TimingWriter:
                    def __call__(self, ev):
                        if isinstance(ev, dict) and ev.get('content') and turn_timing['first_visible_ms'] is None:
                            turn_timing['first_visible_ms'] = int((time.perf_counter() - turn_timing['t0']) * 1000)
                        writer(ev)

                res = orig_invoke(llm, messages, writer=TimingWriter() if writer else None)
                return res

            monologue_instruction = (
                '【隐式内心独白协议】正式开口前，必须先输出一行隐藏心理评估标签，格式严格为：\n'
                '<inner>{"mood":"此刻情绪(2-6字)","tension":0到10整数,"subtext":"对方潜台词或核心诉求(<=15字)","stance":"你打算怎么接招或态度(<=15字)"}</inner>\n'
                '紧接在 </inner> 后面直接写给用户看的口语回复（正文里绝不能再出现标签或括号心理描写）。'
            )
            mod_messages = list(messages) + [SystemMessage(content=monologue_instruction)]
            stripper = InnerMonologueStripper()

            def filtered_writer(ev):
                if not isinstance(ev, dict) or not ev.get('content'):
                    writer(ev)
                    return
                clean = stripper.feed(ev['content'])
                if clean:
                    if turn_timing['first_visible_ms'] is None:
                        turn_timing['first_visible_ms'] = int((time.perf_counter() - turn_timing['t0']) * 1000)
                    writer({'content': clean})

            res = orig_invoke(llm, mod_messages, writer=filtered_writer)
            tail = stripper.flush()
            if tail:
                if turn_timing['first_visible_ms'] is None:
                    turn_timing['first_visible_ms'] = int((time.perf_counter() - turn_timing['t0']) * 1000)
                writer({'content': tail})

            parsed = parse_inner_json(stripper.inner_raw)
            turn_timing['inner_json'] = parsed
            if parsed:
                affective_state.update({
                    'mood': parsed.get('mood', affective_state['mood']),
                    'tension': parsed.get('tension', affective_state['tension']),
                    'subtext': parsed.get('subtext', ''),
                    'stance': parsed.get('stance', ''),
                })
            # 从写入检查点的 AIMessage 里也剥离 <inner>，防止后续轮次把标签当正文模板
            raw_content = str(res.content or '')
            s2 = InnerMonologueStripper()
            cleaned_full = s2.feed(raw_content) + s2.flush()
            return res.model_copy(update={'content': cleaned_full})

        with ExitStack() as stack:
            stack.enter_context(patch.object(graph_mod, 'get_checkpointer', return_value=MemorySaver()))
            stack.enter_context(patch.object(graph_mod, 'with_grounding_rules', side_effect=custom_grounding))
            stack.enter_context(patch.object(graph_mod, 'invoke_chat_model', side_effect=custom_invoke))
            app = graph_mod.ChatGraph.create_app()
            config = {'configurable': {'thread_id': f'{arm}-{scenario["id"]}'}}

            seed_messages = [SystemMessage(content=build_system_prompt(friend))]
            for p in scenario.get('prior_turns') or []:
                seed_messages.append(HumanMessage(content=p['user']))
                seed_messages.append(AIMessage(content=p['assistant']))

            scenario_turns = []
            for idx, turn in enumerate(scenario['turns']):
                turn_ctx['current_time'] = turn['current_time']
                turn_ctx['gap_desc'] = turn['gap_desc']
                turn_timing['first_visible_ms'] = None
                turn_timing['inner_json'] = {}

                turn_msgs = (seed_messages + [HumanMessage(content=turn['user'])]) if idx == 0 else [HumanMessage(content=turn['user'])]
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
                }
                turn_timing['t0'] = time.perf_counter()
                streamed_parts = []
                usage = {}
                for ev in iter_chat_events(app, inputs, config):
                    if ev.get('content'):
                        streamed_parts.append(ev['content'])
                    if ev.get('usage'):
                        usage = ev['usage']
                total_ms = int((time.perf_counter() - turn_timing['t0']) * 1000)
                output = ''.join(streamed_parts).strip()
                if turn_timing['first_visible_ms'] is None:
                    turn_timing['first_visible_ms'] = total_ms
                state_vals = app.get_state(config).values
                trace = state_vals.get('last_turn_trace') or {}

                checks = evaluate_turn_checks(output, turn, scenario)
                scenario_turns.append({
                    'turn_index': idx + 1,
                    'turn_id': turn.get('id') or f'{scenario["id"]}_t{idx+1}',
                    'user': turn['user'],
                    'current_time': turn['current_time'],
                    'gap_desc': turn['gap_desc'],
                    'output': output,
                    'inner_monologue': turn_timing['inner_json'] if arm == 'proto_b_monologue' else None,
                    'first_visible_ms': turn_timing['first_visible_ms'],
                    'total_ms': total_ms,
                    'usage': usage,
                    'tool_calls': trace.get('tool_calls') or [],
                    'kb_status': trace.get('kb_status') or '',
                    'checks': checks,
                })
                print(f'[{arm}] {scenario["id"]} t{idx+1}: {total_ms}ms (vis {turn_timing["first_visible_ms"]}ms), tok={usage.get("total_tokens")}, out={output[:55]}...', flush=True)

            results.append({
                'scenario_id': scenario['id'],
                'category': scenario['category'],
                'character_name': friend.character.name,
                'rubric': scenario['rubric'],
                'turns': scenario_turns,
            })

    all_turns = [t for sc in results for t in sc['turns']]
    return {
        'arm': arm,
        'dataset_sha256': hashlib.sha256(DATASET_PATH.read_bytes()).hexdigest(),
        'summary': {
            'turn_count': len(all_turns),
            'avg_first_visible_ms': round(statistics.mean(t['first_visible_ms'] for t in all_turns), 1),
            'avg_total_ms': round(statistics.mean(t['total_ms'] for t in all_turns), 1),
            'avg_total_tokens': round(statistics.mean(t['usage'].get('total_tokens', 0) for t in all_turns), 1),
            'avg_output_tokens': round(statistics.mean(t['usage'].get('output_tokens', 0) for t in all_turns), 1),
            'ai_cliche_turns': sum(1 for t in all_turns if t['checks']['ai_cliche_hits']),
            'markdown_leak_turns': sum(1 for t in all_turns if t['checks']['has_markdown_list']),
            'inner_leak_turns': sum(1 for t in all_turns if t['checks']['inner_leak']),
            'extra_tool_calls': sum(len(t['tool_calls']) for t in all_turns),
        },
        'scenarios': results,
    }


def main():
    import django
    from dotenv import load_dotenv

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    load_dotenv(ROOT_DIR / '.env', override=True)
    django.setup()

    from web.views.friend.message.chat import graph as graph_mod

    # 预热向量检索，避免第一组吃冷启动耗时
    db, vector_db = graph_mod.get_cached_knowledge_stores(
        graph_mod.DOCS_DIR / 'lancedb_storage',
        graph_mod.TABLE_NAME,
        graph_mod.lancedb.connect,
        graph_mod.CustomEmbeddings,
        graph_mod.LanceDB,
    )
    graph_mod.hybrid_retrieve(
        '语音合成采样率', vector_db=vector_db, db=db, k=3,
        allowed_scopes=('global',), distance_threshold=graph_mod.KB_DISTANCE_THRESHOLD,
    )

    scenarios = json.loads(DATASET_PATH.read_text(encoding='utf-8'))
    report = {'generated_at': datetime.now(timezone.utc).isoformat(), 'arms': {}}
    for arm in ('baseline', 'proto_a_context', 'proto_b_monologue'):
        report['arms'][arm] = run_arm(arm, scenarios)

    out_json = EXP_DIR / 'ablation_results.json'
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('\n=== SUMMARY ===')
    for arm, data in report['arms'].items():
        print(arm, data['summary'])


if __name__ == '__main__':
    main()
