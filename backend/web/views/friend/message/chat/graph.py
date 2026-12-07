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
import threading
from pathlib import Path
from typing import Annotated, Sequence, TypedDict

import lancedb
from django.conf import settings
from django.utils.timezone import localtime, now
from langchain_community.vectorstores import LanceDB
from langchain_core.messages import AIMessageChunk, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.constants import START, END
from langgraph.graph import add_messages, StateGraph
from langgraph.types import interrupt

from web.documents.utils.custom_embeddings import CustomEmbeddings
from web.documents.utils.retriever import TABLE_NAME, get_cached_knowledge_stores, hybrid_retrieve
from web.models.friend import Friend

# 知识库落在 backend/web/documents/ 下，用绝对路径免得 cwd 一变就找不到
DOCS_DIR = Path(settings.BASE_DIR) / 'web' / 'documents'

# 一轮对话里最多允许几轮工具调用。
# 做成环境变量是为了能验证 fallback：把它设成 1，问一个必须查两次才能答的问题。
MAX_TOOL_ROUNDS = int(os.getenv('MAX_TOOL_ROUNDS', '6'))

# 兜底用的 recursion_limit：比 MAX_TOOL_ROUNDS 大一些就够。
# 它是「图自身别跑飞」的保险丝，不能拿来代替 fallback ——
# 撞上 recursion_limit 是抛异常，撞上 fallback 是正常收尾。
RECURSION_LIMIT = MAX_TOOL_ROUNDS * 2 + 4

# 知识库向量检索距离阈值（L2：多文档混合检索评测后校准为 0.85，配合 BM25 补强精确词召回）。
# 换 embedding 模型或换知识库要重新校准，所以做成环境变量。
KB_DISTANCE_THRESHOLD = float(os.getenv('KB_DISTANCE_THRESHOLD', '0.85'))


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
                passages = hybrid_retrieve(
                    query,
                    vector_db=vector_db,
                    db=db,
                    k=3,
                    allowed_scopes=allowed_scopes,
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
                    'error': str(exc),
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
                'instruction': (
                    '知识库已命中相关片段。请严格依据 passages 中的内容作答，'
                    '片段中未提及的细节不要自行脑补。'
                    '回答末尾另起一行标注来源，格式：'
                    '（来源：《文件名》·小节名）——只标注你真正引用到的片段，'
                    '多个用顿号分隔。'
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

        tools = [get_time, search_knowledge_base, save_memory]
        tool_map = {t.name: t for t in tools}

        def _build_llm():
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
                )
            return ChatOpenAI(
                model=model,
                openai_api_key=_env('API_KEY', 'DEEPSEEK_API_KEY'),
                openai_api_base=base,
                streaming=True,
                model_kwargs={
                    'stream_options': {
                        'include_usage': True,   # 输出 token 消耗数量
                    },
                },
            )

        llm = _build_llm()
        llm_with_tools = llm.bind_tools(tools)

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
            kb_status: str | None      # 本轮最近一次知识库检索状态（hit / no_match / error）
            character_id: int | None   # 当前角色 ID，用于按角色隔离知识库检索
            kb_scope: str | None       # exclusive / hybrid_global / global_only
            kb_sources: list[str] | None  # 本轮命中来源清单，供可观测记录使用
            tool_history: list[str] | None  # 本轮已调工具名称列表，供可观测记录使用
            last_turn_trace: dict | None  # 本轮结束时的只读观测快照

        _TOOL_PRIORITY_TOP = (
            '【最高优先级规则：工具调用优先于角色扮演】\n'
            '你有 get_time（查时间）、search_knowledge_base（查知识库）、'
            'save_memory（登记用户信息）三个工具。\n'
            '1. 只要用户询问任何事实、产品、文档、收费、日期、日程等客观问题，'
            '必须先触发 search_knowledge_base 工具调用，不要凭印象回答。\n'
            '2. 角色人设里“禁止使用括号、符号或像客服”的要求仅针对最终给用户的口语回复；'
            '触发工具调用时必须正常输出结构化工具请求，严禁只用文字说“搜索中”“我查一下”假装检索。\n'
            '3. 日常寒暄、纯闲聊、心情问候不要调用知识库工具。'
        )
        _TOOL_PRIORITY_TAIL = (
            '【再次强调：工具调用格式】用户问资料性、事实性问题'
            '（包括产品介绍、收费方式、日程日期）时，必须直接输出工具调用请求调用 '
            'search_knowledge_base，调用前不要输出“搜索中”“我查一下”等过渡文字。'
        )

        def model_call(state: AgentState) -> dict:
            invoke_messages = list(state['messages'])
            # ★ 把工具规则包在首条 SystemMessage 的头尾（只用于本次调用、不写回 state）★
            #   原因：Qwen2.5 的 Go 模板紧接着 system 末尾拼接 # Tools；把规则同时放在
            #   开头（压住强人设）与末尾（紧邻 # Tools），能避免 7B 嘴上说“搜索中”而不发 tool_calls。
            if invoke_messages and isinstance(invoke_messages[0], SystemMessage):
                first_content = invoke_messages[0].content or ''
                if '【最高优先级规则：工具调用优先于角色扮演】' not in first_content:
                    invoke_messages[0] = SystemMessage(
                        content=f'{_TOOL_PRIORITY_TOP}\n\n{first_content}\n\n{_TOOL_PRIORITY_TAIL}'
                    )
            else:
                invoke_messages.insert(
                    0,
                    SystemMessage(content=f'{_TOOL_PRIORITY_TOP}\n\n{_TOOL_PRIORITY_TAIL}'),
                )
            if state.get('kb_retried') and not state.get('kb_searched_this_turn'):
                pending_query = (state.get('kb_pending_query') or '').strip()
                pending_hint = f'（原问题：「{pending_query}」）' if pending_query else ''
                invoke_messages.append(SystemMessage(content=(
                    f'上一轮你已经就用户的问题{pending_hint}追问过文档名或关键词。'
                    '本轮分三种情况处理：'
                    '① 用户提供了新线索 → 调用 search_knowledge_base 再查一次；'
                    '② 用户明确要求直接回答、不再补充资料 → 走降级出口：'
                    '「资料里没有这部分。我按通用理解说，你核对一下：……（以上不是来自你的资料）」；'
                    '③ 用户转移了话题（问的是别的事）→ 不要再提原问题，'
                    '直接像平常一样回应新话题，不要套用降级话术。'
                )))
            res = llm_with_tools.invoke(invoke_messages)
            return {'messages': [res]}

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
            kb_sources = list(state.get('kb_sources') or [])
            tool_history = list(state.get('tool_history') or [])
            allowed_scopes, resolved_scope = _resolve_kb_scopes(state)

            for call in getattr(last_message, 'tool_calls', None) or []:
                name = call.get('name')
                args = call.get('args') or {}
                tool = tool_map.get(name)
                if name:
                    tool_history.append(name)

                if tool is None:
                    content = f'未知工具：{name}'
                elif name == 'search_knowledge_base':
                    raw_query = (args.get('query') or '').strip()
                    invoke_args = args
                    if kb_retried and kb_pending_query and kb_pending_query not in raw_query:
                        merged_query = f'{kb_pending_query} {raw_query}'.strip()
                        invoke_args = {**args, 'query': merged_query}
                    scope_token = _KB_ALLOWED_SCOPES.set(allowed_scopes)
                    try:
                        content = tool.invoke(invoke_args)
                    finally:
                        _KB_ALLOWED_SCOPES.reset(scope_token)
                else:
                    content = tool.invoke(args)

                if name == 'search_knowledge_base':
                    kb_searched = True
                    try:
                        payload = json.loads(content) if isinstance(content, str) else dict(content)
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
                    kb_status = status if status in ('hit', 'no_match', 'error') else 'error'
                    if status == 'hit':
                        for p in payload.get('passages') or []:
                            src = p.get('source') or ''
                            sec = p.get('section') or ''
                            label = f'{src}·{sec}' if sec else src
                            if label and label not in kb_sources:
                                kb_sources.append(label)
                        kb_retried = False
                        kb_pending_query = None
                    elif status == 'no_match':
                        if not kb_retried:
                            payload['instruction'] = (
                                '知识库未命中（首次）。请严格用以下口吻自然追问用户：'
                                '「资料里没找到直接相关的。你能给我文档名或关键词吗？或者把相关段落贴过来，我照着核对。」'
                            )
                            kb_retried = True
                            kb_pending_query = raw_query or kb_pending_query
                        else:
                            payload['instruction'] = (
                                '按用户给的线索再次检索后依然未命中。禁止再问「有线索吗」，'
                                '请严格走边界兜底口吻回复：'
                                '「按你给的关键词又翻了一遍，还是没找到能直接回答的。要不你把手头的资料直接贴给我？或者我们换个话题。」'
                            )
                            kb_retried = False
                            kb_pending_query = None
                    elif status == 'error':
                        kb_retried = False
                        kb_pending_query = None

                    content = json.dumps(payload, ensure_ascii=False)

                if name == 'save_memory':
                    pending_fact = (args.get('fact') or '').strip() or None

                tool_messages.append(
                    ToolMessage(content=str(content), tool_call_id=call['id'])
                )

            update = {
                'messages': tool_messages,
                'steps': state.get('steps', 0) + 1,
                'kb_retried': kb_retried,
                'kb_searched_this_turn': kb_searched,
                'kb_pending_query': kb_pending_query,
                'kb_status': kb_status,
                'kb_scope': resolved_scope or state.get('kb_scope'),
                'kb_sources': kb_sources,
                'tool_history': tool_history,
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
            """用户同意后才落库 —— 全项目唯一一处真正写 Friend.memory 的地方。"""
            fact = state.get('pending_fact') or ''
            friend_id = state.get('friend_id')
            written = False

            if fact and friend_id:
                try:
                    friend = Friend.objects.get(pk=friend_id)
                    old = (friend.memory or '').strip()
                    friend.memory = f'{old}\n{fact}'.strip() if old else fact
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
            res = llm.invoke([*messages, *patch_messages, note])
            # 补的 ToolMessage 要写回 state，否则这段历史下一轮还会 400
            return {
                'messages': [*patch_messages, res],
                'kb_retried': False,
                'kb_pending_query': None,
                'kb_searched_this_turn': False,
                'kb_status': None,
                'kb_sources': [],
                'tool_history': [],
                'last_turn_trace': _turn_trace_snapshot(state),
            }

        def kb_error(state: AgentState) -> dict:
            """知识库检索异常的确定性出口：绕过 LLM 转述，保证故障文案不被说成「资料里没有」。"""
            return {
                'messages': [AIMessageChunk(content='系统暂时查不了资料，请稍后再试。')],
                'kb_retried': False,
                'kb_pending_query': None,
                'kb_searched_this_turn': False,
                'kb_status': None,
                'kb_sources': [],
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
                'kb_sources': [],
                'tool_history': [],
                'last_turn_trace': _turn_trace_snapshot(state),
            }

        graph = StateGraph(AgentState)
        graph.add_node('agent', model_call)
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
            {'kb_error': 'kb_error', 'confirm': 'confirm', 'agent': 'agent'},
        )
        # 确认门：同意才写库，拒绝就回模型
        graph.add_conditional_edges(
            'confirm',
            route_after_confirm,
            {'write_memory': 'write_memory', 'reject': 'reject'},
        )
        graph.add_edge('write_memory', 'agent')
        graph.add_edge('reject', 'agent')
        graph.add_edge('kb_error', END)
        graph.add_edge('finish_turn', END)
        graph.add_edge('fallback', END)

        # checkpointer 一挂上，同一 thread_id 的整段状态就能续上
        return graph.compile(checkpointer=get_checkpointer())
