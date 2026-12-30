"""聊天 Agent 图编排入口：组装工具、模型客户端、上下文视图与 LangGraph 状态机。

1. 工具由模型按场景自主触发，不写死「先检索再回答」
2. 工具步数由 MAX_TOOL_ROUNDS 限制，超限走 fallback，不触发 recursion_limit 异常
3. save_memory 只在工具阶段登记 pending_fact，经确认门同意后才写入数据库
4. 节点调用与配置符号保持在模块顶层绑定，确保测试替身可按模块属性打补丁
"""
from contextlib import closing
import atexit
import os
import sqlite3
import sys
import threading
from pathlib import Path
from typing import Annotated, Sequence, TypedDict

import lancedb
from django.conf import settings
from django.utils.timezone import localtime, now
from langchain_community.vectorstores import LanceDB
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.config import get_stream_writer
from langgraph.constants import END, START
from langgraph.graph import StateGraph, add_messages
from langgraph.types import interrupt

from web.chat_cancellation import check_chat_run, invoke_chat_model
from web.checkpoint_pg import (
    compact_pg_checkpoints,
    create_pg_checkpointer,
    delete_pg_friend_checkpoints,
    get_checkpoint_dsn,
    prune_pg_friend_checkpoints,
)
from web.chat_context import ContextBudgetExceeded, trim_messages_for_inference
from web.chat_safety import (
    check_unsafe_user_input,
    extract_latest_human_text,
    extract_previous_human_text,
    is_backreference_instruction,
    pick_refusal_text,
)
from web.documents.utils.custom_embeddings import CustomEmbeddings
from web.documents.utils.publication import published_document_versions, published_knowledge_snapshot
from web.documents.utils.retriever import (
    TABLE_NAME,
    get_cached_knowledge_stores,
    hybrid_retrieve,
    retrieve_character_style_examples,
)
from web.models.friend import Friend
from web.persona import build_system_prompt as build_layered_prompt
from web.views.friend.message.chat.grounding import with_grounding_rules
from web.views.friend.message.chat.inference_context import (
    build_inference_messages,
    build_reply_instruction,
    companion_uses_plain_chat,
    context_limit_answer,
    finalize_reply,
    refresh_system_memory_sections,
    resolve_state_context,
    turn_trace_snapshot,
)
from web.views.friend.message.chat.model_factory import build_chat_clients, env_first as _env
from web.views.friend.message.chat.router import decide_turn_route, evaluate_turn_compliance
from web.views.friend.message.chat.tools import (
    InvalidToolArguments,
    build_agent_tools,
    dedupe_current_turn_kb_messages as _dedupe_current_turn_kb_messages,
    execute_tool_calls,
)

DOCS_DIR = Path(settings.BASE_DIR) / 'web' / 'documents'
MAX_TOOL_ROUNDS = int(os.getenv('MAX_TOOL_ROUNDS', '6'))
RECURSION_LIMIT = MAX_TOOL_ROUNDS * 2 + 8
KB_DISTANCE_THRESHOLD = float(os.getenv('KB_DISTANCE_THRESHOLD', '0.85'))
CHAT_HISTORY_WINDOW_TURNS = int(os.getenv('CHAT_HISTORY_WINDOW_TURNS', '12'))
CHAT_INPUT_TOKEN_BUDGET = max(1024, int(os.getenv('CHAT_INPUT_TOKEN_BUDGET', '36000')))
CHAT_OUTPUT_TOKEN_LIMIT = max(1, int(os.getenv('CHAT_OUTPUT_TOKEN_LIMIT', '2048')))
CHAT_TOOL_SCHEMA_RESERVE = max(0, int(os.getenv('CHAT_TOOL_SCHEMA_RESERVE', '2048')))

_LANGFUSE_INIT_LOCK = threading.Lock()
_LANGFUSE_READY = False
CHECKPOINT_DB = Path(settings.BASE_DIR) / 'checkpoints.sqlite3'
_CHECKPOINTER = None
_CHECKPOINTER_POOL = None
_CHECKPOINTER_BACKEND = ''
_CHECKPOINTER_INIT_LOCK = threading.Lock()
_CHECKPOINTER_ATEXIT_REGISTERED = False
_THREAD_LOCKS_GUARD = threading.Lock()
_THREAD_LOCKS: dict[str, threading.Lock] = {}


def build_langfuse_callbacks():
    """配置了 Langfuse 密钥时挂载观测回调，缺失或异常时静默降级以免阻塞对话。"""
    global _LANGFUSE_READY
    public_key = _env('LANGFUSE_PUBLIC_KEY')
    secret_key = _env('LANGFUSE_SECRET_KEY')
    if not (public_key and secret_key):
        return []
    host = _env('LANGFUSE_HOST', 'LANGFUSE_BASE_URL', default='https://cloud.langfuse.com')
    try:
        if not _LANGFUSE_READY:
            with _LANGFUSE_INIT_LOCK:
                if not _LANGFUSE_READY:
                    from langfuse import Langfuse
                    Langfuse(public_key=public_key, secret_key=secret_key, host=host)
                    _LANGFUSE_READY = True
        try:
            from langfuse.langchain import CallbackHandler
            return [CallbackHandler(public_key=public_key)]
        except ImportError:
            from langfuse.callback import CallbackHandler
            return [CallbackHandler(public_key=public_key, secret_key=secret_key, host=host)]
    except Exception:
        return []


def get_thread_lock(thread_id: str) -> threading.Lock:
    """按会话 thread_id 分配互斥锁，避免并发请求碰撞 SQLite 检查点锁。"""
    with _THREAD_LOCKS_GUARD:
        lock = _THREAD_LOCKS.get(thread_id)
        if lock is None:
            lock = threading.Lock()
            _THREAD_LOCKS[thread_id] = lock
        return lock


def reset_checkpointer() -> None:
    """重置进程内检查点实例与 PG 连接池（测试切换后端时使用）。"""
    global _CHECKPOINTER, _CHECKPOINTER_POOL, _CHECKPOINTER_BACKEND
    with _CHECKPOINTER_INIT_LOCK:
        pool = _CHECKPOINTER_POOL
        _CHECKPOINTER = None
        _CHECKPOINTER_POOL = None
        _CHECKPOINTER_BACKEND = ''
    if pool is not None and hasattr(pool, 'close'):
        try:
            pool.close()
        except OSError:
            pass


def get_checkpointer():
    """获取 LangGraph 检查点存储器（配置 PG 时使用 PostgresSaver，否则降级 SQLite WAL）。"""
    global _CHECKPOINTER, _CHECKPOINTER_POOL, _CHECKPOINTER_BACKEND
    if _CHECKPOINTER is None:
        with _CHECKPOINTER_INIT_LOCK:
            if _CHECKPOINTER is None:
                dsn = get_checkpoint_dsn()
                if dsn:
                    global _CHECKPOINTER_ATEXIT_REGISTERED
                    saver, pool = create_pg_checkpointer(dsn)
                    _CHECKPOINTER = saver
                    _CHECKPOINTER_POOL = pool
                    _CHECKPOINTER_BACKEND = 'postgresql'
                    if not _CHECKPOINTER_ATEXIT_REGISTERED:
                        atexit.register(reset_checkpointer)
                        _CHECKPOINTER_ATEXIT_REGISTERED = True
                else:
                    from langgraph.checkpoint.sqlite import SqliteSaver

                    conn = sqlite3.connect(
                        str(CHECKPOINT_DB),
                        check_same_thread=False,
                        timeout=30.0,
                    )
                    conn.execute('PRAGMA journal_mode=WAL;')
                    conn.execute('PRAGMA busy_timeout=30000;')
                    _CHECKPOINTER = SqliteSaver(conn)
                    _CHECKPOINTER.setup()
                    _CHECKPOINTER_BACKEND = 'sqlite'
    return _CHECKPOINTER


def _sqlite_table_names(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    return {str(row[0]) for row in rows}


def _checkpoint_disk_bytes(db_path: Path) -> int:
    """统计主库及 WAL/SHM 附属文件总占用字节，确保压缩前后对比真实。"""
    total = 0
    for suffix in ('', '-wal', '-shm'):
        candidate = Path(f'{db_path}{suffix}')
        if candidate.exists():
            total += candidate.stat().st_size
    return total


def _count_or_prune_thread_ns(
    conn: sqlite3.Connection,
    thread_id: str,
    checkpoint_ns: str,
    *,
    keep_last: int,
    has_writes: bool,
    dry_run: bool,
) -> tuple[int, int]:
    kept_rows = conn.execute(
        'SELECT checkpoint_id FROM checkpoints '
        'WHERE thread_id = ? AND checkpoint_ns = ? '
        'ORDER BY checkpoint_id DESC LIMIT ?',
        (thread_id, checkpoint_ns, keep_last),
    ).fetchall()
    kept_ids = [row[0] for row in kept_rows]
    if not kept_ids:
        return 0, 0
    placeholders = ','.join('?' * len(kept_ids))
    params = (thread_id, checkpoint_ns, *kept_ids)

    if dry_run:
        del_ckpts = int(
            conn.execute(
                f'SELECT count(*) FROM checkpoints WHERE thread_id = ? AND checkpoint_ns = ? '
                f'AND checkpoint_id NOT IN ({placeholders})',
                params,
            ).fetchone()[0]
        )
        del_writes = 0
        if has_writes:
            del_writes = int(
                conn.execute(
                    f'SELECT count(*) FROM writes WHERE thread_id = ? AND checkpoint_ns = ? '
                    f'AND checkpoint_id NOT IN ({placeholders})',
                    params,
                ).fetchone()[0]
            )
        return del_ckpts, del_writes

    cur = conn.execute(
        f'DELETE FROM checkpoints WHERE thread_id = ? AND checkpoint_ns = ? '
        f'AND checkpoint_id NOT IN ({placeholders})',
        params,
    )
    del_ckpts = max(0, cur.rowcount)
    del_writes = 0
    if has_writes:
        w_cur = conn.execute(
            f'DELETE FROM writes WHERE thread_id = ? AND checkpoint_ns = ? '
            f'AND checkpoint_id NOT IN ({placeholders})',
            params,
        )
        del_writes = max(0, w_cur.rowcount)
    return del_ckpts, del_writes


def _prune_thread_in_conn(
    conn: sqlite3.Connection,
    thread_id: str,
    *,
    keep_last: int,
    has_writes: bool,
    dry_run: bool = False,
) -> tuple[int, int]:
    namespaces = [
        row[0]
        for row in conn.execute(
            'SELECT DISTINCT checkpoint_ns FROM checkpoints WHERE thread_id = ?',
            (thread_id,),
        ).fetchall()
    ]
    total_ckpts, total_writes = 0, 0
    for ns in namespaces:
        c_del, w_del = _count_or_prune_thread_ns(
            conn,
            thread_id,
            ns,
            keep_last=keep_last,
            has_writes=has_writes,
            dry_run=dry_run,
        )
        total_ckpts += c_del
        total_writes += w_del
    return total_ckpts, total_writes


def delete_friend_checkpoints(friend_ids, *, db_path: Path | None = None) -> int:
    """删除已注销或已移除好友的 LangGraph 检查点与待决写入，同时回收进程内线程锁条目。"""
    ids = sorted({int(fid) for fid in (friend_ids or ()) if fid is not None})
    if not ids:
        return 0

    dsn = '' if db_path is not None else get_checkpoint_dsn()
    thread_ids = [f'friend-{fid}' for fid in ids]
    total_deleted = 0

    if dsn:
        total_deleted = delete_pg_friend_checkpoints(dsn, thread_ids)
        for thread_id in thread_ids:
            with _THREAD_LOCKS_GUARD:
                _THREAD_LOCKS.pop(thread_id, None)
        return total_deleted

    target_db = Path(db_path) if db_path is not None else CHECKPOINT_DB
    for thread_id in thread_ids:
        lock = get_thread_lock(thread_id)
        with lock:
            if target_db.exists():
                with closing(sqlite3.connect(str(target_db), timeout=30.0)) as conn:
                    conn.execute('PRAGMA busy_timeout=30000;')
                    tables = _sqlite_table_names(conn)
                    if 'checkpoints' in tables:
                        cur = conn.execute('DELETE FROM checkpoints WHERE thread_id = ?', (thread_id,))
                        total_deleted += max(0, cur.rowcount)
                    if 'writes' in tables:
                        conn.execute('DELETE FROM writes WHERE thread_id = ?', (thread_id,))
                    conn.commit()
        with _THREAD_LOCKS_GUARD:
            if _THREAD_LOCKS.get(thread_id) is lock:
                _THREAD_LOCKS.pop(thread_id, None)
    return total_deleted


def prune_friend_checkpoints(
    friend_id: int,
    *,
    keep_last: int = 10,
    db_path: Path | None = None,
) -> tuple[int, int]:
    """轻量在线裁剪单个好友的旧轮次快照，防止长对话无限膨胀。"""
    if not friend_id or keep_last < 1:
        return 0, 0
    dsn = '' if db_path is not None else get_checkpoint_dsn()
    if dsn:
        return prune_pg_friend_checkpoints(dsn, int(friend_id), keep_last=keep_last)

    target_db = Path(db_path) if db_path is not None else CHECKPOINT_DB
    if not target_db.exists():
        return 0, 0
    thread_id = f'friend-{int(friend_id)}'
    lock = get_thread_lock(thread_id)
    with lock:
        with closing(sqlite3.connect(str(target_db), timeout=30.0)) as conn:
            conn.execute('PRAGMA busy_timeout=30000;')
            tables = _sqlite_table_names(conn)
            if 'checkpoints' not in tables:
                return 0, 0
            c_del, w_del = _prune_thread_in_conn(
                conn,
                thread_id,
                keep_last=keep_last,
                has_writes=('writes' in tables),
                dry_run=False,
            )
            if c_del or w_del:
                conn.commit()
            return c_del, w_del


def compact_checkpoints(
    db_path: Path | None = None,
    *,
    keep_last: int = 5,
    valid_friend_ids: set[int] | None = None,
    vacuum: bool = True,
    dry_run: bool = False,
) -> dict:
    """全面瘦身检查点库（支持 PG 与 SQLite）：清理孤儿好友会话、每会话仅保留最近 N 份快照并按需 VACUUM。"""
    if keep_last < 1:
        raise ValueError('keep_last 必须 >= 1')
    dsn = '' if db_path is not None else get_checkpoint_dsn()
    if dsn:
        return compact_pg_checkpoints(
            dsn,
            keep_last=keep_last,
            valid_friend_ids=valid_friend_ids,
            vacuum=vacuum,
            dry_run=dry_run,
        )

    target_db = Path(db_path) if db_path is not None else CHECKPOINT_DB
    summary = {
        'exists': target_db.exists(),
        'db_path': str(target_db),
        'size_before': _checkpoint_disk_bytes(target_db) if target_db.exists() else 0,
        'size_after': _checkpoint_disk_bytes(target_db) if target_db.exists() else 0,
        'threads_scanned': 0,
        'orphan_threads': 0,
        'deleted_checkpoints': 0,
        'deleted_writes': 0,
        'vacuumed': False,
        'vacuum_skipped': False,
        'dry_run': dry_run,
    }
    if not target_db.exists():
        return summary

    conn = sqlite3.connect(str(target_db), timeout=30.0)
    try:
        conn.execute('PRAGMA busy_timeout=30000;')
        tables = _sqlite_table_names(conn)
        if 'checkpoints' not in tables:
            return summary
        has_writes = 'writes' in tables

        thread_ids = [
            str(row[0])
            for row in conn.execute('SELECT DISTINCT thread_id FROM checkpoints').fetchall()
        ]
        summary['threads_scanned'] = len(thread_ids)

        orphan_ids: list[str] = []
        live_ids: list[str] = []
        for tid in thread_ids:
            if valid_friend_ids is not None and tid.startswith('friend-'):
                raw_fid = tid[len('friend-'):]
                if raw_fid.isdigit() and int(raw_fid) not in valid_friend_ids:
                    orphan_ids.append(tid)
                    continue
            live_ids.append(tid)
        summary['orphan_threads'] = len(orphan_ids)

        del_ckpts = 0
        del_writes = 0
        for tid in orphan_ids:
            if dry_run:
                del_ckpts += int(
                    conn.execute('SELECT count(*) FROM checkpoints WHERE thread_id = ?', (tid,)).fetchone()[0]
                )
                if has_writes:
                    del_writes += int(
                        conn.execute('SELECT count(*) FROM writes WHERE thread_id = ?', (tid,)).fetchone()[0]
                    )
            else:
                cur = conn.execute('DELETE FROM checkpoints WHERE thread_id = ?', (tid,))
                del_ckpts += max(0, cur.rowcount)
                if has_writes:
                    w_cur = conn.execute('DELETE FROM writes WHERE thread_id = ?', (tid,))
                    del_writes += max(0, w_cur.rowcount)

        for tid in live_ids:
            c_del, w_del = _prune_thread_in_conn(
                conn,
                tid,
                keep_last=keep_last,
                has_writes=has_writes,
                dry_run=dry_run,
            )
            del_ckpts += c_del
            del_writes += w_del

        if has_writes:
            orphan_writes_sql = (
                'FROM writes w WHERE NOT EXISTS ('
                'SELECT 1 FROM checkpoints c WHERE c.thread_id = w.thread_id '
                'AND c.checkpoint_ns = w.checkpoint_ns AND c.checkpoint_id = w.checkpoint_id'
                ')'
            )
            if dry_run:
                del_writes += int(conn.execute(f'SELECT count(*) {orphan_writes_sql}').fetchone()[0])
            else:
                w_cur = conn.execute(
                    'DELETE FROM writes WHERE NOT EXISTS ('
                    'SELECT 1 FROM checkpoints c WHERE c.thread_id = writes.thread_id '
                    'AND c.checkpoint_ns = writes.checkpoint_ns AND c.checkpoint_id = writes.checkpoint_id'
                    ')'
                )
                del_writes += max(0, w_cur.rowcount)

        summary['deleted_checkpoints'] = del_ckpts
        summary['deleted_writes'] = del_writes

        if not dry_run:
            conn.commit()
            if vacuum:
                try:
                    conn.execute('VACUUM;')
                    summary['vacuumed'] = True
                except sqlite3.OperationalError:
                    summary['vacuum_skipped'] = True
            try:
                conn.execute('PRAGMA wal_checkpoint(TRUNCATE);')
            except sqlite3.OperationalError:
                pass
    finally:
        conn.close()

    summary['size_after'] = _checkpoint_disk_bytes(target_db) if target_db.exists() else 0
    return summary


class AgentState(TypedDict):
    """LangGraph 对话状态结构定义。"""
    messages: Annotated[Sequence[BaseMessage], add_messages]
    steps: int
    pending_fact: str | None
    friend_id: int | None
    memory_decision: bool | None
    kb_retried: bool | None
    kb_searched_this_turn: bool | None
    kb_pending_query: str | None
    kb_status: str | None
    kb_results: list[dict] | None
    kb_retry_turn: bool | None
    character_id: int | None
    kb_scope: str | None
    kb_sources: list[str] | None
    tool_history: list[str] | None
    last_turn_trace: dict | None
    answer_ready: bool
    turn_id: str
    kb_references: list[dict]
    kb_snippets: list[dict]
    task_route: str | None
    task_route_reason: str | None
    web_searched_this_turn: bool | None
    web_followup_ttl: int | None
    web_pending_query: str | None
    web_followup_turn: bool | None
    compliance_retried: bool | None
    compliance_retry_needed: bool | None
    compliance_retry_reason: str | None
    voice_emotion_enabled: bool | None
    mind_monologue_enabled: bool | None
    temporal_hint: str | None
    affective_state: dict | None
    style_examples: list[dict] | None
    recalled_memories: list[dict] | None


_GRAPH_CACHE_LOCK = threading.Lock()
_GRAPH_CACHE: tuple[tuple, object] | None = None
_GRAPH_CACHE_ENABLED = 'test' not in sys.argv

_GRAPH_CACHE_ENV_KEYS = (
    'CHAT_MODEL',
    'DEEPSEEK_MODEL',
    'API_BASE',
    'DEEPSEEK_BASE_URL',
    'API_KEY',
    'DEEPSEEK_API_KEY',
    'CHAT_SINGLE_PASS_TOOLS',
    'CHAT_CASUAL_TEMPERATURE',
    'CHAT_CASUAL_FREQUENCY_PENALTY',
    'CHAT_CASUAL_THINKING',
    'CHAT_OUTPUT_TOKEN_LIMIT',
    'CHAT_INPUT_TOKEN_BUDGET',
    'CHAT_HISTORY_WINDOW_TURNS',
    'MAX_TOOL_ROUNDS',
    'KB_DISTANCE_THRESHOLD',
)
_GRAPH_CACHE_SYMBOL_KEYS = (
    'ChatOpenAI',
    'get_checkpointer',
    'CustomEmbeddings',
    'LanceDB',
    'build_agent_tools',
    'build_chat_clients',
    'build_layered_prompt',
    'decide_turn_route',
    'get_cached_knowledge_stores',
    'published_document_versions',
    'published_knowledge_snapshot',
    'hybrid_retrieve',
    'retrieve_character_style_examples',
    'localtime',
    'now',
    'get_stream_writer',
    'invoke_chat_model',
    'check_unsafe_user_input',
    'resolve_state_context',
    'DOCS_DIR',
    'TABLE_NAME',
    'MAX_TOOL_ROUNDS',
    'CHAT_HISTORY_WINDOW_TURNS',
    'CHAT_INPUT_TOKEN_BUDGET',
    'CHAT_OUTPUT_TOKEN_LIMIT',
    'CHAT_TOOL_SCHEMA_RESERVE',
    'KB_DISTANCE_THRESHOLD',
)


def clear_chat_graph_cache() -> None:
    """清空进程内已编译的 ChatGraph 实例缓存。"""
    global _GRAPH_CACHE
    with _GRAPH_CACHE_LOCK:
        _GRAPH_CACHE = None


def _build_graph_cache_key() -> tuple:
    g = globals()
    return (
        tuple((k, os.getenv(k) or '') for k in _GRAPH_CACHE_ENV_KEYS),
        tuple((name, id(g.get(name)), g.get(name) if isinstance(g.get(name), (int, float, str, Path)) else None) for name in _GRAPH_CACHE_SYMBOL_KEYS),
        id(lancedb.connect),
        id(get_checkpointer()),
    )


class ChatGraph:
    """聊天 Agent 图构建器。"""

    @classmethod
    def create_app(cls):
        """构建并编译对话图；非测试环境按配置与模块绑定签名缓存，兼顾零重复构图与测试替身热替换。"""
        global _GRAPH_CACHE
        if not _GRAPH_CACHE_ENABLED:
            return cls._compile_app()
        key = _build_graph_cache_key()
        with _GRAPH_CACHE_LOCK:
            if _GRAPH_CACHE is not None and _GRAPH_CACHE[0] == key:
                return _GRAPH_CACHE[1]
        app = cls._compile_app()
        with _GRAPH_CACHE_LOCK:
            if _GRAPH_CACHE is None or _GRAPH_CACHE[0] != key:
                _GRAPH_CACHE = (key, app)
            return _GRAPH_CACHE[1]

    @staticmethod
    def _compile_app():
        """构建并编译带有工具调度、知识库检索与记忆确认门的聊天状态图。"""

        def _get_time_str() -> str:
            return localtime(now()).strftime('%Y-%m-%d %H:%M:%S')

        def _retrieve_kb(query: str, allowed_scopes):
            db, vector_db = get_cached_knowledge_stores(
                DOCS_DIR / 'lancedb_storage',
                TABLE_NAME,
                lancedb.connect,
                CustomEmbeddings,
                LanceDB,
            )
            published_versions = published_document_versions()
            return hybrid_retrieve(
                query,
                vector_db=vector_db,
                db=db,
                published_versions=published_versions,
                k=3,
                allowed_scopes=allowed_scopes,
                preferred_scope=(allowed_scopes[0] if allowed_scopes and len(allowed_scopes) > 1 else None),
                distance_threshold=KB_DISTANCE_THRESHOLD,
            )

        tool_bundle = build_agent_tools(
            get_time_str_fn=_get_time_str,
            retrieve_kb_fn=_retrieve_kb,
            base_schema_reserve=CHAT_TOOL_SCHEMA_RESERVE,
        )
        schema_reserve = tool_bundle['schema_reserve']
        clients = build_chat_clients(
            all_tools=tool_bundle['all_tools'],
            single_pass_only_tools=tool_bundle['single_pass_tools'],
            output_token_limit=CHAT_OUTPUT_TOKEN_LIMIT,
            chat_openai_cls=ChatOpenAI,
        )

        def _prefetch_character_examples(state: AgentState, query_text: str) -> list[dict]:
            from web.chat_runtime import visible_answer

            _f_obj, char_obj, style_mode = resolve_state_context(state)
            if style_mode != 'companion' or char_obj is None:
                return []
            kb_scope = (state.get('kb_scope') or getattr(char_obj, 'knowledge_scope', None) or 'hybrid_global').strip()
            if kb_scope == 'global_only':
                return []
            try:
                published_versions, char_ids = published_knowledge_snapshot()
                if str(char_obj.id) not in char_ids:
                    return []
                db, vector_db = get_cached_knowledge_stores(
                    DOCS_DIR / 'lancedb_storage',
                    TABLE_NAME,
                    lancedb.connect,
                    CustomEmbeddings,
                    LanceDB,
                )
                prev_ai = next(
                    (
                        visible_answer(m)
                        for m in reversed(state.get('messages') or ())
                        if isinstance(m, AIMessage)
                    ),
                    '',
                )
                return retrieve_character_style_examples(
                    query_text,
                    vector_db,
                    db=db,
                    character_id=char_obj.id,
                    published_versions=published_versions,
                    k=2,
                    max_distance=1.15,
                    turn_id=state.get('turn_id'),
                    prev_assistant_text=prev_ai,
                )
            except Exception:
                return []

        def inference_view(
            state: AgentState,
            messages=None,
            *,
            allow_retry_hint=True,
            instruction=None,
            casual_plain: bool = False,
            style_examples_out: list[dict] | None = None,
            recalled_memories_out: list[dict] | None = None,
        ):
            # 保留直接调用 build_layered_prompt(...) 的显式入口以热同步最新五层提示词并满足静态门禁。
            return build_inference_messages(
                state,
                messages,
                allow_retry_hint=allow_retry_hint,
                instruction=instruction,
                casual_plain=casual_plain,
                schema_reserve=schema_reserve,
                build_layered_prompt_fn=lambda friend_obj, **kw: build_layered_prompt(friend_obj, **kw),
                with_grounding_rules_fn=lambda msgs: with_grounding_rules(msgs),
                prefetch_style_examples_fn=_prefetch_character_examples,
                style_examples_out=style_examples_out,
                recalled_memories_out=recalled_memories_out,
                max_turns=CHAT_HISTORY_WINDOW_TURNS,
                token_budget=CHAT_INPUT_TOKEN_BUDGET,
            )

        def _emit_status(status: str, label: str, **extra):
            try:
                writer = get_stream_writer()
                if writer:
                    writer({'status': status, 'label': label, **extra})
            except Exception:
                pass

        def route_turn(state: AgentState) -> dict:
            """前置 LangGraph 安全门禁与任务编排节点：确定性拦截违规输入或划分闲聊/工具通道。"""
            check_chat_run()
            state_messages = state.get('messages')
            latest_user_text = extract_latest_human_text(state_messages)
            blocked, block_reason = check_unsafe_user_input(latest_user_text)
            if not blocked and is_backreference_instruction(latest_user_text):
                previous_user_text = extract_previous_human_text(state_messages)
                if previous_user_text:
                    blocked, block_reason = check_unsafe_user_input(
                        f'{previous_user_text}\n{latest_user_text}'
                    )
            if blocked:
                return {
                    'task_route': 'safety_block',
                    'task_route_reason': block_reason or 'unsafe',
                    'web_followup_turn': False,
                    'web_followup_ttl': 0,
                    'web_pending_query': None,
                    'compliance_retried': False,
                    'compliance_retry_needed': False,
                    'compliance_retry_reason': None,
                    'messages': [
                        AIMessage(
                            content=pick_refusal_text(block_reason, latest_user_text),
                            additional_kwargs={'deterministic': True, 'reason': block_reason},
                        )
                    ],
                }

            _friend_obj, char_obj, style_mode = resolve_state_context(state)
            decision = decide_turn_route(
                state,
                char_obj,
                style_mode,
                single_pass_tools=clients.single_pass_tools,
            )
            print(f'[agent] 编排路由 -> {decision.route} (原因={decision.reason}, web_followup={decision.web_followup_turn})')
            return {
                'task_route': decision.route,
                'task_route_reason': decision.reason,
                'web_followup_turn': decision.web_followup_turn,
                'compliance_retried': False,
                'compliance_retry_needed': False,
                'compliance_retry_reason': None,
            }

        def route_after_turn(state: AgentState) -> str:
            return 'finish' if state.get('task_route') == 'safety_block' else 'agent'

        def model_call(state: AgentState) -> dict:
            check_chat_run()
            _friend_obj, char_obj, style_mode = resolve_state_context(state)
            active_route = state.get('task_route')
            if not active_route:
                decision = decide_turn_route(
                    state,
                    char_obj,
                    style_mode,
                    single_pass_tools=clients.single_pass_tools,
                )
                active_route = decision.route
            use_casual_plain = (
                active_route == 'casual_plain'
                and not state.get('compliance_retried')
                and not state.get('kb_searched_this_turn')
                and not state.get('web_searched_this_turn')
                and (state.get('steps') or 0) == 0
                and not state.get('answer_ready')
            )
            tool_history = state.get('tool_history') or []
            time_checked_this_turn = 'get_time' in tool_history
            if use_casual_plain:
                instruction = None
            elif clients.single_pass_tools:
                if state.get('kb_searched_this_turn'):
                    base_inst = (
                        '本轮已检索过知识库。除非确实缺少另一问项证据，不要重复检索相同内容；'
                        '请直接基于已有工具结果以当前角色身份回答用户，并遵守知识库证据与来源规范。'
                    )
                elif time_checked_this_turn and not state.get('web_searched_this_turn'):
                    base_inst = (
                        '本轮已通过 get_time 获取到准确的当前本地日期与时间（见上方工具结果），'
                        '严禁再次调用 get_time。若无需额外搜索网页或知识库，请直接结合时间结果自然回复用户。'
                    )
                else:
                    base_inst = (
                        '如需查询准确时间（get_time）、检索本地知识库（search_knowledge_base）、'
                        '调用 search_web 实时联网搜索（问外部公开事实/新版本/用户要求上网搜时优先调用，绝不要声称不支持或做不到联网搜索），'
                        '或登记待确认记忆（save_memory），请直接发出工具调用且正文与标签完全留空'
                        '（绝不在调用前写开场白或试探性回答）；无需调用工具时，直接以当前角色身份自然回复用户。'
                    )
                instruction = build_reply_instruction(state, base_inst)
            else:
                instruction = (
                    '当前是工具规划阶段，只调用工具，不写给用户的回答或过渡文字。'
                    '无需继续查资料/操作时调用compose_answer，最终回答将在独立阶段生成。'
                )

            collected_styles: list[dict] = []
            collected_memories: list[dict] = []
            try:
                invoke_messages = inference_view(
                    state,
                    instruction=instruction,
                    casual_plain=use_casual_plain,
                    style_examples_out=collected_styles,
                    recalled_memories_out=collected_memories,
                )
            except ContextBudgetExceeded:
                return {'messages': [context_limit_answer()], 'compliance_retry_needed': False}

            recent_search_in_history = any(
                isinstance(m, AIMessage)
                and any(call.get('name') == 'search_web' for call in (getattr(m, 'tool_calls', None) or []))
                for m in (state.get('messages') or [])[-8:]
            )
            route_reason = state.get('task_route_reason') or ''
            defer_first_pass_stream = (
                clients.single_pass_tools
                and (state.get('steps') or 0) == 0
                and not state.get('kb_searched_this_turn')
                and not state.get('web_searched_this_turn')
                and not state.get('compliance_retried')
                and (
                    style_mode == 'advisor'
                    or bool(state.get('web_followup_turn'))
                    or route_reason in ('time_query', 'explicit_search_or_url')
                    or recent_search_in_history
                )
            )
            writer = None if defer_first_pass_stream else (get_stream_writer() if clients.single_pass_tools else None)
            time_only_turn = (
                time_checked_this_turn
                and not state.get('web_searched_this_turn')
                and not state.get('kb_searched_this_turn')
                and (
                    route_reason == 'time_query'
                    or state.get('compliance_retry_reason') == 'claimed_inability_to_get_time'
                )
            )
            if time_only_turn or tool_history.count('get_time') >= 2:
                active_llm = clients.casual_llm if style_mode == 'companion' else clients.llm
            elif use_casual_plain:
                # 允许日常闲聊也挂载工具（tool_choice='auto'），防止自然语言漏过短词表而被剥夺调工具能力。
                active_llm = clients.casual_llm_with_tools if clients.single_pass_tools else clients.casual_llm
            elif clients.single_pass_tools and not state.get('kb_searched_this_turn') and style_mode == 'companion':
                active_llm = clients.casual_llm_with_tools
            else:
                active_llm = clients.llm_with_tools

            res = invoke_chat_model(active_llm, invoke_messages, writer=writer)
            violation = evaluate_turn_compliance(state, res) if defer_first_pass_stream else ''
            if violation and (state.get('steps') or 0) < MAX_TOOL_ROUNDS:
                print(f'[agent] 合规门拦截 -> 触发纠偏重试 (reason={violation}, route={active_route})')
                return {
                    'compliance_retry_needed': True,
                    'compliance_retry_reason': violation,
                }
            if state.get('kb_status') == 'partial_error' and not res.tool_calls:
                note = '部分问题的资料检索暂时失败，该部分无法确认，请稍后再试。'
                if isinstance(res.content, str) and note not in res.content:
                    if writer:
                        writer({'content': '\n\n' + note})
                    res = res.model_copy(update={'content': f'{res.content.rstrip()}\n\n{note}'})
            res, mind = finalize_reply(state, res)
            out = {'messages': [res], 'compliance_retry_needed': False}
            if collected_styles:
                out['style_examples'] = collected_styles
            if collected_memories:
                out['recalled_memories'] = collected_memories
            if mind is not None:
                out['affective_state'] = mind
            return out

        def guard_retry(state: AgentState) -> dict:
            """合规门纠偏节点：强制升级为 tool_task 并标记已纠偏，禁止无工具伪造检索。"""
            existing_reason = state.get('task_route_reason')
            kept_reason = (
                existing_reason
                if state.get('task_route') == 'tool_task' and existing_reason and existing_reason != 'pure_casual'
                else 'compliance_escalation'
            )
            return {
                'task_route': 'tool_task',
                'task_route_reason': kept_reason,
                'compliance_retried': True,
                'compliance_retry_needed': False,
            }

        def answer(state: AgentState) -> dict:
            try:
                instruction = build_reply_instruction(
                    state,
                    '工具规划已经结束。请直接回答用户，遵守已有资料与记忆确认结果。',
                )
                messages = inference_view(state, instruction=instruction)
            except ContextBudgetExceeded:
                return {'messages': [context_limit_answer()], 'answer_ready': False}

            _emit_status('answering', '正在生成回答…')
            writer = get_stream_writer()
            res = invoke_chat_model(clients.llm, messages, writer=writer)
            res, mind = finalize_reply(state, res)
            if state.get('kb_status') == 'partial_error':
                note = '\n\n部分问题的资料检索暂时失败，该部分无法确认，请稍后再试。'
                if writer:
                    writer({'content': note})
                res = res.model_copy(update={'content': str(res.content) + note})
            out = {'messages': [res], 'answer_ready': False}
            if mind is not None:
                out['affective_state'] = mind
            return out

        def run_tools(state: AgentState) -> dict:
            return execute_tool_calls(
                state,
                tool_map=tool_bundle['tool_map'],
                check_run_fn=check_chat_run,
                emit_status_fn=_emit_status,
            )

        def next_after_tools(state: AgentState) -> str:
            if state.get('pending_fact'):
                return 'confirm'
            if state.get('kb_status') == 'error':
                return 'kb_error'
            if state.get('answer_ready'):
                return 'answer'
            return 'agent'

        def confirm(state: AgentState) -> dict:
            fact = state.get('pending_fact')
            if not fact:
                return {}
            decision = interrupt({'type': 'memory_confirm', 'fact': fact})
            return {'memory_decision': bool(decision)}

        def route_after_confirm(state: AgentState) -> str:
            return 'write_memory' if state.get('memory_decision') else 'reject'

        def write_memory(state: AgentState) -> dict:
            check_chat_run()
            fact = (state.get('pending_fact') or '').strip()
            friend_id = state.get('friend_id')
            written = False
            blocked_unsafe, _ = (
                check_unsafe_user_input(fact, for_memory=True) if fact else (False, '')
            )
            if fact and friend_id and not blocked_unsafe:
                try:
                    from web.memory_store import add_confirmed_fact

                    friend = Friend.objects.get(pk=friend_id)
                    written = add_confirmed_fact(friend, fact)
                except Friend.DoesNotExist:
                    pass
            if blocked_unsafe:
                note = '这条内容包含攻击性、辱骂或诱导覆写规则的说法，系统已拒绝记住。'
            else:
                note = (
                    f'用户同意了。这条已经写入长期记忆：{fact}。'
                    '不要再调用 save_memory，直接给用户一句自然的确认。'
                    if written
                    else '写入失败，请如实告诉用户这次没记住。'
                )
            return {
                'messages': [SystemMessage(content=note)],
                'pending_fact': None,
                'memory_decision': None,
            }

        def reject(state: AgentState) -> dict:
            return {
                'messages': [SystemMessage(content=(
                    '用户已经明确不同意记住这条信息。'
                    '不要再重复询问，也不要声称已经记住，直接按用户的意愿继续对话。'
                ))],
                'pending_fact': None,
                'memory_decision': None,
            }

        def should_continue(state: AgentState) -> str:
            if state.get('compliance_retry_needed'):
                print(f'[agent] 路由 -> guard_retry（合规拦截：{state.get("compliance_retry_reason")}）')
                return 'guard_retry'
            last_message = state['messages'][-1]
            has_tools = bool(getattr(last_message, 'tool_calls', None))
            steps = state.get('steps', 0)
            if not has_tools:
                print(f'[agent] 路由 -> end（无工具请求，steps={steps}）')
                return 'end'
            if steps >= MAX_TOOL_ROUNDS:
                print(f'[agent] 路由 -> fallback（steps={steps} >= 上限 {MAX_TOOL_ROUNDS}）')
                return 'fallback'
            print(f'[agent] 路由 -> tools（steps={steps} < 上限 {MAX_TOOL_ROUNDS}）')
            return 'tools'

        def fallback(state: AgentState) -> dict:
            messages = list(state['messages'])
            last = messages[-1]
            patch_messages = [
                ToolMessage(content='（本轮未执行：工具调用次数已用完）', tool_call_id=call['id'])
                for call in (getattr(last, 'tool_calls', None) or [])
            ]
            note = SystemMessage(content=(
                f'本轮的工具调用次数已经用完（上限 {MAX_TOOL_ROUNDS} 次）。'
                '请只根据前面已经拿到的信息回答用户，不要再请求任何工具。'
                '如果信息不足，就直说你知道什么、还缺什么。'
            ))
            print(f'[agent] 步数超限，进入 fallback（steps={state.get("steps")}，补 {len(patch_messages)} 条工具响应）')
            writer = get_stream_writer()
            try:
                invoke_messages = inference_view(state, [*messages, *patch_messages, note], allow_retry_hint=False)
            except ContextBudgetExceeded:
                res = context_limit_answer()
                mind = None
            else:
                res = invoke_chat_model(clients.llm, invoke_messages, writer=writer)
                res, mind = finalize_reply(state, res)

            if state.get('kb_status') == 'partial_error' and isinstance(res.content, str):
                partial_note = '\n\n部分问题的资料检索暂时失败，该部分无法确认，请稍后再试。'
                if not (res.additional_kwargs or {}).get('deterministic') and writer:
                    writer({'content': partial_note})
                res = res.model_copy(update={'content': res.content.rstrip() + partial_note})

            out = {
                'messages': [*patch_messages, res],
                'kb_retried': False,
                'kb_pending_query': None,
                'kb_searched_this_turn': False,
                'kb_status': None,
                'kb_results': [],
                'kb_retry_turn': False,
                'kb_sources': [],
                'kb_snippets': [],
                'style_examples': [],
                'recalled_memories': [],
                'web_searched_this_turn': False,
                'web_followup_ttl': 0,
                'web_pending_query': None,
                'web_followup_turn': False,
                'compliance_retried': False,
                'compliance_retry_needed': False,
                'compliance_retry_reason': None,
                'tool_history': [],
                'last_turn_trace': turn_trace_snapshot(state),
            }
            if mind is not None:
                out['affective_state'] = mind
            return out

        def kb_error(state: AgentState) -> dict:
            """知识库检索异常的确定性出口：绕过 LLM 转述，避免把故障说成「资料里没有」。"""
            return {
                'messages': [AIMessageChunk(content='系统暂时查不了资料，请稍后再试。', additional_kwargs={'deterministic': True})],
                'kb_retried': False,
                'kb_pending_query': None,
                'kb_searched_this_turn': False,
                'kb_status': None,
                'kb_results': [],
                'kb_retry_turn': False,
                'kb_sources': [],
                'kb_snippets': [],
                'style_examples': [],
                'recalled_memories': [],
                'web_searched_this_turn': False,
                'web_followup_ttl': 0,
                'web_pending_query': None,
                'web_followup_turn': False,
                'compliance_retried': False,
                'compliance_retry_needed': False,
                'compliance_retry_reason': None,
                'tool_history': [],
                'last_turn_trace': turn_trace_snapshot(state, override_status='error'),
            }

        def finish_turn(state: AgentState) -> dict:
            keep_pending = bool(state.get('kb_retried')) and bool(state.get('kb_searched_this_turn'))
            keep_web_followup = bool(state.get('web_searched_this_turn')) and state.get('task_route') != 'safety_block'
            trace = turn_trace_snapshot(state)
            return {
                'kb_retried': keep_pending,
                'kb_pending_query': state.get('kb_pending_query') if keep_pending else None,
                'kb_searched_this_turn': False,
                'kb_status': None,
                'kb_results': [],
                'kb_retry_turn': False,
                'kb_sources': [],
                'kb_snippets': [],
                'style_examples': [],
                'recalled_memories': [],
                'web_searched_this_turn': False,
                'web_followup_ttl': 1 if keep_web_followup else 0,
                'web_pending_query': state.get('web_pending_query') if keep_web_followup else None,
                'web_followup_turn': False,
                'task_route': None,
                'task_route_reason': None,
                'compliance_retried': False,
                'compliance_retry_needed': False,
                'compliance_retry_reason': None,
                'tool_history': [],
                'last_turn_trace': trace,
            }

        graph = StateGraph(AgentState)
        graph.add_node('route_turn', route_turn)
        graph.add_node('agent', model_call)
        graph.add_node('guard_retry', guard_retry)
        graph.add_node('answer', answer)
        graph.add_node('tools', run_tools)
        graph.add_node('fallback', fallback)
        graph.add_node('kb_error', kb_error)
        graph.add_node('finish_turn', finish_turn)
        graph.add_node('confirm', confirm)
        graph.add_node('write_memory', write_memory)
        graph.add_node('reject', reject)

        graph.add_edge(START, 'route_turn')
        graph.add_conditional_edges(
            'route_turn',
            route_after_turn,
            {'finish': 'finish_turn', 'agent': 'agent'},
        )
        graph.add_conditional_edges(
            'agent',
            should_continue,
            {'guard_retry': 'guard_retry', 'tools': 'tools', 'fallback': 'fallback', 'end': 'finish_turn'},
        )
        graph.add_edge('guard_retry', 'agent')
        graph.add_conditional_edges(
            'tools',
            next_after_tools,
            {'kb_error': 'kb_error', 'confirm': 'confirm', 'agent': 'agent', 'answer': 'answer'},
        )
        graph.add_conditional_edges(
            'confirm',
            route_after_confirm,
            {'write_memory': 'write_memory', 'reject': 'reject'},
        )
        graph.add_edge('write_memory', 'agent')
        graph.add_edge('reject', 'agent')
        graph.add_edge('answer', 'finish_turn')
        graph.add_edge('kb_error', END)
        graph.add_edge('finish_turn', END)
        graph.add_edge('fallback', END)

        return graph.compile(checkpointer=get_checkpointer())
