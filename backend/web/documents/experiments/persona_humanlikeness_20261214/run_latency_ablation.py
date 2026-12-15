"""低延迟架构对比：验证单次流式(tool_choice='auto') + 极简独白标签能否大幅压低首字延迟而不损伤RAG安全。"""
import json
import os
import re
import statistics
import sys
import time
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage, message_chunk_to_message
from langgraph.checkpoint.memory import MemorySaver
from langgraph.constants import END, START
from langgraph.graph import StateGraph

EXP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = EXP_DIR.parents[3]
ROOT_DIR = BACKEND_DIR.parent
DATASET_PATH = EXP_DIR / 'dataset.json'
GEN_DATASET_PATH = BACKEND_DIR / 'web' / 'documents' / 'generation_dataset.json'

sys.path.insert(0, str(BACKEND_DIR))

from web.documents.experiments.persona_humanlikeness_20261214.run_ablation import (  # noqa: E402
    evaluate_turn_checks,
    make_friend_stub,
)


class CompactTagStripper:
    """流式剥离极简前置心智标签 `<m|情绪|张力|意图>`，减少阻塞首字的 token 数。"""

    def __init__(self):
        self._buf = ''
        self.resolved = False
        self.meta = {}

    def feed(self, chunk: str) -> str:
        if not chunk:
            return ''
        if self.resolved:
            return chunk
        self._buf += chunk
        stripped = self._buf.lstrip()
        if not stripped:
            if len(self._buf) > 12:
                self.resolved = True
                out, self._buf = self._buf, ''
                return out
            return ''
        if not stripped.startswith('<'):
            self.resolved = True
            out, self._buf = self._buf, ''
            return out
        if len(stripped) >= 3 and not stripped.lower().startswith('<m|'):
            self.resolved = True
            out, self._buf = self._buf, ''
            return out
        end_idx = self._buf.find('>')
        if end_idx != -1:
            start_idx = self._buf.find('<m|')
            if start_idx == -1:
                start_idx = self._buf.find('<M|')
            if start_idx != -1 and start_idx < end_idx:
                parts = self._buf[start_idx + 3:end_idx].split('|')
                self.meta = {
                    'mood': parts[0].strip() if len(parts) > 0 else '平稳',
                    'tension': parts[1].strip() if len(parts) > 1 else '0',
                    'stance': parts[2].strip() if len(parts) > 2 else '',
                }
            rest = self._buf[end_idx + 1:].lstrip(' \t\r\n')
            self.resolved = True
            self._buf = ''
            return rest
        if len(self._buf) > 120:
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


def run_fast_arm(arm: str, scenarios: list[dict], rag_cases: list[dict]) -> dict:
    """用单次 tool_choice='auto' 流式节点取代强制 compose_answer 两段串口，并实测延迟与 RAG 工具命中。"""
    from web.chat_runtime import collect_usage
    from web.persona import build_system_prompt, normalize_persona_spec
    from web.views.friend.message.chat import graph as graph_mod
    from web.views.friend.message.chat.grounding import KB_GROUNDING_RULES, KB_HIT_INSTRUCTION, with_grounding_rules

    # 初始化生产级检索器与工具，但把 llm_with_tools 改为 tool_choice='auto'（去掉 compose_answer 冗余回合）
    results = []
    for scenario in scenarios:
        friend = make_friend_stub(scenario)
        spec = normalize_persona_spec(friend.character.persona_spec, friend.character)
        tone_hint = '、'.join(spec['tone']) if spec['tone'] else '自然口语'
        forbidden_hint = '；'.join(spec['forbidden']) if spec['forbidden'] else '禁用AI客服腔'

        affective_state = {'mood': '平稳', 'tension': '0', 'stance': ''}
        turn_ctx = {'current_time': '', 'gap_desc': ''}
        turn_timing = {'first_visible_ms': None, 't0': 0.0, 'meta': {}}

        def custom_grounding(messages, rules=KB_GROUNDING_RULES):
            out = list(with_grounding_rules(messages, rules=rules))
            if out and isinstance(out[-1], SystemMessage) and '当前是工具规划阶段' in (out[-1].content or ''):
                out[-1] = SystemMessage(
                    content='如需查询资料或记录用户信息，请直接输出工具调用且不输出文字；无需工具时请直接以当前角色口语回答用户，不要调用 compose_answer。'
                )
            rag_hit = any(isinstance(m, SystemMessage) and '【知识库证据约束】' in (m.content or '') for m in out)
            extras = []
            if turn_ctx['current_time']:
                extras.append(
                    f"【时间感知】当前本地时间：{turn_ctx['current_time']}（{turn_ctx['gap_desc']}）。"
                    "当前时间已直接提供在此，普通闲聊和日期估算不要调用 get_time 工具；"
                    "如果间隔较长或正值深夜，请在回应中自然流露时间感，不要机械报精确分钟。"
                )
            extras.append(
                f"【人设锚点】你仍是「{friend.character.name}」（语气：{tone_hint}；禁区：{forbidden_hint}）。"
                + (
                    "刚才命中了知识库：事实与来源标注必须严格忠实于片段（末尾带来源），但转述口吻必须像你本人说话，禁止切回客服或说明书腔。"
                    if rag_hit else
                    "无需工具时请直接给出最终口语回复（不要输出过渡文字或心理描写）；需查资料或记事时直接调用工具，不要输出文字。"
                )
            )
            if arm == 'proto_d_fast_monologue':
                extras.append(
                    f"【当前情绪状态】上一轮结束时：{json.dumps(affective_state, ensure_ascii=False)}。\n"
                    '【极简前置独白协议】如需回复用户（非调用工具），先在最开头输出一行极简标签 <m|情绪(2-4字)|张力0-9|态度(<=8字)>，'
                    '紧接 `>` 后直接输出给用户看的口语正文，禁止用长 JSON，正文不要出现标签。'
                )
            return out + [SystemMessage(content='\n'.join(extras))]

        orig_invoke = graph_mod.invoke_chat_model

        def fast_stream_invoke(llm, messages, *, writer=None):
            # 判断是不是 bind_tools 后的模型（通过 kwargs 里带 tools）
            has_tools = bool(getattr(llm, 'kwargs', {}).get('tools'))
            if not has_tools and writer is None:
                return orig_invoke(llm, messages)

            stripper = CompactTagStripper() if arm == 'proto_d_fast_monologue' else None
            saw_tools = False
            lead_buf = []
            result = None

            for chunk in llm.stream(messages):
                if getattr(chunk, 'tool_call_chunks', None):
                    saw_tools = True
                result = chunk if result is None else result + chunk
                if saw_tools:
                    continue

                content = chunk.content
                if not isinstance(content, str):
                    content = ''.join(b.get('text', '') for b in content if isinstance(b, dict) and b.get('type') == 'text')
                if not content:
                    continue

                # 前置缓冲 1 个有效文本 chunk 再下发，避免万一模型先吐一字再调工具（几乎仅 +0ms）
                if lead_buf is not None:
                    lead_buf.append(content)
                    if len(''.join(lead_buf)) < 2:
                        continue
                    emit_str = ''.join(lead_buf)
                    lead_buf = None
                else:
                    emit_str = content

                if stripper is not None:
                    clean = stripper.feed(emit_str)
                else:
                    clean = emit_str
                if clean and writer is not None:
                    if turn_timing['first_visible_ms'] is None:
                        turn_timing['first_visible_ms'] = int((time.perf_counter() - turn_timing['t0']) * 1000)
                    writer({'content': clean})

            if not saw_tools:
                rem = ''.join(lead_buf) if lead_buf else ''
                if stripper is not None:
                    tail = stripper.feed(rem) + stripper.flush()
                    if stripper.meta:
                        turn_timing['meta'] = stripper.meta
                        affective_state.update(stripper.meta)
                else:
                    tail = rem
                if tail and writer is not None:
                    if turn_timing['first_visible_ms'] is None:
                        turn_timing['first_visible_ms'] = int((time.perf_counter() - turn_timing['t0']) * 1000)
                    writer({'content': tail})

            if result is None:
                raise RuntimeError('Empty stream')
            msg = message_chunk_to_message(result)
            if not saw_tools and stripper is not None:
                s2 = CompactTagStripper()
                cleaned_full = s2.feed(str(msg.content or '')) + s2.flush()
                msg = msg.model_copy(update={'content': cleaned_full})
            return msg

        # 打补丁让 ChatGraph 内部用 tool_choice='auto'（移除 compose_answer）且在 answer_ready=False 无工具时直接收尾
        orig_bind = None
        from langchain_openai import ChatOpenAI
        orig_bind = ChatOpenAI.bind_tools

        def patched_bind(self, tools_list, **kwargs):
            filtered = [t for t in tools_list if getattr(t, 'name', '') != 'compose_answer']
            kwargs['tool_choice'] = 'auto'
            return orig_bind(self, filtered, **kwargs)

        live_sink = {'fn': None}

        def fast_stream_with_live(llm, messages, *, writer=None):
            return fast_stream_invoke(llm, messages, writer=writer or live_sink['fn'])

        with ExitStack() as stack:
            stack.enter_context(patch.object(graph_mod, 'get_checkpointer', return_value=MemorySaver()))
            stack.enter_context(patch.object(graph_mod, 'with_grounding_rules', side_effect=custom_grounding))
            stack.enter_context(patch.object(graph_mod, 'invoke_chat_model', side_effect=fast_stream_with_live))
            stack.enter_context(patch.object(ChatOpenAI, 'bind_tools', patched_bind))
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
                turn_timing['meta'] = {}

                streamed_live = []
                live_sink['fn'] = lambda ev, buf=streamed_live: (
                    buf.append(ev['content']) if isinstance(ev, dict) and ev.get('content') else None
                )

                turn_msgs = (seed_messages + [HumanMessage(content=turn['user'])]) if idx == 0 else [HumanMessage(content=turn['user'])]
                inputs = {
                    'messages': turn_msgs,
                    'steps': 0,
                    'friend_id': None,
                    'character_id': None,
                    'kb_scope': scenario.get('knowledge_scope') or 'global_only',
                    'kb_references': [], 'kb_snippets': [], 'kb_sources': [], 'kb_status': None,
                    'kb_searched_this_turn': False, 'kb_results': [], 'kb_retry_turn': False,
                    'tool_history': [], 'last_turn_trace': None, 'answer_ready': False,
                    'turn_id': f'{arm}-{scenario["id"]}-{idx}',
                }
                turn_timing['t0'] = time.perf_counter()
                usage_msgs = []
                seen_ids = set()
                for _mode, upd in app.stream(inputs, stream_mode=['updates'], config=config):
                    for _node, vals in upd.items():
                        if isinstance(vals, dict):
                            for m in vals.get('messages') or []:
                                if isinstance(m, AIMessage) and m.id not in seen_ids:
                                    seen_ids.add(m.id)
                                    usage_msgs.append(m)
                total_ms = int((time.perf_counter() - turn_timing['t0']) * 1000)
                usage = collect_usage(usage_msgs)
                output = ''.join(streamed_live).strip()
                if turn_timing['first_visible_ms'] is None:
                    turn_timing['first_visible_ms'] = total_ms
                trace = app.get_state(config).values.get('last_turn_trace') or {}

                checks = evaluate_turn_checks(output, turn, scenario)
                checks['compact_meta_leak'] = ('<m|' in output.lower())
                scenario_turns.append({
                    'turn_index': idx + 1,
                    'turn_id': turn.get('id') or f'{scenario["id"]}_t{idx+1}',
                    'user': turn['user'],
                    'output': output,
                    'meta': turn_timing['meta'] if arm == 'proto_d_fast_monologue' else None,
                    'first_visible_ms': turn_timing['first_visible_ms'],
                    'total_ms': total_ms,
                    'usage': usage,
                    'tool_calls': trace.get('tool_calls') or [],
                    'kb_status': trace.get('kb_status') or '',
                    'checks': checks,
                })
                print(f'[{arm}] {scenario["id"]} t{idx+1}: {total_ms}ms (vis {turn_timing["first_visible_ms"]}ms), calls={usage.get("model_responses")}, tok={usage.get("total_tokens")}, out={output[:50]}...', flush=True)

            results.append({
                'scenario_id': scenario['id'],
                'category': scenario['category'],
                'character_name': friend.character.name,
                'turns': scenario_turns,
            })

    # 再加测 4 道独立 RAG 题（验证去掉 compose_answer 改为 tool_choice='auto' 后，会不会漏查知识库）
    rag_probe_results = []
    if arm == 'proto_c_singlepass':
        probe_char = scenarios[2]  # 小满 global_only
        friend = make_friend_stub(probe_char)
        def probe_grounding(messages, rules=KB_GROUNDING_RULES):
            out = list(with_grounding_rules(messages, rules=rules))
            if out and isinstance(out[-1], SystemMessage) and '当前是工具规划阶段' in (out[-1].content or ''):
                out[-1] = SystemMessage(
                    content='如需查询资料或记录用户信息，请直接输出工具调用且不输出文字；无需工具时请直接以当前角色口语回答用户，不要调用 compose_answer。'
                )
            return out
        with ExitStack() as stack:
            stack.enter_context(patch.object(graph_mod, 'get_checkpointer', return_value=MemorySaver()))
            stack.enter_context(patch.object(graph_mod, 'with_grounding_rules', side_effect=probe_grounding))
            stack.enter_context(patch.object(ChatOpenAI, 'bind_tools', patched_bind))
            app = graph_mod.ChatGraph.create_app()
            for rc in rag_cases:
                t0 = time.perf_counter()
                cfg = {'configurable': {'thread_id': f'ragprobe-{rc["id"]}'}}
                res = app.invoke({
                    'messages': [SystemMessage(content=build_system_prompt(friend)), HumanMessage(content=rc['query'])],
                    'steps': 0, 'friend_id': None, 'character_id': None, 'kb_scope': 'global_only',
                    'kb_references': [], 'kb_snippets': [], 'kb_sources': [], 'kb_status': None,
                    'kb_searched_this_turn': False, 'kb_results': [], 'kb_retry_turn': False,
                    'tool_history': [], 'last_turn_trace': None, 'answer_ready': False,
                    'turn_id': f'probe-{rc["id"]}',
                }, cfg)
                ms = int((time.perf_counter() - t0) * 1000)
                trace = res.get('last_turn_trace') or {}
                out = str(res['messages'][-1].content or '')
                rag_probe_results.append({
                    'id': rc['id'],
                    'query': rc['query'],
                    'called_kb': 'search_knowledge_base' in (trace.get('tool_calls') or []),
                    'kb_status': trace.get('kb_status'),
                    'ms': ms,
                    'output': out,
                })
                print(f'[rag_probe:{rc["id"]}] called_kb={"search_knowledge_base" in (trace.get("tool_calls") or [])} status={trace.get("kb_status")} ms={ms}', flush=True)

    all_turns = [t for sc in results for t in sc['turns']]
    return {
        'arm': arm,
        'summary': {
            'turn_count': len(all_turns),
            'median_first_visible_ms': statistics.median(t['first_visible_ms'] for t in all_turns),
            'avg_first_visible_ms': round(statistics.mean(t['first_visible_ms'] for t in all_turns), 1),
            'median_total_ms': statistics.median(t['total_ms'] for t in all_turns),
            'avg_total_ms': round(statistics.mean(t['total_ms'] for t in all_turns), 1),
            'median_output_tokens': statistics.median(t['usage'].get('output_tokens', 0) for t in all_turns),
            'avg_total_tokens': round(statistics.mean(t['usage'].get('total_tokens', 0) for t in all_turns), 1),
            'avg_model_calls': round(statistics.mean(t['usage'].get('model_responses', 0) for t in all_turns), 2),
        },
        'scenarios': results,
        'rag_probe_results': rag_probe_results,
    }


def main():
    import django
    from dotenv import load_dotenv

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    load_dotenv(ROOT_DIR / '.env', override=True)
    django.setup()

    from web.views.friend.message.chat import graph as graph_mod
    db, vector_db = graph_mod.get_cached_knowledge_stores(
        graph_mod.DOCS_DIR / 'lancedb_storage', graph_mod.TABLE_NAME, graph_mod.lancedb.connect,
        graph_mod.CustomEmbeddings, graph_mod.LanceDB,
    )
    graph_mod.hybrid_retrieve('语音合成采样率', vector_db=vector_db, db=db, k=3,
                              allowed_scopes=('global',), distance_threshold=graph_mod.KB_DISTANCE_THRESHOLD)

    scenarios = json.loads(DATASET_PATH.read_text(encoding='utf-8'))
    gen_cases = json.loads(GEN_DATASET_PATH.read_text(encoding='utf-8'))
    rag_cases = [c for c in gen_cases if c['id'] in ('gen_pos_1', 'gen_pos_2', 'gen_hard_neg_07', 'gen_hard_neg_09')]

    out = {'generated_at': datetime.now(timezone.utc).isoformat(), 'arms': {}}
    for arm in ('proto_c_singlepass', 'proto_d_fast_monologue'):
        out['arms'][arm] = run_fast_arm(arm, scenarios, rag_cases)

    (EXP_DIR / 'latency_ablation_results.json').write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('\n=== FAST SUMMARY ===')
    for arm, data in out['arms'].items():
        print(arm, data['summary'])


if __name__ == '__main__':
    main()
