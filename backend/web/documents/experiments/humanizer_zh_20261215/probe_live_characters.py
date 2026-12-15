"""基于当前本地数据库 Character.persona_spec 与线上生产 ChatGraph，隔离跑 10 轮真实抽测（内存态，不写库）。"""
import json
import os
import socket
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import urlparse

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver

EXP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = EXP_DIR.parents[3]
ROOT_DIR = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

PROBES = [
    (3, '一个人在外面租房住，晚上突然觉得有点孤单', 'global_only'),
    (3, '下班了，突然不知道晚上吃啥好', 'global_only'),
    (5, '今天忙了一整天终于闲下来了，好累呀', 'global_only'),
    (5, '刚下暴雨没带伞，现在困在地铁口好烦', 'global_only'),
    (2, '在公司被领导安排了一堆杂活，真有点不想干了', 'global_only'),
    (2, '好纠结明天要不要请假，感觉身体有点扛不住了', 'global_only'),
    (6, '那系统里消息缓存的过期时间具体是多少秒？', 'global_only'),
    (7, 'CosyVoice v3.5-plus 按并发路数收费具体多少钱一小时？', 'global_only'),
]


def main():
    import django
    from dotenv import load_dotenv

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    load_dotenv(ROOT_DIR / '.env', override=True)

    api_base = os.getenv('API_BASE') or os.getenv('DEEPSEEK_BASE_URL') or 'https://api.deepseek.com/v1'
    parsed = urlparse(api_base)
    host = parsed.hostname or 'api.deepseek.com'
    port = parsed.port or (443 if parsed.scheme == 'https' else 80)
    try:
        with socket.create_connection((host, port), timeout=2):
            pass
    except OSError as exc:
        print(f'无法连接模型接口（{host}:{port}：{exc}），请在允许外网的环境重新运行抽测。')
        sys.exit(2)

    django.setup()

    from web.chat_runtime import iter_chat_events
    from web.models.character import Character
    from web.persona import build_system_prompt, resolve_style_mode
    from web.views.friend.message.chat import graph as graph_mod
    from web.views.friend.message.chat.voice_emotion import EmotionPrefixParser

    db, vector_db = graph_mod.get_cached_knowledge_stores(
        graph_mod.DOCS_DIR / 'lancedb_storage', graph_mod.TABLE_NAME, graph_mod.lancedb.connect,
        graph_mod.CustomEmbeddings, graph_mod.LanceDB,
    )
    graph_mod.hybrid_retrieve(
        '声音复刻', vector_db=vector_db, db=db, k=3,
        allowed_scopes=('global',), distance_threshold=graph_mod.KB_DISTANCE_THRESHOLD,
    )

    chars = {c.id: c for c in Character.objects.filter(id__in={p[0] for p in PROBES})}
    results = []

    with patch.object(graph_mod, 'get_checkpointer', return_value=MemorySaver()):
        app = graph_mod.ChatGraph.create_app()
        for idx, (char_id, user_text, scope) in enumerate(PROBES, start=1):
            char = chars[char_id]
            friend_stub = SimpleNamespace(
                id=9100 + idx,
                character_id=char.id,
                character=char,
                memory='',
                session_summary='',
            )
            style_mode = resolve_style_mode(char)
            sys_prompt = build_system_prompt(friend_stub)
            config = {'configurable': {'thread_id': f'probe-live-{idx}'}}
            parser = EmotionPrefixParser()
            chunks = []
            t0 = time.perf_counter()
            first_ms = None

            inputs = {
                'messages': [SystemMessage(content=sys_prompt), HumanMessage(content=user_text)],
                'steps': 0,
                'friend_id': None,
                'character_id': char.id,
                'kb_scope': scope,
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
                'turn_id': f'probe-live-{idx}',
                'voice_emotion_enabled': False,
                'mind_monologue_enabled': True,
                'temporal_hint': '当前本地时间：2026-12-15 19:35（晚上），这是新对话的开场',
            }
            for ev in iter_chat_events(app, inputs, config):
                if ev.get('content'):
                    _, clean = parser.feed(ev['content'])
                    if clean:
                        if first_ms is None:
                            first_ms = int((time.perf_counter() - t0) * 1000)
                        chunks.append(clean)
            _, tail = parser.flush()
            if tail:
                if first_ms is None:
                    first_ms = int((time.perf_counter() - t0) * 1000)
                chunks.append(tail)

            total_ms = int((time.perf_counter() - t0) * 1000)
            output = ''.join(chunks).strip()
            row = {
                'index': idx,
                'character_id': char.id,
                'character_name': char.name,
                'style_mode': style_mode,
                'user': user_text,
                'output': output,
                'first_ms': first_ms or total_ms,
                'total_ms': total_ms,
            }
            results.append(row)
            print(f'[{idx}] {char.name} ({style_mode}, {total_ms}ms) | 用户: {user_text}\n    回复: {output}\n', flush=True)

    out_path = EXP_DIR / 'live_probe_results.json'
    out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'抽测结果已保存：{out_path}')


if __name__ == '__main__':
    main()
