"""生产服务启动预热：后台提前加载向量模型、安全库、知识库索引与对话图，消除重启后首轮卡顿。"""
from __future__ import annotations

import os
import sys
import threading
import time

_WARMUP_LOCK = threading.Lock()
_WARMUP_STARTED = False


def warmup_sync() -> float:
    """同步执行一次核心只读与编译预热，返回耗时毫秒数（单项失败不阻断其余项）。"""
    from django.db import connections
    import lancedb
    from langchain_community.vectorstores import LanceDB

    from web.documents.utils.custom_embeddings import CustomEmbeddings
    from web.documents.utils.publication import published_knowledge_snapshot
    from web.documents.utils.retriever import TABLE_NAME, _get_hot_vector_table, get_cached_knowledge_stores
    from web.documents.utils.scenarios import _get_http_client as get_scenario_http_client
    from web.memory_store import _get_memory_embedder
    from web.safety_store import query_safety_store
    from web.views.friend.message.chat.graph import DOCS_DIR, ChatGraph, build_langfuse_callbacks

    def _warmup_knowledge():
        published_knowledge_snapshot()
        db, _ = get_cached_knowledge_stores(
            DOCS_DIR / 'lancedb_storage',
            TABLE_NAME,
            lancedb.connect,
            CustomEmbeddings,
            LanceDB,
        )
        _get_hot_vector_table(db)

    t0 = time.perf_counter()
    steps = (
        ('chat_graph', lambda: ChatGraph.create_app()),
        ('langfuse', lambda: build_langfuse_callbacks()),
        ('embeddings', lambda: CustomEmbeddings().embed_query('预热')),
        ('safety_store', lambda: query_safety_store('你好')),
        ('memory_embedder', _get_memory_embedder),
        ('knowledge_and_hot_table', _warmup_knowledge),
        ('scenario_http', lambda: get_scenario_http_client()),
    )
    try:
        for name, fn in steps:
            try:
                fn()
            except Exception as exc:
                print(f'[warmup] {name} 预热跳过：{type(exc).__name__}')
    finally:
        connections.close_all()

    elapsed_ms = (time.perf_counter() - t0) * 1000
    print(f'[warmup] 后端模型与缓存预热完成（耗时 {elapsed_ms:.1f}ms）', flush=True)
    return elapsed_ms


def start_background_warmup() -> bool:
    """在生产 WSGI 服务启动后触发一次性后台守护线程预热（测试/CLI 命令自动跳过）。"""
    global _WARMUP_STARTED
    if 'test' in sys.argv or os.getenv('DISABLE_BACKEND_WARMUP') == '1':
        return False
    with _WARMUP_LOCK:
        if _WARMUP_STARTED:
            return False
        _WARMUP_STARTED = True
    threading.Thread(target=warmup_sync, name='aifriends-warmup', daemon=True).start()
    return True
