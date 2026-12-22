"""Playwright 浏览器 E2E 专用的独立后端测试服务（临时 SQLite + 真实 Vue 构建产物 + 确定性流式模型桩）。"""
from __future__ import annotations

from datetime import timedelta
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parents[2] / 'backend'
sys.path.insert(0, str(BACKEND_DIR))

_TMP_DIR = tempfile.TemporaryDirectory(prefix='aifriends_e2e_')
_TMP_PATH = Path(_TMP_DIR.name)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
os.environ['DJANGO_DEBUG'] = 'True'
os.environ['DJANGO_SECRET_KEY'] = 'e2e-local-only-secret-key-at-least-32-chars'
os.environ['DJANGO_ALLOWED_HOSTS'] = '127.0.0.1,localhost'
os.environ['API_THROTTLE_ENABLED'] = 'False'
os.environ['TESTING'] = '1'
os.environ['DASHSCOPE_API_KEY'] = ''
os.environ['API_KEY'] = 'e2e-stub-key'
os.environ['DEEPSEEK_API_KEY'] = 'e2e-stub-key'

import asyncio
import django
from django.conf import settings

settings.DATABASES['default']['NAME'] = str(_TMP_PATH / 'e2e.sqlite3')
settings.MEDIA_ROOT = str(_TMP_PATH / 'media')
settings.SIMPLE_JWT['ACCESS_TOKEN_LIFETIME'] = timedelta(seconds=10)

django.setup()

from django.contrib.auth.models import User
from django.core.management import call_command
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage, ToolMessage

from web.models.character import Character, Voice
from web.models.user import UserProfile
from web.views.friend.message.chat import graph as chat_graph_mod


class _E2EStreamingModel:
    def bind_tools(self, tools, **kwargs):
        return self

    def _last_turn(self, messages):
        last_h = max((i for i, m in enumerate(messages) if isinstance(m, HumanMessage)), default=-1)
        user_txt = ''
        if last_h >= 0:
            raw = messages[last_h].content
            user_txt = raw if isinstance(raw, str) else str(raw)
        tools_after = [m for m in messages[last_h + 1:] if isinstance(m, ToolMessage)] if last_h >= 0 else []
        return user_txt, tools_after

    def invoke(self, messages):
        user_txt, tools_after = self._last_turn(messages)
        if '记住' in user_txt and not tools_after:
            return AIMessage(
                content='',
                tool_calls=[{'id': 'e2e_mem_1', 'name': 'save_memory', 'args': {'fact': '用户对海鲜严重过敏'}}],
            )
        if tools_after:
            return AIMessage(content='[m|neutral|温和|2|处理好了] 好啦，记忆步骤已确认完成。')
        return AIMessage(content='[m|happy|轻快|3|收到] 你好呀，我正在陪你聊着呢。')

    async def ainvoke(self, messages):
        return self.invoke(messages)

    async def astream(self, messages):
        user_txt, tools_after = self._last_turn(messages)
        if '记住' in user_txt and not tools_after:
            yield AIMessageChunk(
                content='',
                tool_calls=[{'id': 'e2e_mem_1', 'name': 'save_memory', 'args': {'fact': '用户对海鲜严重过敏'}}],
            )
            return
        if tools_after:
            yield AIMessageChunk(content='[m|neutral|温和|2|处理好了] 好啦，记忆步骤已确认完成。')
            return
        if '慢速流式' in user_txt:
            yield AIMessageChunk(content='[m|neutral|平静|2|慢慢说] 慢速第一段……')
            for _ in range(18):
                await asyncio.sleep(0.15)
            yield AIMessageChunk(content='不应出现的迟到尾巴。')
            return
        if '第二句' in user_txt:
            yield AIMessageChunk(content='[m|happy|轻快|3|覆盖成功] 新回复已稳妥覆盖旧流。')
            return
        if '令牌续期' in user_txt:
            yield AIMessageChunk(content='[m|happy|笃定|3|无感续期] 过期 Token 已无感续期并返回回答。')
            return
        yield AIMessageChunk(content='[m|happy|温和|2|欢迎] 你好呀，我是星汐，随时陪你聊天。')


def _prepare_e2e_data():
    media_default = Path(settings.MEDIA_ROOT) / 'user' / 'photos' / 'default.png'
    media_default.parent.mkdir(parents=True, exist_ok=True)
    src_default = BACKEND_DIR / 'media' / 'user' / 'photos' / 'default.png'
    if src_default.exists():
        shutil.copy2(src_default, media_default)

    call_command('migrate', verbosity=0)
    v1 = Voice.objects.create(name='星汐标准音色', voice_id='longanyang')
    Voice.objects.create(name='夜色定制音色', voice_id='cosyvoice-v3-flash-e2e')
    call_command('seed_demo_data', skip_index=True, verbosity=0)

    user = User.objects.create_user(username='e2e_tester', password='StrongPass!2026')
    profile = UserProfile.objects.create(user=user, profile='E2E 账号')
    Character.objects.create(
        author=profile,
        name='测试自建角色',
        profile='用于验证音色选择与无感续期的自定义角色。',
        voice=v1,
        photo='user/photos/default.png',
        background_image='user/photos/default.png',
        persona_spec={'style_mode': 'companion', 'tone': ['温和']},
    )


def main():
    port = os.getenv('E2E_PORT', '18765')
    _prepare_e2e_data()
    ckpt_conn = sqlite3.connect(str(_TMP_PATH / 'checkpoints.sqlite3'), check_same_thread=False)
    from langgraph.checkpoint.sqlite import SqliteSaver
    saver = SqliteSaver(ckpt_conn)
    saver.setup()

    from web.chat_safety import check_unsafe_user_input
    check_unsafe_user_input('你好，在吗')

    stub_llm = _E2EStreamingModel()
    with patch.object(chat_graph_mod, 'get_checkpointer', return_value=saver), \
         patch.object(chat_graph_mod, 'ChatOpenAI', return_value=stub_llm):
        from django.core.management import execute_from_command_line
        execute_from_command_line(['manage.py', 'runserver', '--noreload', f'127.0.0.1:{port}'])


if __name__ == '__main__':
    main()
