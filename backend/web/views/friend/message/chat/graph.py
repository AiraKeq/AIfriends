"""聊天 Agent 图。

和教程版的区别（也是这一轮改造的重点）：

1. 工具由模型选，不是代码里写死「先检索再回答」
2. 步数有上限，超了走 fallback 收尾，不许再调工具
3. 工具调用记进 state，供后续可观测与评测使用
4. save_memory 只登记、不写库 —— 写库放在第三批的确认门之后

关于 steps：
    它只统计「本轮」的工具轮数。checkpointer 会把整段状态按 conversation_id
    存下来，如果不按轮清零，用户第二句话进来时 steps 还是满的，直接掉进 fallback。
    清零的责任在调用方（chat.py 构造 inputs 时写 steps: 0）；
    Command(resume=...) 恢复时不要重置，否则确认门之后步数被清掉。
"""
import contextvars
import json
import os
import re
import threading
import time
from pathlib import Path
from typing import Annotated, Sequence, TypedDict

import lancedb
from django.conf import settings
from django.utils.timezone import localtime, now
from langchain_community.vectorstores import LanceDB
from langchain_core.messages import AIMessage, AIMessageChunk, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from pydantic import ValidationError
from langchain_openai import ChatOpenAI
from langgraph.constants import START, END
from langgraph.graph import add_messages, StateGraph
from langgraph.types import interrupt
from langgraph.config import get_stream_writer

from web.documents.utils.custom_embeddings import CustomEmbeddings
from web.documents.utils.retriever import TABLE_NAME, get_cached_knowledge_stores, hybrid_retrieve
from web.documents.utils.publication import published_document_versions, serialize_knowledge_write
from web.models.friend import Friend
from web.persona import (
    build_companion_priming_pairs,
    build_system_prompt as build_layered_prompt,
    normalize_persona_spec,
    prompt_layers_version,
    resolve_style_mode,
)
from web.views.friend.message.chat.grounding import KB_GROUNDING_RULES, KB_HIT_INSTRUCTION, with_grounding_rules
from web.views.friend.message.chat.voice_emotion import (
    MIND_MONOLOGUE_PROMPT_INSTRUCTION,
    VOICE_EMOTION_PROMPT_INSTRUCTION,
    strip_mind_prefix,
)
from web.chat_runtime import provider_request_options, visible_answer
from web.chat_context import ContextBudgetExceeded, trim_messages_for_inference
from web.chat_cancellation import check_chat_run, invoke_chat_model


def _single_pass_tools_enabled(base_url: str) -> bool:
    raw = (os.getenv('CHAT_SINGLE_PASS_TOOLS') or '').strip().lower()
    if raw in ('0', 'false', 'no', 'off'):
        return False
    if raw in ('1', 'true', 'yes', 'on'):
        return True
    return '11434' not in (base_url or '')


def _dedupe_current_turn_kb_messages(messages: list[BaseMessage]) -> list[BaseMessage]:
    """同轮多次检索知识库时去重已返回过的片段，避免重复证据把推理上下文撑爆。"""
    last_human = max((i for i, m in enumerate(messages) if isinstance(m, HumanMessage)), default=-1)
    if last_human < 0:
        return messages
    turn_msgs = messages[last_human + 1:]
    calls = {
        call['id']: call.get('name')
        for m in turn_msgs if isinstance(m, AIMessage)
        for call in (m.tool_calls or [])
    }
    kb_indices = [
        last_human + 1 + idx
        for idx, m in enumerate(turn_msgs)
        if isinstance(m, ToolMessage) and (calls.get(m.tool_call_id) or m.name) == 'search_knowledge_base'
    ]
    if len(kb_indices) <= 1:
        return messages

    result = list(messages)
    seen_passages: set[tuple[str, str, str]] = set()
    for idx in kb_indices:
        msg = result[idx]
        try:
            payload = json.loads(msg.content)
        except (TypeError, ValueError):
            continue
        if not isinstance(payload, dict) or payload.get('status') != 'hit':
            continue
        passages = payload.get('passages') or []
        unique = []
        for p in passages:
            if not isinstance(p, dict):
                continue
            key = (str(p.get('source') or ''), str(p.get('section') or ''), str(p.get('content') or ''))
            if key in seen_passages:
                continue
            seen_passages.add(key)
            unique.append(p)
        if len(unique) < len(passages):
            patched = {**payload, 'passages': unique, 'deduplicated': True}
            if not unique:
                patched['note'] = '该次检索片段均已在同轮前次检索中出现，请直接参考前次片段。'
            result[idx] = msg.model_copy(update={'content': json.dumps(patched, ensure_ascii=False)})
    return result

# 知识库落在 backend/web/documents/ 下，用绝对路径免得 cwd 一变就找不到
DOCS_DIR = Path(settings.BASE_DIR) / 'web' / 'documents'

# 一轮对话里最多允许几轮工具调用。
# 做成环境变量是为了能验证 fallback：把它设成 1，问一个必须查两次才能答的问题。
MAX_TOOL_ROUNDS = int(os.getenv('MAX_TOOL_ROUNDS', '6'))

# 兜底用的 recursion_limit：比 MAX_TOOL_ROUNDS 大一些就够。
# 它是「图自身别跑飞」的保险丝，不能拿来代替 fallback ——
# 撞上 recursion_limit 是抛异常，撞上 fallback 是正常收尾。
RECURSION_LIMIT = MAX_TOOL_ROUNDS * 2 + 8

# 知识库向量检索距离阈值（L2：多文档混合检索评测后校准为 0.85，配合 BM25 补强精确词召回）。
# 换 embedding 模型或换知识库要重新校准，所以做成环境变量。
KB_DISTANCE_THRESHOLD = float(os.getenv('KB_DISTANCE_THRESHOLD', '0.85'))

# 推理视图保留的最近完整对话轮次（按 HumanMessage 划分轮次，绝不拆散 tool_calls 与 ToolMessage）
CHAT_HISTORY_WINDOW_TURNS = int(os.getenv('CHAT_HISTORY_WINDOW_TURNS', '12'))
CHAT_INPUT_TOKEN_BUDGET = max(1024, int(os.getenv('CHAT_INPUT_TOKEN_BUDGET', '24000')))
CHAT_OUTPUT_TOKEN_LIMIT = max(1, int(os.getenv('CHAT_OUTPUT_TOKEN_LIMIT', '2048')))
CHAT_TOOL_SCHEMA_RESERVE = max(0, int(os.getenv('CHAT_TOOL_SCHEMA_RESERVE', '2048')))


class InvalidToolArguments(ValueError):
    pass


_MEMORY_SECTION_RE = re.compile(
    r'\n【(?:长期记忆|用户授权记忆（已确认事实）)】\n.*?(?=\n【|\Z)',
    re.DOTALL,
)
_SUMMARY_SECTION_RE = re.compile(
    r'\n【近期对话摘要】\n.*?(?=\n【|\Z)',
    re.DOTALL,
)


def refresh_system_memory_sections(
    system_content: str,
    memory_text: str | None,
    summary_text: str | None,
) -> str:
    """在推理视图中动态注入最新『用户授权事实』与『近期对话摘要』，不修改存档首条 SystemMessage。"""
    mem_val = (memory_text or '').strip() or '暂无'
    sum_val = (summary_text or '').strip() or '暂无'
    mem_block = f'\n【用户授权记忆（已确认事实）】\n{mem_val}'
    sum_block = f'\n【近期对话摘要】\n{sum_val}'

    updated = system_content or ''
    if _MEMORY_SECTION_RE.search(updated):
        updated = _MEMORY_SECTION_RE.sub(mem_block, updated, count=1)
    else:
        updated = f'{updated.rstrip()}{mem_block}'

    if _SUMMARY_SECTION_RE.search(updated):
        updated = _SUMMARY_SECTION_RE.sub(sum_block, updated, count=1)
    else:
        updated = f'{updated.rstrip()}{sum_block}'

    return updated


def _env(*names, default=''):
    """按顺序找环境变量，找到第一个非空的就用。

    教程里写的是 API_KEY / API_BASE / CHAT_MODEL，
    而项目 .env 里同时留了 DEEPSEEK_* 一套，这里两套都认。
    """
    for name in names:
        value = (os.getenv(name) or '').strip()
        if value:
            return value
    return default


_KB_ALLOWED_SCOPES: contextvars.ContextVar[tuple[str, ...] | None] = contextvars.ContextVar(
    'kb_allowed_scopes',
    default=None,
)
_LANGFUSE_INIT_LOCK = threading.Lock()
_LANGFUSE_READY = False


def build_langfuse_callbacks():
    """有 key 就挂 Langfuse（兼容 langfuse v3/v5 与 v2），没 key 或装不上就返回空列表。

    ★ 绝不能因为观测把对话搞挂 ★
      没装包、key 失效、网络抖动，都只该让「看不到 trace」，
      而不是让用户发不出消息。
    """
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
            return [CallbackHandler(
                public_key=public_key,
                secret_key=secret_key,
                host=host,
            )]
    except Exception:
        return []


# ─────────────────────────────────────────────────────────────────────────────
# Checkpointer：让「同一条对话断了能续」
# ─────────────────────────────────────────────────────────────────────────────

CHECKPOINT_DB = Path(settings.BASE_DIR) / 'checkpoints.sqlite3'
_CHECKPOINTER = None
_CHECKPOINTER_INIT_LOCK = threading.Lock()
_THREAD_LOCKS_GUARD = threading.Lock()
_THREAD_LOCKS: dict[str, threading.Lock] = {}


def get_thread_lock(thread_id: str) -> threading.Lock:
    """按会话 thread_id 分配互斥锁，避免多端并发读写同一线程状态撞 SQLite 锁。"""
    with _THREAD_LOCKS_GUARD:
        lock = _THREAD_LOCKS.get(thread_id)
        if lock is None:
            lock = threading.Lock()
            _THREAD_LOCKS[thread_id] = lock
        return lock


def get_checkpointer():
    """单独一个 SQLite 文件，不和 Django 的 db.sqlite3 共用。

    共用一个文件有两个问题：
      1. Django 的迁移表和 checkpointer 的建表混在一起，备份和清理都麻烦；
      2. Django 的连接是长生命周期的，checkpointer 的写入容易撞锁。
    check_same_thread=False 是因为落库发生在不同的调用栈上。
    """
    global _CHECKPOINTER
    if _CHECKPOINTER is None:
        with _CHECKPOINTER_INIT_LOCK:
            if _CHECKPOINTER is None:
                import sqlite3

                from langgraph.checkpoint.sqlite import SqliteSaver

                conn = sqlite3.connect(
                    str(CHECKPOINT_DB),
                    check_same_thread=False,
                    timeout=30.0,
                )
                conn.execute('PRAGMA journal_mode=WAL;')
                _CHECKPOINTER = SqliteSaver(conn)
                _CHECKPOINTER.setup()   # 建表；重复调用是幂等的
    return _CHECKPOINTER


class ChatGraph:
    @staticmethod
    def create_app():
        @tool
        def get_time() -> str:
            """当用户问「现在几点」「今天几号」这类时间问题时调用。

            其他问题不要调用 —— 它只返回一个时间字符串，对闲聊没有帮助。
            """
            return localtime(now()).strftime('%Y-%m-%d %H:%M:%S')

        @tool
        @serialize_knowledge_write
        def search_knowledge_base(query: str) -> str:
            """当用户问到角色设定之外的资料性、事实性问题时调用，比如项目技术细节、
            产品介绍、收费方式、日程安排、文档内容或不确定的客观信息。
            输入是检索问题，输出是检索状态与相关片段 JSON。

            闲聊、寒暄、角色扮演对话不要调用。
            """
            try:
                db, vector_db = get_cached_knowledge_stores(
                    DOCS_DIR / 'lancedb_storage',
                    TABLE_NAME,
                    lancedb.connect,
                    CustomEmbeddings,
                    LanceDB,
                )
                allowed_scopes = _KB_ALLOWED_SCOPES.get()
                published_versions = published_document_versions()
                passages = hybrid_retrieve(
                    query,
                    vector_db=vector_db,
                    db=db,
                    published_versions=published_versions,
                    k=3,
                    allowed_scopes=allowed_scopes,
                    preferred_scope=(allowed_scopes[0] if allowed_scopes and len(allowed_scopes) > 1 else None),
                    distance_threshold=KB_DISTANCE_THRESHOLD,
                )
            except Exception as exc:
                return json.dumps({
                    'status': 'error',
                    'passages': [],
                    'instruction': (
                        '知识库检索系统当前发生故障（不是「资料里没有」）。'
                        '请明确告诉用户「系统暂时查不了资料，请稍后再试」，绝不能说成「资料里没有」。'
                    ),
                    'error': type(exc).__name__,
                }, ensure_ascii=False)

            if not passages:
                return json.dumps({
                    'status': 'no_match',
                    'retrieval_mode': 'hybrid_bm25_vector_rrf',
                    'passages': [],
                    'instruction': '',
                }, ensure_ascii=False)

            return json.dumps({
                'status': 'hit',
                'retrieval_mode': 'hybrid_bm25_vector_rrf',
                'passages': passages,
                'instruction': KB_HIT_INSTRUCTION + (
                    '\n角色专属资料优先于全局资料。对同一事实出现冲突时采用当前角色的资料，'
                    '说明存在差异并引用角色资料；全局资料可补充角色资料没有覆盖的事实。'
                    '引用注明来源文件、小节和已提供的版本号，未提供的版本不可猜测。'
                ),
            }, ensure_ascii=False)

        @tool
        def save_memory(fact: str) -> str:
            """当用户透露了值得长期记住的个人信息时调用：名字/称呼、喜好、重要经历、
            你们的约定。

            不要用于：
              - 寒暄和临时话题
              - 已经记过的内容（重复记只会让记忆变脏）
              - 你自己的推测（用户没明说的不要记）

            fact 必须是一句完整的第三者陈述，例如「用户叫罗瑞，喜欢崩坏3」。
            """
            # 第一批只做登记，不写库 —— 真正的写入在第三批的确认节点里。
            # ★ 返回里必须说「尚未保存」★
            #   否则模型会顺着「已登记」说「我记住了」，而实际上一个字都没落库。
            return (
                f'【待确认】{fact}\n'
                '（这条信息还没有保存。请先问用户愿不愿意让你记住；'
                '用户同意之后才算记住，现在不要说“已经记住了”。）'
            )

        @tool
        def compose_answer() -> str:
            """已有足够信息可以回答、或无需其他工具时调用。只表示结束规划，不填写回答正文。
            必须查询的事实先查资料，值得记住的信息先提议save_memory，不能用此工具跳过。
            """
            return '规划结束。现在根据已有工具结果直接回答用户，不再调用工具。'

        tools = [get_time, search_knowledge_base, save_memory, compose_answer]
        tool_map = {t.name: t for t in tools}
        schema_reserve = max(CHAT_TOOL_SCHEMA_RESERVE, sum(
            len(json.dumps(t.args_schema.model_json_schema(), ensure_ascii=False).encode('utf-8'))
            + len(t.description.encode('utf-8')) + 128 for t in tools
        ))

        def _casual_sampling_options() -> tuple[float, float]:
            try:
                temp = float(os.getenv('CHAT_CASUAL_TEMPERATURE') or '0.75')
            except (TypeError, ValueError):
                temp = 0.75
            try:
                penalty = float(os.getenv('CHAT_CASUAL_FREQUENCY_PENALTY') or '0.35')
            except (TypeError, ValueError):
                penalty = 0.35
            return temp, penalty

        def _build_llm(*, temperature: float | None = None, frequency_penalty: float | None = None):
            """按 base_url 选模型客户端。

            ★ 本地 Ollama 必须走原生接口 ★
              Ollama 的 OpenAI 兼容层（/v1/chat/completions）实测不返回 tool_calls，
              模型明明想调工具，LangChain 收到的是空。改用 langchain-ollama 的
              ChatOllama（原生 /api/chat）就正常了。
            """
            model = _env('CHAT_MODEL', 'DEEPSEEK_MODEL', default='deepseek-chat')
            base = _env('API_BASE', 'DEEPSEEK_BASE_URL',
                        default='https://api.deepseek.com/v1')
            if '11434' in base:
                from langchain_ollama import ChatOllama
                return ChatOllama(
                    model=model,
                    base_url=base.rstrip('/').removesuffix('/v1'),
                    temperature=0.2,  # 本地 7B 在高温度下容易被强人设带偏而口头假装搜索
                    streaming=True,
                    num_predict=CHAT_OUTPUT_TOKEN_LIMIT,
                )
            extra = {}
            if temperature is not None:
                extra['temperature'] = temperature
            if frequency_penalty is not None:
                extra['frequency_penalty'] = frequency_penalty
            return ChatOpenAI(
                model=model,
                openai_api_key=_env('API_KEY', 'DEEPSEEK_API_KEY'),
                openai_api_base=base,
                streaming=True,
                max_tokens=CHAT_OUTPUT_TOKEN_LIMIT,
                timeout=30,
                max_retries=1,
                **extra,
                **provider_request_options(base, model),
                model_kwargs={
                    'stream_options': {
                        'include_usage': True,   # 输出 token 消耗数量
                    },
                },
            )

        base_url = _env('API_BASE', 'DEEPSEEK_BASE_URL', default='https://api.deepseek.com/v1')
        single_pass_tools = _single_pass_tools_enabled(base_url)
        llm = _build_llm()
        planner_tools = [get_time, search_knowledge_base, save_memory] if single_pass_tools else tools
        llm_with_tools = llm.bind_tools(
            planner_tools,
            tool_choice='auto' if single_pass_tools else 'required',
        )
        if '11434' in (base_url or ''):
            casual_llm = llm
            casual_llm_with_tools = llm_with_tools
        else:
            casual_temp, casual_penalty = _casual_sampling_options()
            casual_llm = _build_llm(
                temperature=casual_temp,
                frequency_penalty=casual_penalty,
            )
            casual_llm_with_tools = casual_llm.bind_tools(
                planner_tools,
                tool_choice='auto' if single_pass_tools else 'required',
            )

        class AgentState(TypedDict):
            messages: Annotated[Sequence[BaseMessage], add_messages]
            # ★ 覆盖语义（没有 reducer），不是 operator.add ★
            #   新用户消息：输入里带 steps: 0
            #   Command(resume=...)：不要带这个键，否则确认前的步数会被清掉
            steps: int
            pending_fact: str | None   # save_memory 待确认的事实
            friend_id: int | None      # 写记忆时要知道写谁
            memory_decision: bool | None  # 确认门恢复后的决定
            kb_retried: bool | None    # 是否已经自然追问过一次（跨轮保留，直到命中/兜底/换话题）
            kb_searched_this_turn: bool | None  # 本轮是否触发过知识库检索
            kb_pending_query: str | None  # 待补充线索的原问题，用于与下一轮线索合并检索
            kb_status: str | None      # 整轮聚合状态：hit / no_match / error / partial / partial_error
            kb_results: list[dict] | None  # 按检索问题保留最新结果，不由最后一个工具覆盖整轮
            kb_retry_turn: bool | None  # 固定本轮是否在响应上轮追问，不被中途工具结果重置
            character_id: int | None   # 当前角色 ID，用于按角色隔离知识库检索
            kb_scope: str | None       # exclusive / hybrid_global / global_only
            kb_sources: list[str] | None  # 本轮命中来源清单，供可观测记录使用
            tool_history: list[str] | None  # 本轮已调工具名称列表，供可观测记录使用
            last_turn_trace: dict | None  # 本轮结束时的只读观测快照
            answer_ready: bool
            turn_id: str
            kb_references: list[dict]
            kb_snippets: list[dict]
            voice_emotion_enabled: bool | None
            mind_monologue_enabled: bool | None
            temporal_hint: str | None
            affective_state: dict | None

        _TOOL_PRIORITY_TOP = (
            '【最高优先级规则：工具调用优先于角色扮演】\n'
            '你有 get_time（查时间）、search_knowledge_base（查知识库）、'
            'save_memory（登记用户信息）三个工具。\n'
            '1. 只要用户询问任何事实、产品、文档、收费、日期、日程等客观问题，'
            '必须先触发 search_knowledge_base 工具调用，不要凭印象回答。\n'
            '2. 角色人设里“禁止使用括号、符号或像客服”的要求仅针对最终给用户的口语回复；'
            '触发工具调用时必须正常输出结构化工具请求，严禁只用文字说“搜索中”“我查一下”假装检索。\n'
            '3. 日常寒暄、纯闲聊、心情倾诉或吐槽（即使带有报错/工作名词，只要不是向你查询资料文档）不要调用知识库工具。'
        )
        _TOOL_PRIORITY_TAIL = (
            '【再次强调：工具调用格式】用户问资料性、事实性问题'
            '（包括产品介绍、收费方式、日程日期）时，必须直接输出工具调用请求调用 '
            'search_knowledge_base，调用前不要输出“搜索中”“我查一下”等过渡文字。'
        )
        _COMPANION_TOOL_FOOTER = (
            '【需要查时间、资料或记事时】\n'
            '你有 get_time、search_knowledge_base、save_memory 三个工具。'
            '仅当用户明确询问准确钟点日期、要查文档或产品资料、或明确让你记住个人信息时，再静默发起工具调用（调用时正文必须完全留空，不要先写过渡文字或 `[m|...]`）。'
            '日常寒暄、倾诉心情、吐槽工作等纯聊天场景直接以熟人身份回复，不要分析也不要查资料。'
        )
        _COMPANION_TOOL_CUE_RE = re.compile(
            r'现在几点|几点了|钟点|今天几号|明天几号|星期几|周几|礼拜几|哪一天|当前(?:时间|日期)|查一下时间|'
            r'记住|别忘|帮我记|我叫|我喜欢|我讨厌|我住|生日|过敏|忌口|'
            r'查一|搜一|找一|文档|资料|手册|官网|报错|错误码|401|500|怎么实现|怎么配置|什么原因|什么原理|多少钱|收费|'
            r'接口|api|sdk|rag|websocket|cosyvoice|langgraph|aifriends|百炼|部署',
            re.IGNORECASE,
        )

        def _resolve_state_context(state: AgentState):
            friend_obj = None
            char_obj = None
            try:
                if state.get('friend_id'):
                    friend_obj = (
                        Friend.objects.select_related('character')
                        .filter(pk=state.get('friend_id'))
                        .first()
                    )
                    if friend_obj is not None:
                        char_obj = friend_obj.character
                elif state.get('character_id'):
                    from web.models.character import Character
                    char_obj = Character.objects.filter(pk=state.get('character_id')).first()
            except Exception:
                pass
            style_mode = resolve_style_mode(char_obj) if char_obj is not None else 'companion'
            return friend_obj, char_obj, style_mode

        def _companion_uses_plain_chat(state: AgentState, char_obj, style_mode: str) -> bool:
            """纯陪伴闲聊不挂载工具 schema 与后端规则墙，只在存在明确工具意图或流程延续时接入工具。"""
            if not single_pass_tools or prompt_layers_version() == 'v1':
                return False
            if style_mode != 'companion' or char_obj is None:
                return False
            if (
                state.get('kb_searched_this_turn')
                or state.get('kb_retried')
                or (state.get('steps') or 0) > 0
                or state.get('memory_decision') is not None
                or state.get('pending_fact')
            ):
                return False
            msgs = state.get('messages') or []
            if not msgs or not isinstance(msgs[-1], HumanMessage):
                return False
            last_content = msgs[-1].content
            text = last_content if isinstance(last_content, str) else ''.join(
                b.get('text', '') for b in last_content if isinstance(b, dict)
            )
            return not bool(_COMPANION_TOOL_CUE_RE.search(text or ''))

        def _build_casual_system_notes(state: AgentState) -> str:
            notes: list[str] = []
            if state.get('temporal_hint'):
                notes.append(f'【时间背景】{state["temporal_hint"]}。')
            if state.get('mind_monologue_enabled'):
                prev_mood = state.get('affective_state')
                if prev_mood:
                    notes.append(f'【当前情绪惯性】上一轮结束时情绪状态：{json.dumps(prev_mood, ensure_ascii=False)}。')
                notes.append(MIND_MONOLOGUE_PROMPT_INSTRUCTION)
            elif state.get('voice_emotion_enabled'):
                notes.append(VOICE_EMOTION_PROMPT_INSTRUCTION)
            return '\n\n'.join(notes)

        def inference_view(
            state: AgentState,
            messages=None,
            *,
            allow_retry_hint=True,
            instruction=None,
            casual_plain: bool = False,
        ):
            invoke_messages = list(state['messages'] if messages is None else messages)
            friend_obj, char_obj, style_mode = _resolve_state_context(state)
            char_name = getattr(char_obj, 'name', '') or ''
            char_spec = getattr(char_obj, 'persona_spec', None) or {}

            if casual_plain and char_obj is not None and prompt_layers_version() != 'v1':
                from types import SimpleNamespace
                target_friend = friend_obj or SimpleNamespace(character=char_obj, memory='', session_summary='')
                unified_sys = build_layered_prompt(target_friend, include_scene_tools=False)
                inline_notes = _build_casual_system_notes(state)
                if inline_notes:
                    unified_sys = f'{unified_sys}\n\n{inline_notes}'
                history_msgs = [m for m in invoke_messages if not isinstance(m, SystemMessage)]
                human_count = sum(1 for m in history_msgs if isinstance(m, HumanMessage))
                priming_msgs: list[BaseMessage] = []
                if human_count <= 2:
                    for u_text, a_text in build_companion_priming_pairs(
                        char_obj,
                        include_mind_tag=bool(state.get('mind_monologue_enabled')),
                    ):
                        priming_msgs.append(HumanMessage(content=u_text))
                        priming_msgs.append(AIMessage(content=a_text))
                assembled = [SystemMessage(content=unified_sys), *priming_msgs, *history_msgs]
                return trim_messages_for_inference(
                    assembled,
                    max_turns=CHAT_HISTORY_WINDOW_TURNS,
                    token_budget=max(1, CHAT_INPUT_TOKEN_BUDGET),
                )

            # ★ 推理视图实时热同步五层最新提示词（含角色编辑后的 persona_spec）与记忆快照，不改存档消息历史 ★
            use_layered = friend_obj is not None and prompt_layers_version() != 'v1'
            if use_layered:
                fresh_prompt = build_layered_prompt(friend_obj)
                if style_mode == 'advisor':
                    wrapped = f'{_TOOL_PRIORITY_TOP}\n\n{fresh_prompt}\n\n{_TOOL_PRIORITY_TAIL}'
                else:
                    wrapped = f'{fresh_prompt}\n\n{_COMPANION_TOOL_FOOTER}'
                if invoke_messages and isinstance(invoke_messages[0], SystemMessage):
                    invoke_messages[0] = SystemMessage(content=wrapped)
                else:
                    invoke_messages.insert(0, SystemMessage(content=wrapped))
            elif invoke_messages and isinstance(invoke_messages[0], SystemMessage):
                first_content = invoke_messages[0].content or ''
                if friend_obj is not None:
                    first_content = refresh_system_memory_sections(
                        first_content,
                        friend_obj.memory,
                        friend_obj.session_summary,
                    )
                if state.get('character_id') is not None and prompt_layers_version() != 'v1' and style_mode == 'companion':
                    if '【需要查时间、资料或记事时】' not in first_content:
                        first_content = f'{first_content}\n\n{_COMPANION_TOOL_FOOTER}'
                elif '【最高优先级规则：工具调用优先于角色扮演】' not in first_content:
                    first_content = f'{_TOOL_PRIORITY_TOP}\n\n{first_content}\n\n{_TOOL_PRIORITY_TAIL}'
                invoke_messages[0] = SystemMessage(content=first_content)
            else:
                base_sys = f'{_TOOL_PRIORITY_TOP}\n\n{_TOOL_PRIORITY_TAIL}'
                if friend_obj is not None:
                    base_sys = refresh_system_memory_sections(
                        base_sys,
                        friend_obj.memory,
                        friend_obj.session_summary,
                    )
                invoke_messages.insert(0, SystemMessage(content=base_sys))
            if allow_retry_hint and state.get('kb_retried') and not state.get('kb_searched_this_turn'):
                pending_query = (state.get('kb_pending_query') or '').strip()
                pending_hint = f'（原问题：「{pending_query}」）' if pending_query else ''
                invoke_messages.append(SystemMessage(content=(
                    f'上一轮你已经就用户的问题{pending_hint}追问过文档名或关键词。'
                    '本轮分三种情况处理：'
                    '① 用户提供了新线索 → 调用 search_knowledge_base 再查一次；'
                    '② 用户明确要求直接回答、不再补充资料 → 用当前角色口吻自然说明资料里没有这部分，'
                    '若按通用理解回答须直白标明不是来自对方资料；'
                    '③ 用户转移了话题（问的是别的事）→ 不要再提原问题，'
                    '直接像平常一样回应新话题，不要套用降级话术。'
                )))
            if state.get('temporal_hint'):
                invoke_messages.append(SystemMessage(content=(
                    f'【时间感知】{state["temporal_hint"]}。'
                    '当前日期与时间差已直接提供在此，普通闲聊和日期估算不要调用 get_time；'
                    '若距离上次对话间隔较久、在饭点或深夜，请用生活口吻自然带出时间感（例如“这么晚还没吃？”“都忙到这会儿了”），不要像电子表一样冷冰冰报精确钟点。'
                )))
            if instruction:
                invoke_messages.append(SystemMessage(content=instruction))

            invoke_messages = _dedupe_current_turn_kb_messages(invoke_messages)
            final_messages = with_grounding_rules(invoke_messages)
            rag_hit = any(
                isinstance(m, SystemMessage) and m.content == KB_GROUNDING_RULES
                for m in final_messages[len(invoke_messages):]
            )
            if rag_hit and (state.get('mind_monologue_enabled') or state.get('voice_emotion_enabled') or state.get('temporal_hint')):
                spec = normalize_persona_spec(char_spec) if char_spec else {}
                tone = '、'.join(spec.get('tone') or []) or '自然口语'
                forbidden = '；'.join(spec.get('forbidden') or []) or '禁用AI客服腔'
                address_hint = f'；称呼对方：{spec["address"]}' if spec.get('address') else ''
                who = f'「{char_name}」' if char_name else '当前角色'
                final_messages.append(SystemMessage(content=(
                    f'【人设口吻保真】上述证据与引用规范只约束事实准确性与来源标注；'
                    f'转述口吻仍须保持{who}的人设（语气：{tone}{address_hint}；禁区：{forbidden}），'
                    '说清重点和出处后保留角色平时的熟人口气，不要变成冷冰冰的客服、电报或说明书。'
                )))

            return trim_messages_for_inference(
                final_messages,
                max_turns=CHAT_HISTORY_WINDOW_TURNS,
                token_budget=max(1, CHAT_INPUT_TOKEN_BUDGET - schema_reserve),
            )

        def context_limit_answer():
            return AIMessage(
                content='这轮内容或检索资料过长，暂时无法在上下文预算内处理。请缩短问题或将资料分成几部分再试。',
                additional_kwargs={'deterministic': True, 'reason': 'context_budget'},
            )

        def _reply_instruction(state: AgentState, base_instruction: str) -> str:
            parts = [base_instruction]
            if state.get('mind_monologue_enabled'):
                prev_mood = state.get('affective_state')
                if prev_mood:
                    parts.append(f'【当前情绪惯性】上一轮结束时情绪状态：{json.dumps(prev_mood, ensure_ascii=False)}。')
                parts.append(MIND_MONOLOGUE_PROMPT_INSTRUCTION)
            elif state.get('voice_emotion_enabled'):
                parts.append(VOICE_EMOTION_PROMPT_INSTRUCTION)
            return '\n\n'.join(parts)

        def _finalize_reply(state: AgentState, res):
            if getattr(res, 'tool_calls', None) or getattr(res, 'invalid_tool_calls', None):
                return res, None
            if not (state.get('mind_monologue_enabled') or state.get('voice_emotion_enabled')):
                return res, None
            clean, _emo, mind = strip_mind_prefix(visible_answer(res))
            if clean != res.content:
                res = res.model_copy(update={'content': clean})
            return res, mind

        def model_call(state: AgentState) -> dict:
            check_chat_run()
            _friend_obj, char_obj, style_mode = _resolve_state_context(state)
            use_casual_plain = _companion_uses_plain_chat(state, char_obj, style_mode)
            if use_casual_plain:
                instruction = None
            elif single_pass_tools:
                if state.get('kb_searched_this_turn'):
                    base_inst = (
                        '本轮已检索过知识库。除非确实缺少另一问项证据，不要重复检索相同内容；'
                        '请直接基于已有工具结果以当前角色身份回答用户，并遵守知识库证据与来源规范。'
                    )
                else:
                    base_inst = (
                        '如需查询准确时间、检索知识库或登记待确认记忆，请直接发出工具调用且正文与标签完全留空（绝不在调用前写开场白或试探性回答）；'
                        '无需调用工具时，直接以当前角色身份自然回复用户。'
                    )
                instruction = _reply_instruction(state, base_inst)
            else:
                instruction = (
                    '当前是工具规划阶段，只调用工具，不写给用户的回答或过渡文字。'
                    '无需继续查资料/操作时调用compose_answer，最终回答将在独立阶段生成。'
                )
            try:
                invoke_messages = inference_view(state, instruction=instruction, casual_plain=use_casual_plain)
            except ContextBudgetExceeded:
                return {'messages': [context_limit_answer()]}
            # advisor 首轮尚未检索知识库前不预流式推流，防止模型“先写试探开场再附 tool_calls”时将首轮草稿泄漏给前端与 TTS。
            defer_first_pass_stream = (
                single_pass_tools
                and style_mode == 'advisor'
                and not state.get('kb_searched_this_turn')
            )
            writer = None if defer_first_pass_stream else (get_stream_writer() if single_pass_tools else None)
            if use_casual_plain:
                active_llm = casual_llm
            elif single_pass_tools and not state.get('kb_searched_this_turn') and style_mode == 'companion':
                active_llm = casual_llm_with_tools
            else:
                active_llm = llm_with_tools
            res = invoke_chat_model(active_llm, invoke_messages, writer=writer)
            if state.get('kb_status') == 'partial_error' and not res.tool_calls:
                note = '部分问题的资料检索暂时失败，该部分无法确认，请稍后再试。'
                if isinstance(res.content, str) and note not in res.content:
                    if writer:
                        writer({'content': '\n\n' + note})
                    res = res.model_copy(update={'content': f'{res.content.rstrip()}\n\n{note}'})
            res, mind = _finalize_reply(state, res)
            out = {'messages': [res]}
            if mind is not None:
                out['affective_state'] = mind
            return out

        def _emit_status(status: str, label: str, **extra):
            try:
                writer = get_stream_writer()
                if writer:
                    payload = {'status': status, 'label': label}
                    payload.update(extra)
                    writer(payload)
            except Exception:
                pass

        def answer(state: AgentState) -> dict:
            try:
                instruction = _reply_instruction(
                    state,
                    '工具规划已经结束。请直接回答用户，遵守已有资料与记忆确认结果。',
                )
                messages = inference_view(state, instruction=instruction)
            except ContextBudgetExceeded:
                return {'messages': [context_limit_answer()], 'answer_ready': False}
            _emit_status('answering', '正在生成回答…')
            writer = get_stream_writer()
            res = invoke_chat_model(llm, messages, writer=writer)
            res, mind = _finalize_reply(state, res)
            if state.get('kb_status') == 'partial_error':
                note = '\n\n部分问题的资料检索暂时失败，该部分无法确认，请稍后再试。'
                if writer:
                    writer({'content': note})
                res = res.model_copy(update={'content': str(res.content) + note})
            out = {'messages': [res], 'answer_ready': False}
            if mind is not None:
                out['affective_state'] = mind
            return out

        def _resolve_kb_scopes(state: AgentState) -> tuple[tuple[str, ...] | None, str | None]:
            character_id = state.get('character_id')
            kb_scope = state.get('kb_scope')
            if (character_id is None or not kb_scope) and state.get('friend_id'):
                try:
                    friend_obj = (
                        Friend.objects.select_related('character')
                        .filter(pk=state.get('friend_id'))
                        .first()
                    )
                    if friend_obj and friend_obj.character_id:
                        character_id = friend_obj.character_id
                        kb_scope = friend_obj.character.knowledge_scope
                except Exception:
                    pass
            if character_id is None:
                return None, kb_scope
            scope_val = kb_scope or 'hybrid_global'
            if scope_val == 'exclusive':
                return (str(character_id),), scope_val
            if scope_val == 'global_only':
                return ('global',), scope_val
            return (str(character_id), 'global'), scope_val

        def run_tools(state: AgentState) -> dict:
            """自己跑工具，不用 ToolNode。

            原因：save_memory 要把 fact 放进 state（pending_fact），
            ToolNode 不方便做这种「工具顺带更新状态」的事。
            自定义节点还能顺便把 steps 加一，并控制知识库检索的追问/兜底状态。
            """
            last_message = state['messages'][-1]
            tool_messages = []
            pending_fact = None
            kb_retried = bool(state.get('kb_retried', False))
            kb_searched = bool(state.get('kb_searched_this_turn', False))
            kb_pending_query = state.get('kb_pending_query')
            kb_status = state.get('kb_status')
            retry_from_previous_turn = bool(state.get('kb_retry_turn')) if kb_searched else kb_retried
            kb_results = {item['query']: dict(item) for item in state.get('kb_results') or []}
            kb_sources = list(state.get('kb_sources') or [])
            tool_history = list(state.get('tool_history') or [])
            kb_references = list(state.get('kb_references') or [])
            kb_snippets = list(state.get('kb_snippets') or [])
            answer_ready = False
            allowed_scopes, resolved_scope = _resolve_kb_scopes(state)

            for call in getattr(last_message, 'tool_calls', None) or []:
                check_chat_run()
                name = call.get('name')
                args = call.get('args') or {}
                tool = tool_map.get(name)
                succeeded = False
                raw_query = ''
                invoke_args = args
                tool_t0 = time.perf_counter()
                if name and name != 'compose_answer':
                    tool_history.append(name)

                try:
                    if tool is None:
                        raise ValueError('unknown_tool')
                    if not isinstance(args, dict):
                        raise InvalidToolArguments('invalid_arguments')
                    if name == 'search_knowledge_base':
                        query = args.get('query')
                        if not isinstance(query, str) or not query.strip():
                            raise InvalidToolArguments('invalid_arguments')
                        raw_query = query.strip()
                        _emit_status('searching_kb', f'正在检索知识库：{raw_query[:40]}', query=raw_query)
                        if retry_from_previous_turn and kb_pending_query and kb_pending_query not in raw_query:
                            invoke_args = {**args, 'query': f'{kb_pending_query} {raw_query}'.strip()}
                        scope_token = _KB_ALLOWED_SCOPES.set(allowed_scopes)
                        try:
                            content = tool.invoke(invoke_args)
                        finally:
                            _KB_ALLOWED_SCOPES.reset(scope_token)
                    else:
                        if name == 'get_time':
                            _emit_status('tool_call', '正在查询当前时间')
                        elif name == 'save_memory':
                            _emit_status('tool_call', '准备发起长期记忆确认')
                        content = tool.invoke(args)
                    succeeded = True
                    if name == 'compose_answer':
                        answer_ready = True
                except Exception as exc:
                    error_kind = ('unknown_tool' if tool is None else 'invalid_arguments'
                                  if isinstance(exc, (ValidationError, InvalidToolArguments)) else 'execution_error')
                    # 不将异常正文、凭据或本地路径回传给模型/用户；不能把失败当作无资料。
                    print(f'[agent] 工具失败：{name} ({type(exc).__name__})')
                    content = json.dumps({
                        'status': 'error', 'error': error_kind, 'passages': [],
                        'instruction': ('工具调用未成功。参数有误时请修正参数；执行故障时说明暂时不可用。'
                                        '不要声称已查询或保存成功，不要原样重复失败调用。'),
                    }, ensure_ascii=False)

                if name == 'search_knowledge_base':
                    kb_searched = True
                    try:
                        payload = json.loads(content) if isinstance(content, str) else dict(content)
                        if not isinstance(payload, dict):
                            raise ValueError('检索响应必须是对象')
                    except Exception:
                        payload = {
                            'status': 'error',
                            'passages': [],
                            'instruction': (
                                '知识库检索返回解析失败（不是「资料里没有」）。'
                                '请明确告诉用户「系统暂时查不了资料，请稍后再试」。'
                            ),
                        }

                    status = payload.get('status')
                    status = status if status in ('hit', 'no_match', 'error') else 'error'
                    passages = payload.get('passages')
                    if status == 'hit' and (not isinstance(passages, list) or not passages
                                            or any(not isinstance(p, dict) or not p.get('content') for p in passages)):
                        status = 'error'
                    tool_ms = int((time.perf_counter() - tool_t0) * 1000)
                    payload['status'] = status
                    payload['query'] = invoke_args.get('query', raw_query) if isinstance(invoke_args, dict) else raw_query
                    kb_results[raw_query] = {'query': raw_query, 'status': status, 'latency_ms': tool_ms}
                    if status == 'hit':
                        hit_labels = []
                        for p in payload.get('passages') or []:
                            src = p.get('source') or ''
                            sec = p.get('section') or ''
                            label = f'{src}·{sec}' if sec else src
                            if label and label not in kb_sources:
                                kb_sources.append(label)
                            if label and label not in hit_labels:
                                hit_labels.append(label)
                            reference = {key: p.get(key) for key in ('source', 'section', 'doc_id', 'version', 'chunk_id', 'character_id')}
                            if reference not in kb_references:
                                kb_references.append(reference)
                            snippet = {
                                'source': src,
                                'section': sec,
                                'version': p.get('version'),
                                'doc_id': p.get('doc_id'),
                                'excerpt': str(p.get('content') or '')[:220],
                            }
                            if snippet not in kb_snippets:
                                kb_snippets.append(snippet)
                        _emit_status(
                            'kb_hit',
                            f'命中 {len(payload.get("passages") or [])} 个片段（{", ".join(hit_labels[:2]) or "知识库"}）',
                            kb_sources=hit_labels[:5],
                            latency_ms=tool_ms,
                        )
                    elif status == 'no_match':
                        _emit_status('kb_no_match', '知识库未直接命中', latency_ms=tool_ms)
                        if not retry_from_previous_turn:
                            payload['instruction'] = (
                                '本次查询未命中（首次），仅对这个问项追问；其他已命中问项照常回答。'
                                '请用当前角色自然友善、带人情味的口语告诉对方资料里没找到直接相关的，顺便问下文档名、关键词或让他把相关段落发过来（禁止切回客服腔，也不要假装是对方同事）。'
                            )
                        else:
                            payload['instruction'] = (
                                '此问项按用户线索再次检索仍未命中；其他已命中问项照常回答。禁止再问「有线索吗」，'
                                '请用当前角色自然口吻直接说按给的词又翻过一遍还是没找着，请对方贴原文或换个话题（不要背固定模板，也不要说成对方同事）。'
                            )
                    elif status == 'error':
                        _emit_status('kb_error', '知识库检索暂不可用', latency_ms=tool_ms)
                        payload['instruction'] = '此问项检索故障，不能说成资料没有。其他命中问项可回答；明确说明故障部分无法确认。'

                    content = json.dumps(payload, ensure_ascii=False)

                if name == 'save_memory' and succeeded:
                    pending_fact = (args.get('fact') or '').strip() or None

                tool_messages.append(
                    ToolMessage(content=str(content), tool_call_id=call['id'])
                )

            if kb_results:
                statuses = {item['status'] for item in kb_results.values()}
                kb_status = ('partial_error' if 'hit' in statuses else 'error') if 'error' in statuses else (
                    'partial' if len(statuses) > 1 else next(iter(statuses)))
                missing_queries = sorted(query for query, item in kb_results.items() if item['status'] == 'no_match')
                kb_retried = bool(missing_queries) and not retry_from_previous_turn
                kb_pending_query = '；'.join(missing_queries) if kb_retried else None
            update = {
                'messages': tool_messages,
                'steps': state.get('steps', 0) + 1,
                'kb_retried': kb_retried,
                'kb_searched_this_turn': kb_searched,
                'kb_pending_query': kb_pending_query,
                'kb_status': kb_status,
                'kb_results': list(kb_results.values()),
                'kb_retry_turn': retry_from_previous_turn,
                'kb_scope': resolved_scope or state.get('kb_scope'),
                'kb_sources': kb_sources,
                'kb_references': kb_references,
                'kb_snippets': kb_snippets,
                'tool_history': tool_history,
                'answer_ready': answer_ready,
            }
            if pending_fact:
                update['pending_fact'] = pending_fact
            return update

        def next_after_tools(state: AgentState) -> str:
            """工具跑完后决定下一步。

            优先级：记忆确认 > 检索故障 > 回模型。
            ★ 为什么 pending_fact 优先 ★
              一轮里同时出现「待确认记忆」和「检索故障」时，
              如果先走 kb_error 直接收尾，用户的记忆确认就被吞了 ——
              那是一次待授权的写操作，不能静默丢弃。
              这时让模型带着故障 ToolMessage 继续（软保证），
              比丢掉记忆确认（数据副作用）代价小。
            """
            if state.get('pending_fact'):
                return 'confirm'
            if state.get('kb_status') == 'error':
                return 'kb_error'
            if state.get('answer_ready'):
                return 'answer'
            return 'agent'

        def confirm(state: AgentState) -> dict:
            """确认门：暂停整张图，把「要不要记住」交给用户决定。

            ★ pause 点放在节点里，不放在工具里 ★
              工具是「提议」，确认是「审批」。两件事分开，
              用户拒绝之后模型才知道「被拒了」，而不是顺着工具返回假装记下了。
            """
            fact = state.get('pending_fact')
            if not fact:
                return {}
            decision = interrupt({'type': 'memory_confirm', 'fact': fact})
            return {'memory_decision': bool(decision)}

        def route_after_confirm(state: AgentState) -> str:
            return 'write_memory' if state.get('memory_decision') else 'reject'

        def write_memory(state: AgentState) -> dict:
            """用户同意后才落库 —— 全项目唯一一处自动化写入 Friend.memory 的地方（10 轮摘要写 session_summary）。"""
            check_chat_run()
            fact = (state.get('pending_fact') or '').strip()
            friend_id = state.get('friend_id')
            written = False

            if fact and friend_id:
                try:
                    friend = Friend.objects.get(pk=friend_id)
                    existing = [ln.strip() for ln in (friend.memory or '').splitlines() if ln.strip()]
                    if fact not in existing:
                        existing.append(fact)
                        friend.memory = '\n'.join(existing)
                        friend.save(update_fields=['memory'])
                    written = True
                except Friend.DoesNotExist:
                    pass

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
            """用户拒绝：不写库，但要明确告诉模型「被拒了」，别再说已经记住。

            ★ 措辞要写成「不同意」，不能写成「没有同意」★
              「没有同意」会被模型读成「还没问过」，于是它又问一遍。
            """
            return {
                'messages': [SystemMessage(content=(
                    '用户已经明确不同意记住这条信息。'
                    '不要再重复询问，也不要声称已经记住，直接按用户的意愿继续对话。'
                ))],
                'pending_fact': None,
                'memory_decision': None,
            }

        def should_continue(state: AgentState) -> str:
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

        def _turn_trace_snapshot(state: AgentState, override_status: str | None = None) -> dict:
            return {
                'tool_calls': list(state.get('tool_history') or []),
                'kb_status': override_status if override_status is not None else (state.get('kb_status') or ''),
                'kb_scope': state.get('kb_scope') or '',
                'kb_sources': list(state.get('kb_sources') or []),
                'kb_results': list(state.get('kb_results') or []),
                'kb_references': list(state.get('kb_references') or []),
                'kb_snippets': list(state.get('kb_snippets') or []),
            }

        def fallback(state: AgentState) -> dict:
            """步数用尽时的收尾。

            ★ 只许用已有信息回答，不许再调工具 ★
              所以这里用的是没有 bind_tools 的 llm；
              给模型的那句提示也明确说了「不要再请求工具」。

            ★ 必须给未执行的 tool_calls 补上 ToolMessage ★
              走到这里时，最后一条 AIMessage 是带着 tool_calls 的，
              但工具还没跑。OpenAI 兼容接口要求每个 tool_call 都有响应，
              不补就会 400：
                "An assistant message with 'tool_calls' must be followed by
                 tool messages responding to each 'tool_call_id'"
            """
            messages = list(state['messages'])
            last = messages[-1]
            patch_messages = []

            for call in getattr(last, 'tool_calls', None) or []:
                patch_messages.append(
                    ToolMessage(
                        content='（本轮未执行：工具调用次数已用完）',
                        tool_call_id=call['id'],
                    )
                )

            note = SystemMessage(content=(
                f'本轮的工具调用次数已经用完（上限 {MAX_TOOL_ROUNDS} 次）。'
                '请只根据前面已经拿到的信息回答用户，不要再请求任何工具。'
                '如果信息不足，就直说你知道什么、还缺什么。'
            ))
            print(f'[agent] 步数超限，进入 fallback（steps={state.get("steps")}，补 {len(patch_messages)} 条工具响应）')
            try:
                invoke_messages = inference_view(state, [*messages, *patch_messages, note], allow_retry_hint=False)
            except ContextBudgetExceeded:
                res = context_limit_answer()
                mind = None
            else:
                res = invoke_chat_model(llm, invoke_messages, writer=get_stream_writer())
                res, mind = _finalize_reply(state, res)
            if state.get('kb_status') == 'partial_error' and isinstance(res.content, str):
                note = '\n\n部分问题的资料检索暂时失败，该部分无法确认，请稍后再试。'
                if not (res.additional_kwargs or {}).get('deterministic'):
                    get_stream_writer()({'content': note})
                res = res.model_copy(update={'content': res.content.rstrip() + note})
            # 补的 ToolMessage 要写回 state，否则这段历史下一轮还会 400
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
                'tool_history': [],
                'last_turn_trace': _turn_trace_snapshot(state),
            }
            if mind is not None:
                out['affective_state'] = mind
            return out

        def kb_error(state: AgentState) -> dict:
            """知识库检索异常的确定性出口：绕过 LLM 转述，保证故障文案不被说成「资料里没有」。"""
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
                'tool_history': [],
                'last_turn_trace': _turn_trace_snapshot(state, override_status='error'),
            }

        def finish_turn(state: AgentState) -> dict:
            """单轮正常结束时的状态清理：本轮未查知识库则重置跨轮追问标记与待续问原问题。"""
            keep_pending = bool(state.get('kb_retried')) and bool(state.get('kb_searched_this_turn'))
            return {
                'kb_retried': keep_pending,
                'kb_pending_query': state.get('kb_pending_query') if keep_pending else None,
                'kb_searched_this_turn': False,
                'kb_status': None,
                'kb_results': [],
                'kb_retry_turn': False,
                'kb_sources': [],
                'kb_snippets': [],
                'tool_history': [],
                'last_turn_trace': _turn_trace_snapshot(state),
            }

        graph = StateGraph(AgentState)
        graph.add_node('agent', model_call)
        graph.add_node('answer', answer)
        graph.add_node('tools', run_tools)
        graph.add_node('fallback', fallback)
        graph.add_node('kb_error', kb_error)
        graph.add_node('finish_turn', finish_turn)
        graph.add_node('confirm', confirm)
        graph.add_node('write_memory', write_memory)
        graph.add_node('reject', reject)

        graph.add_edge(START, 'agent')
        graph.add_conditional_edges(
            'agent',
            should_continue,
            {
                'tools': 'tools',
                'fallback': 'fallback',
                'end': 'finish_turn',
            }
        )
        # 工具之后：故障走确定性出口，有待确认记忆进确认门，其余回模型
        graph.add_conditional_edges(
            'tools',
            next_after_tools,
            {'kb_error': 'kb_error', 'confirm': 'confirm', 'agent': 'agent', 'answer': 'answer'},
        )
        # 确认门：同意才写库，拒绝就回模型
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

        # checkpointer 一挂上，同一 thread_id 的整段状态就能续上
        return graph.compile(checkpointer=get_checkpointer())
