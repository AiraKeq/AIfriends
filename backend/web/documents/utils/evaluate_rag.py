"""RAG 检索效果与防幻觉闭环评测脚本。

对比 Vector-Only / BM25-Only / Hybrid (BM25 + Vector RRF) 三种检索模式，
并验证真实文档下的「命中溯源 / 未命中追问 / 线索拼接兜底 / 换话题清理」闭环。
"""
import argparse
import json
import os
import time
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import django


def _is_relevant_passage(item: dict, expected_source: str, expected_keyword: str) -> bool:
    if expected_source and item.get('source') != expected_source:
        return False
    if expected_keyword and expected_keyword.lower() not in (item.get('content') or '').lower():
        return False
    return True


def evaluate_modes(dataset: list[dict], vector_db, db) -> dict:
    from web.documents.utils.retriever import clear_bm25_cache, hybrid_retrieve

    modes = ('vector', 'bm25', 'hybrid')
    summary = {}

    for mode in modes:
        clear_bm25_cache()
        pos_total = 0
        pos_hit3 = 0
        mrr_sum = 0.0
        neg_total = 0
        neg_rejected = 0
        latencies_ms = []
        pos_distances = []
        neg_distances = []
        details = []

        for case in dataset:
            t0 = time.perf_counter()
            passages = hybrid_retrieve(
                case['query'],
                vector_db=vector_db,
                db=db,
                k=3,
                mode=mode,
            )
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            latencies_ms.append(elapsed_ms)

            # 额外记录原始向量 top1 距离分布（仅 vector / hybrid 参考）
            if mode in ('vector', 'hybrid'):
                raw_top = vector_db.similarity_search_with_score(case['query'], k=1)
                if raw_top and raw_top[0][1] is not None:
                    raw_dist = round(float(raw_top[0][1]), 4)
                    if case['should_hit']:
                        pos_distances.append(raw_dist)
                    else:
                        neg_distances.append(raw_dist)

            if case['should_hit']:
                pos_total += 1
                matched_rank = None
                for rank, p in enumerate(passages, start=1):
                    if _is_relevant_passage(p, case['expected_source'], case['expected_keyword']):
                        matched_rank = rank
                        break
                hit = matched_rank is not None
                if hit:
                    pos_hit3 += 1
                    mrr_sum += 1.0 / matched_rank
                details.append({
                    'id': case['id'],
                    'category': case['category'],
                    'hit': hit,
                    'rank': matched_rank,
                    'sources': [p.get('source') for p in passages],
                })
            else:
                neg_total += 1
                rejected = len(passages) == 0
                if rejected:
                    neg_rejected += 1
                details.append({
                    'id': case['id'],
                    'category': case['category'],
                    'rejected': rejected,
                    'false_passages': [p.get('source') for p in passages],
                })

        total = pos_total + neg_total
        summary[mode] = {
            'total_queries': total,
            'hit_at_3': round(pos_hit3 / pos_total, 4) if pos_total else 0.0,
            'pos_hits': f'{pos_hit3}/{pos_total}',
            'mrr_at_3': round(mrr_sum / pos_total, 4) if pos_total else 0.0,
            'rejection_acc': round(neg_rejected / neg_total, 4) if neg_total else 0.0,
            'neg_rejected': f'{neg_rejected}/{neg_total}',
            'overall_acc': round((pos_hit3 + neg_rejected) / total, 4) if total else 0.0,
            'avg_latency_ms': round(sum(latencies_ms) / len(latencies_ms), 2) if latencies_ms else 0.0,
            'pos_distance_range': [min(pos_distances), max(pos_distances)] if pos_distances else None,
            'neg_distance_range': [min(neg_distances), max(neg_distances)] if neg_distances else None,
            'details': details,
        }

    return summary


def run_real_closed_loop_checks() -> dict:
    """用真实 LanceDB + CustomEmbeddings 跑通 ChatGraph 闭环流程验证。"""
    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
    from langgraph.checkpoint.memory import MemorySaver
    from web.views.friend.message.chat import graph as chat_graph_mod

    results = {}

    # 1. 真实命中与精确标识符混合召回 + 来源标注检查
    tool_payloads = []
    calls_hit = {'n': 0}

    def llm_hit(messages):
        calls_hit['n'] += 1
        for m in messages:
            if isinstance(m, ToolMessage):
                tool_payloads.append(json.loads(m.content))
        if calls_hit['n'] == 1:
            return AIMessage(
                content='',
                tool_calls=[{'id': 'c1', 'name': 'search_knowledge_base', 'args': {'query': 'cosyvoice-v3-flash'}}],
            )
        p0 = tool_payloads[-1]['passages'][0]
        return AIMessage(content=f'支持 {p0["source"]} 提到的 {p0["section"]}。\n（来源：《{p0["source"]}》·{p0["section"]}）')

    with ExitStack() as stack:
        fake_llm = SimpleNamespace(invoke=llm_hit, bind_tools=lambda t: fake_llm)
        stack.enter_context(patch.object(chat_graph_mod, 'ChatOpenAI', return_value=fake_llm))
        stack.enter_context(patch.object(chat_graph_mod, 'get_checkpointer', return_value=MemorySaver()))
        app = chat_graph_mod.ChatGraph.create_app()
        res_hit = app.invoke(
            {'messages': [SystemMessage('sys'), HumanMessage('cosyvoice-v3-flash 是什么')], 'steps': 0, 'friend_id': 1},
            config={'configurable': {'thread_id': 'eval-real-hit'}},
        )
    results['exact_hybrid_hit'] = {
        'status': tool_payloads[-1]['status'],
        'source': tool_payloads[-1]['passages'][0]['source'],
        'section': tool_payloads[-1]['passages'][0]['section'],
        'match_type': tool_payloads[-1]['passages'][0]['match_type'],
        'reply': res_hit['messages'][-1].content,
    }

    # 2. 未命中 -> 追问 -> 线索合并再查 -> 二次未命中边界兜底（真实检索）
    nomatch_payloads = []
    seen_ids = set()
    turn_nomatch = {'n': 0}

    def llm_nomatch(messages):
        turn_nomatch['n'] += 1
        for m in messages:
            if isinstance(m, ToolMessage) and m.tool_call_id not in seen_ids:
                seen_ids.add(m.tool_call_id)
                nomatch_payloads.append(json.loads(m.content))
        if turn_nomatch['n'] == 1:
            return AIMessage(
                content='',
                tool_calls=[{'id': 'nm1', 'name': 'search_knowledge_base', 'args': {'query': '私有部署多少钱'}}],
            )
        if turn_nomatch['n'] == 2:
            return AIMessage(content='资料里没找到直接相关的。你能给我文档名或关键词吗？或者把相关段落贴过来，我照着核对。')
        if turn_nomatch['n'] == 3:
            return AIMessage(
                content='',
                tool_calls=[{'id': 'nm2', 'name': 'search_knowledge_base', 'args': {'query': '企业版年度报价单'}}],
            )
        return AIMessage(content='按你给的关键词又翻了一遍，还是没找到能直接回答的。要不你把手头的资料直接贴给我？或者我们换个话题。')

    with ExitStack() as stack:
        fake_llm = SimpleNamespace(invoke=llm_nomatch, bind_tools=lambda t: fake_llm)
        stack.enter_context(patch.object(chat_graph_mod, 'ChatOpenAI', return_value=fake_llm))
        stack.enter_context(patch.object(chat_graph_mod, 'get_checkpointer', return_value=MemorySaver()))
        app = chat_graph_mod.ChatGraph.create_app()
        cfg = {'configurable': {'thread_id': 'eval-real-nomatch'}}
        r1 = app.invoke(
            {'messages': [SystemMessage('sys'), HumanMessage('私有部署多少钱')], 'steps': 0, 'friend_id': 1},
            config=cfg,
        )
        r2 = app.invoke(
            {'messages': [HumanMessage('查一下企业版年度报价单')], 'steps': 0, 'friend_id': 1},
            config=cfg,
        )
    results['nomatch_closed_loop'] = {
        'turn1_status': nomatch_payloads[0]['status'],
        'turn1_kb_retried': bool(r1.get('kb_retried')),
        'turn1_pending_query': r1.get('kb_pending_query'),
        'turn2_status': nomatch_payloads[1]['status'],
        'turn2_kb_retried': bool(r2.get('kb_retried')),
        'turn2_pending_query': r2.get('kb_pending_query'),
        'turn2_no_repeat_prompt': '禁止再问' in nomatch_payloads[1]['instruction'],
    }

    # 3. 追问后转移话题 -> 清空 kb_retried 且不污染回答
    switch_step = {'n': 0}

    def llm_switch(messages):
        switch_step['n'] += 1
        if switch_step['n'] == 1:
            return AIMessage(
                content='',
                tool_calls=[{'id': 'sw1', 'name': 'search_knowledge_base', 'args': {'query': '微信小程序登录'}}],
            )
        if switch_step['n'] == 2:
            return AIMessage(content='资料里没找到直接相关的。你能给我文档名或关键词吗？')
        return AIMessage(content='你好呀！今天心情不错，你想聊点什么？')

    with ExitStack() as stack:
        fake_llm = SimpleNamespace(invoke=llm_switch, bind_tools=lambda t: fake_llm)
        stack.enter_context(patch.object(chat_graph_mod, 'ChatOpenAI', return_value=fake_llm))
        stack.enter_context(patch.object(chat_graph_mod, 'get_checkpointer', return_value=MemorySaver()))
        app = chat_graph_mod.ChatGraph.create_app()
        cfg = {'configurable': {'thread_id': 'eval-real-switch'}}
        sw1 = app.invoke(
            {'messages': [SystemMessage('sys'), HumanMessage('支持微信小程序登录吗')], 'steps': 0, 'friend_id': 1},
            config=cfg,
        )
        sw2 = app.invoke(
            {'messages': [HumanMessage('换个话题，今天心情不错')], 'steps': 0, 'friend_id': 1},
            config=cfg,
        )
    results['topic_switch_closed_loop'] = {
        'turn1_kb_retried': bool(sw1.get('kb_retried')),
        'turn2_kb_retried': bool(sw2.get('kb_retried')),
        'turn2_pending_query': sw2.get('kb_pending_query'),
        'turn2_clean_reply': '以上不是来自你的资料' not in sw2['messages'][-1].content,
    }

    return results


def run_real_llm_smoke_checks() -> dict:
    """可选真实大模型端到端冒烟测试：真实 LLM + 真实 LanceDB + 真实 BM25。"""
    from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
    from langgraph.checkpoint.memory import MemorySaver
    from web.views.friend.message.chat import graph as chat_graph_mod

    smoke = {}
    with patch.object(chat_graph_mod, 'get_checkpointer', return_value=MemorySaver()):
        app = chat_graph_mod.ChatGraph.create_app()

        # 1. 精确标识词 + 真实模型回答
        r_hit = app.invoke(
            {
                'messages': [
                    SystemMessage('你是一个严谨的知识库助手。'),
                    HumanMessage('声音复刻用的是什么模型？支持什么音频输出格式？'),
                ],
                'steps': 0,
                'friend_id': 1,
            },
            config={'configurable': {'thread_id': 'eval-live-hit'}},
        )
        hit_tools = [m for m in r_hit['messages'] if isinstance(m, ToolMessage)]
        smoke['live_kb_hit'] = {
            'tool_calls': len(hit_tools),
            'reply_preview': r_hit['messages'][-1].content[:160],
        }

        # 2. 域外未命中问题
        r_miss = app.invoke(
            {
                'messages': [
                    SystemMessage('你是一个严谨的知识库助手。'),
                    HumanMessage('AIFriends 私有化部署一年报价多少钱？'),
                ],
                'steps': 0,
                'friend_id': 1,
            },
            config={'configurable': {'thread_id': 'eval-live-miss'}},
        )
        miss_tools = [m for m in r_miss['messages'] if isinstance(m, ToolMessage)]
        smoke['live_kb_miss'] = {
            'tool_calls': len(miss_tools),
            'kb_retried': bool(r_miss.get('kb_retried')),
            'reply_preview': r_miss['messages'][-1].content[:160],
        }
    return smoke


def main():
    import lancedb
    from django.conf import settings
    from dotenv import load_dotenv
    from langchain_community.vectorstores import LanceDB
    from web.documents.utils.custom_embeddings import CustomEmbeddings
    from web.documents.utils.retriever import TABLE_NAME

    parser = argparse.ArgumentParser(description='AIFriends RAG 定量与闭环评测')
    parser.add_argument('--real-llm', action='store_true', help='额外调用真实对话模型跑通端到端冒烟验证')
    args = parser.parse_args()

    load_dotenv(Path(settings.BASE_DIR).parent / '.env')

    docs_dir = Path(settings.BASE_DIR) / 'web' / 'documents'
    dataset_path = docs_dir / 'eval_dataset.json'
    dataset = json.loads(dataset_path.read_text(encoding='utf-8'))

    db = lancedb.connect(str(docs_dir / 'lancedb_storage'))
    embeddings = CustomEmbeddings()
    vector_db = LanceDB(connection=db, embedding=embeddings, table_name=TABLE_NAME)

    mode_summary = evaluate_modes(dataset, vector_db, db)
    closed_loop = run_real_closed_loop_checks()

    report = {
        'modes': mode_summary,
        'closed_loop': closed_loop,
    }
    if args.real_llm:
        report['real_llm_smoke'] = run_real_llm_smoke_checks()
    report_path = docs_dir / 'eval_report.json'
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

    print('\n=== RAG 检索模式定量评测对比 ===')
    print(f'{"Mode":<10} {"Hit@3":<12} {"MRR@3":<8} {"RejectAcc":<12} {"Overall":<10} {"AvgMs":<8}')
    for mode in ('vector', 'bm25', 'hybrid'):
        m = mode_summary[mode]
        print(
            f'{mode:<10} '
            f'{m["hit_at_3"]:<5.3f} ({m["pos_hits"]:<5}) '
            f'{m["mrr_at_3"]:<8.3f} '
            f'{m["rejection_acc"]:<5.3f} ({m["neg_rejected"]:<4}) '
            f'{m["overall_acc"]:<10.3f} '
            f'{m["avg_latency_ms"]:<8.2f}'
        )
    print('\n距离分布 (vector/hybrid):')
    print('  正样本 L2 距离范围:', mode_summary['hybrid']['pos_distance_range'])
    print('  负样本 L2 距离范围:', mode_summary['hybrid']['neg_distance_range'])
    print('\n闭环验证结果:', json.dumps(closed_loop, ensure_ascii=False, indent=2))
    if args.real_llm:
        print('\n真实大模型端到端冒烟验证:', json.dumps(report['real_llm_smoke'], ensure_ascii=False, indent=2))


if __name__ == '__main__':
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    django.setup()
    main()
