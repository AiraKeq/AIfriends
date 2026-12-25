import asyncio
import contextvars
import threading
import uuid
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase
from langchain_core.messages import AIMessage, HumanMessage

from web.chat_cancellation import (
    CURRENT_CHAT_RUN, ChatRun, ChatRunCancelled, CancellableQueue,
    cancel_run, finish_run, invoke_chat_model, register_run,
)
from web.views.friend.message.chat.chat import MessageChatView


class ChatCancellationTests(SimpleTestCase):
    def test_model_calls_share_loop_but_receive_each_nodes_current_context(self):
        run = ChatRun()
        node_context = contextvars.ContextVar('test_node_context', default='')
        seen = []
        async def ainvoke(_):
            seen.append((id(asyncio.get_running_loop()), node_context.get()))
            return AIMessage('reply')
        token = CURRENT_CHAT_RUN.set(run)
        try:
            for name in ('tool_decision', 'final_answer'):
                node_context.set(name)
                invoke_chat_model(SimpleNamespace(ainvoke=ainvoke), [])
        finally:
            run.close_model()
            CURRENT_CHAT_RUN.reset(token)
        self.assertEqual(seen[0][0], seen[1][0])
        self.assertEqual([name for _, name in seen], ['tool_decision', 'final_answer'])

    def test_consecutive_turns_reuse_shared_loop_across_closed_runs(self):
        seen_loops = []

        async def ainvoke(_):
            seen_loops.append(id(asyncio.get_running_loop()))
            return AIMessage('ok')

        model = SimpleNamespace(ainvoke=ainvoke)
        for _ in range(3):
            run = ChatRun()
            token = CURRENT_CHAT_RUN.set(run)
            try:
                res = invoke_chat_model(model, [])
                self.assertEqual(res.content, 'ok')
            finally:
                run.close_model()
                CURRENT_CHAT_RUN.reset(token)
        self.assertEqual(len(set(seen_loops)), 1)

    def test_cancel_before_registration_is_preserved_and_old_id_does_not_cancel_new(self):
        old_id, new_id = str(uuid.uuid4()), str(uuid.uuid4())
        cancel_run(991, old_id)
        old = register_run(991, old_id)
        self.assertTrue(old.stopped())
        new = register_run(991, new_id)
        cancel_run(991, old_id)
        self.assertFalse(new.stopped())
        finish_run(991, old_id, old)
        finish_run(991, new_id, new)

    def test_model_task_is_cancelled_and_worker_exits(self):
        run, started, closed = ChatRun(), threading.Event(), threading.Event()
        errors = []
        async def ainvoke(_):
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                closed.set()
        def work():
            token = CURRENT_CHAT_RUN.set(run)
            try:
                invoke_chat_model(SimpleNamespace(ainvoke=ainvoke), [])
            except ChatRunCancelled:
                errors.append('cancelled')
            finally:
                run.close_model()
                CURRENT_CHAT_RUN.reset(token)
        worker = threading.Thread(target=work, daemon=True)
        worker.start()
        self.assertTrue(started.wait(1))
        run.cancel()
        worker.join(2)
        self.assertFalse(worker.is_alive())
        self.assertTrue(closed.is_set())
        self.assertEqual(errors, ['cancelled'])

    def test_tts_failure_does_not_end_text_stream_early(self):
        view = MessageChatView()
        friend = SimpleNamespace(pk=1, character=SimpleNamespace(voice=None))
        def generate(app, inputs, config, text_q, out_q, run, done):
            out_q.put({'content': '完整文字回复'})
            text_q.put(None)
            done.set()
        async def broken_tts(*args):
            raise RuntimeError('TTS broke after connection')
        with patch.object(view, 'generate', side_effect=generate), patch.object(view, 'tts_loop', side_effect=broken_tts), \
                patch('web.views.friend.message.chat.chat.get_pending_interrupt', return_value=None), \
                patch('web.views.friend.message.chat.chat.record_friend_message') as record, \
                patch('web.views.friend.message.chat.chat.record_chat_trace'), \
                patch('web.views.friend.message.chat.chat._dbg'):
            frames = list(view.event_stream(SimpleNamespace(get_state=lambda _: SimpleNamespace(values={})), {},
                                           {'configurable': {'thread_id': 'tts-failure'}}, friend, '问'))
        self.assertTrue(any('完整文字回复' in frame for frame in frames))
        self.assertEqual(frames[-1], 'data: [DONE]\n\n')
        self.assertEqual(record.call_args.args[3], '完整文字回复')

    def test_cancel_between_agent_and_tool_repairs_checkpoint_and_releases_lock(self):
        from langgraph.checkpoint.memory import MemorySaver
        from web.views.friend.message.chat import graph as graph_mod
        run, done = ChatRun(), threading.Event()
        async def ainvoke(_):
            return AIMessage('', tool_calls=[{'id': 'pending', 'name': 'get_time', 'args': {}}])
        llm = SimpleNamespace(ainvoke=ainvoke)
        llm.bind_tools = lambda _, **kwargs: llm
        class CancelOnFirstEvent(CancellableQueue):
            def put(self, item, **kwargs):
                super().put(item, **kwargs)
                run.cancel()
        with patch.object(graph_mod, 'ChatOpenAI', return_value=llm), \
                patch.object(graph_mod, 'get_checkpointer', return_value=MemorySaver()), \
                patch('web.views.friend.message.chat.chat._dbg'):
            app = graph_mod.ChatGraph.create_app()
            config = {'configurable': {'thread_id': 'cancel-tool-pair'}}
            MessageChatView().generate(app, {'messages': [HumanMessage('几点了')], 'steps': 0, 'friend_id': None},
                                       config, CancellableQueue(run), CancelOnFirstEvent(run), run, done)
        state = app.get_state(config)
        self.assertEqual(state.values['messages'][-1].tool_call_id, 'pending')
        self.assertEqual(state.next, ())
        self.assertTrue(done.is_set())
        lock = graph_mod.get_thread_lock('cancel-tool-pair')
        self.assertTrue(lock.acquire(blocking=False))
        lock.release()
