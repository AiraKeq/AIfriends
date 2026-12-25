"""当前单worker部署下的请求取消与期限；LLM等待可通过异步客户端取消。"""
import asyncio
import concurrent.futures
import contextvars
import threading
import time
from queue import Empty, Full, Queue


class ChatRunCancelled(Exception):
    pass


class ChatRun:
    def __init__(self, timeout=110):
        self.cancelled = threading.Event()
        self.deadline = time.monotonic() + timeout
        self.tts_loop = None
        self.tts_task = None
        self.model_runner = None
        self.graph_snapshot = None
        self.pending_interrupt = None
        self.generation_failed = False
        self.started_at = time.perf_counter()
        self.timings = {}
        self.lock_released_at = None

    def stopped(self):
        return self.cancelled.is_set() or time.monotonic() >= self.deadline

    def check(self):
        if self.stopped():
            raise ChatRunCancelled('对话已取消或超时')

    def cancel(self):
        self.cancelled.set()
        if self.tts_loop is not None and self.tts_task is not None:
            try:
                self.tts_loop.call_soon_threadsafe(self.tts_task.cancel)
            except RuntimeError:
                pass

    def close_model(self):
        if self.model_runner is not None:
            self.model_runner.close()
            self.model_runner = None


CURRENT_CHAT_RUN = contextvars.ContextVar('current_chat_run', default=None)
_RUNS = {}
_GUARD = threading.Lock()


class CancellableQueue(Queue):
    def __init__(self, run, maxsize=64):
        super().__init__(maxsize=maxsize)
        self.run = run
        self.sentinel_received = False
        self._waiter_lock = threading.Lock()
        self._async_waiters: list[tuple[asyncio.AbstractEventLoop, asyncio.Event]] = []

    def register_async_waiter(self, loop: asyncio.AbstractEventLoop, event: asyncio.Event) -> None:
        with self._waiter_lock:
            self._async_waiters.append((loop, event))

    def unregister_async_waiter(self, event: asyncio.Event) -> None:
        with self._waiter_lock:
            self._async_waiters = [(lp, ev) for lp, ev in self._async_waiters if ev is not event]

    def _notify_async_waiters(self) -> None:
        with self._waiter_lock:
            waiters = list(self._async_waiters)
        for loop, event in waiters:
            try:
                loop.call_soon_threadsafe(event.set)
            except RuntimeError:
                pass

    def put(self, item, block=True, timeout=None):
        end = time.monotonic() + timeout if timeout is not None else None
        while True:
            self.run.check()
            try:
                super().put(item, block=block, timeout=0.1 if block else None)
                self._notify_async_waiters()
                return
            except Full:
                if not block or end is not None and time.monotonic() >= end:
                    raise

    def get(self, block=True, timeout=None):
        end = time.monotonic() + timeout if timeout is not None else None
        while True:
            self.run.check()
            try:
                value = super().get(block=block, timeout=0.1 if block else None)
                if value is None:
                    self.sentinel_received = True
                return value
            except Empty:
                if not block or end is not None and time.monotonic() >= end:
                    raise

    def peek_nowait(self):
        """无阻塞读取队列首元素，返回 (是否存在, 元素值)。"""
        with self.not_empty:
            if not self._qsize():
                return False, None
            return True, self.queue[0]

    def peek(self):
        """等待首个元素但不取走；TTS可区分没有正文的确认门与正常回答。"""
        with self.not_empty:
            while not self._qsize():
                self.run.check()
                self.not_empty.wait(0.1)
            self.run.check()
            return self.queue[0]


def _prune():
    for key, run in list(_RUNS.items()):
        if time.monotonic() > run.deadline + 30:
            _RUNS.pop(key, None)


def register_run(friend_id, request_id):
    with _GUARD:
        _prune()
        key = (friend_id, request_id)
        existing = _RUNS.get(key)
        if existing is not None and not existing.stopped():
            raise ValueError('重复的请求标识')
        # 提前到达的取消标记必须保留。
        run = existing or ChatRun()
        for (owner_friend_id, _), previous in _RUNS.items():
            if owner_friend_id == friend_id:
                previous.cancel()
        _RUNS[key] = run
        return run


def cancel_run(friend_id, request_id):
    with _GUARD:
        _prune()
        run = _RUNS.setdefault((friend_id, request_id), ChatRun())
        run.cancel()


def finish_run(friend_id, request_id, run):
    with _GUARD:
        if _RUNS.get((friend_id, request_id)) is run:
            _RUNS.pop((friend_id, request_id), None)


def check_chat_run():
    run = CURRENT_CHAT_RUN.get()
    if run is not None:
        run.check()


_MODEL_LOOP_LOCK = threading.Lock()
_MODEL_LOOP = None


def _get_shared_model_loop() -> asyncio.AbstractEventLoop:
    """获取进程级持久复用的异步事件循环，防止缓存的 httpx 连接池绑定到已关闭循环导致跨轮报错。"""
    global _MODEL_LOOP
    with _MODEL_LOOP_LOCK:
        if _MODEL_LOOP is not None and not _MODEL_LOOP.is_closed():
            return _MODEL_LOOP
        ready = threading.Event()
        holder: dict[str, asyncio.AbstractEventLoop] = {}

        def _runner():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            holder['loop'] = loop
            ready.set()
            loop.run_forever()

        threading.Thread(target=_runner, name='aifriends-llm-loop', daemon=True).start()
        ready.wait()
        _MODEL_LOOP = holder['loop']
        return _MODEL_LOOP


def invoke_chat_model(model, messages, *, writer=None):
    """仅无工具的最终回答允许writer输出；规划调用始终完整收集。"""
    from langchain_core.messages import message_chunk_to_message

    def emit(chunk):
        content = chunk.content
        if not isinstance(content, str):
            content = ''.join(b.get('text', '') for b in content
                              if isinstance(b, dict) and b.get('type') == 'text')
        if content:
            active = CURRENT_CHAT_RUN.get()
            if active is not None:
                active.timings.setdefault('final_model_first_token_ms', int((time.perf_counter()-active.started_at)*1000))
            writer({'content': content})

    def stream_chunk(chunk, state):
        if getattr(chunk, 'tool_call_chunks', None) or getattr(chunk, 'tool_calls', None):
            state['saw_tools'] = True
        if not state['saw_tools']:
            emit(chunk)

    run = CURRENT_CHAT_RUN.get()
    if run is None:
        if writer is not None and hasattr(model, 'stream'):
            result = None
            state = {'saw_tools': False}
            for chunk in model.stream(messages):
                stream_chunk(chunk, state)
                result = chunk if result is None else result + chunk
            if result is None:
                raise RuntimeError('Empty model stream')
            return message_chunk_to_message(result)
        return model.invoke(messages)
    run.check()

    async def request():
        if writer is None or not hasattr(model, 'astream'):
            return await model.ainvoke(messages)
        result = None
        state = {'saw_tools': False}
        async for chunk in model.astream(messages):
            run.check()
            stream_chunk(chunk, state)
            result = chunk if result is None else result + chunk
        if result is None:
            raise RuntimeError('Empty model stream')
        return message_chunk_to_message(result)

    loop = _get_shared_model_loop()
    ctx = contextvars.copy_context()
    done_fut: concurrent.futures.Future = concurrent.futures.Future()
    task_holder: dict[str, asyncio.Task] = {}
    started_ev = threading.Event()
    finished_ev = threading.Event()
    aborted = threading.Event()

    def _start():
        if aborted.is_set():
            finished_ev.set()
            return

        async def _wrapper():
            try:
                res = await request()
                if not done_fut.done():
                    done_fut.set_result(res)
            except BaseException as exc:
                if not done_fut.done():
                    done_fut.set_exception(exc)
            finally:
                finished_ev.set()

        task_holder['task'] = ctx.run(loop.create_task, _wrapper())
        started_ev.set()

    loop.call_soon_threadsafe(_start)
    need_cancel = False
    try:
        while not done_fut.done():
            run.check()
            try:
                return done_fut.result(timeout=0.05)
            except concurrent.futures.TimeoutError:
                continue
        run.check()
        return done_fut.result()
    except BaseException:
        need_cancel = True
        raise
    finally:
        if need_cancel:
            aborted.set()
            if 'task' not in task_holder:
                started_ev.wait(timeout=0.2)
            task = task_holder.get('task')
            if task is not None and not task.done():
                loop.call_soon_threadsafe(task.cancel)
            finished_ev.wait(timeout=1.0)
