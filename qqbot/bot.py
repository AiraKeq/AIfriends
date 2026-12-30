import asyncio
import json
import logging
import os
import time
from pathlib import Path

import httpx
import websockets
from dotenv import load_dotenv

try:
    import redis as _redis_pkg
    from redis.exceptions import RedisError as _RedisError
except ImportError:  # pragma: no cover - 未安装 redis 时自动降级到本地状态文件
    _redis_pkg = None
    _RedisError = OSError

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env', override=False)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
)
logger = logging.getLogger('aifriends.qqbot')

NAPCAT_WS_URL = os.getenv('NAPCAT_WS_URL', 'ws://127.0.0.1:3001').strip()
NAPCAT_TOKEN = os.getenv('NAPCAT_TOKEN', '').strip()
AIFRIENDS_API_BASE = os.getenv('AIFRIENDS_API_BASE', 'http://127.0.0.1:8000').strip().rstrip('/')
AIFRIENDS_WEB_URL = (
    os.getenv('AIFRIENDS_WEB_URL')
    or os.getenv('PUBLIC_WEB_URL')
    or next(
        (origin.strip() for origin in os.getenv('DJANGO_CORS_ORIGINS', '').split(',')
         if origin.strip() and 'localhost' not in origin and '127.0.0.1' not in origin),
        '',
    )
    or 'https://lorrie.ltd'
).strip().rstrip('/')
BIND_PAGE_URL = f'{AIFRIENDS_WEB_URL}/user/profile/'
BOT_API_SECRET = os.getenv('BOT_API_SECRET', '').strip()
ADMIN_QQ_IDS = {
    item.strip() for item in os.getenv('ADMIN_QQ_IDS', '').split(',') if item.strip()
}

YES_WORDS = {'好', '好的', '好啊', '行', '嗯', '是', '可以', '记住', '记下', '记下来', '确认', '同意', 'yes', 'y', 'ok'}
NO_WORDS = {'不', '不用', '不用了', '算了', '不要', '别', '别记', '否', '拒绝', 'no', 'n'}

QQBOT_STATE_FILE = Path(
    os.getenv('QQBOT_STATE_FILE') or (Path(__file__).resolve().with_name('.qqbot_state.json'))
)
QQBOT_CONFIRM_TTL_SECONDS = 1800
_BOT_REDIS_ERRORS = (_RedisError, OSError)
_BOT_REDIS_CACHE: dict[str, object] = {'url': '', 'client': None}
_CONFIRM_EXPIRIES: dict[str, float] = {}


def _get_bot_redis():
    url = os.getenv('REDIS_URL', '').strip()
    if not url or _redis_pkg is None:
        return None
    if _BOT_REDIS_CACHE.get('url') == url and _BOT_REDIS_CACHE.get('client') is not None:
        return _BOT_REDIS_CACHE['client']
    try:
        client = _redis_pkg.Redis.from_url(
            url,
            decode_responses=True,
            socket_connect_timeout=1.5,
            socket_timeout=1.5,
            health_check_interval=30,
        )
    except Exception as exc:
        logger.warning('初始化 QQ Bot Redis 客户端失败，降级到本地状态文件：%s', exc)
        return None
    _BOT_REDIS_CACHE['url'] = url
    _BOT_REDIS_CACHE['client'] = client
    return client


def _confirm_redis_key(user_id: str) -> str:
    prefix = os.getenv('REDIS_KEY_PREFIX', 'aifriends').strip() or 'aifriends'
    return f'{prefix}:qqbot:confirm:{user_id}'


def _is_local_confirm_expired(user_id: str) -> bool:
    exp = _CONFIRM_EXPIRIES.get(str(user_id))
    return exp is not None and exp <= time.time()


def _load_pending_confirms() -> dict[str, dict]:
    try:
        if QQBOT_STATE_FILE.exists():
            if QQBOT_STATE_FILE.stat().st_mtime + QQBOT_CONFIRM_TTL_SECONDS <= time.time():
                return {}
            data = json.loads(QQBOT_STATE_FILE.read_text(encoding='utf-8'))
            if isinstance(data, dict):
                return {str(k): v for k, v in data.items() if isinstance(v, dict)}
    except Exception as exc:
        logger.warning('读取 QQ Bot 确认状态失败，忽略旧缓存：%s', exc)
    return {}


def _save_pending_confirms(state: dict[str, dict]) -> None:
    try:
        QQBOT_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = QQBOT_STATE_FILE.with_suffix('.json.tmp')
        tmp_path.write_text(json.dumps(state, ensure_ascii=False), encoding='utf-8')
        os.replace(tmp_path, QQBOT_STATE_FILE)
    except Exception as exc:
        logger.warning('持久化 QQ Bot 确认状态失败：%s', exc)


pending_memory_confirm: dict[str, dict] = _load_pending_confirms()


def set_pending_confirm(user_id: str, payload: dict) -> None:
    uid = str(user_id)
    stored = dict(payload)
    pending_memory_confirm[uid] = stored
    _CONFIRM_EXPIRIES[uid] = time.time() + QQBOT_CONFIRM_TTL_SECONDS
    _save_pending_confirms(pending_memory_confirm)
    client = _get_bot_redis()
    if client is not None:
        try:
            client.setex(
                _confirm_redis_key(uid),
                QQBOT_CONFIRM_TTL_SECONDS,
                json.dumps(stored, ensure_ascii=False),
            )
        except _BOT_REDIS_ERRORS as exc:
            logger.warning('写入 Redis QQ Bot 确认态失败，已落盘本地 JSON：%s', exc)


def get_pending_confirm(user_id: str) -> dict | None:
    uid = str(user_id)
    client = _get_bot_redis()
    if client is not None:
        try:
            raw = client.get(_confirm_redis_key(uid))
            if raw is None:
                _CONFIRM_EXPIRIES.pop(uid, None)
                if uid in pending_memory_confirm:
                    pending_memory_confirm.pop(uid, None)
                    _save_pending_confirms(pending_memory_confirm)
                return None
            parsed = json.loads(raw.decode('utf-8') if isinstance(raw, bytes) else raw)
            if isinstance(parsed, dict):
                pending_memory_confirm[uid] = parsed
                _CONFIRM_EXPIRIES[uid] = time.time() + QQBOT_CONFIRM_TTL_SECONDS
                return parsed
            return None
        except _BOT_REDIS_ERRORS as exc:
            logger.warning('读取 Redis QQ Bot 确认态失败，回退本地状态：%s', exc)
        except (ValueError, TypeError) as exc:
            logger.warning('解析 Redis QQ Bot 确认态失败：%s', exc)

    if _is_local_confirm_expired(uid):
        _CONFIRM_EXPIRIES.pop(uid, None)
        if pending_memory_confirm.pop(uid, None) is not None:
            _save_pending_confirms(pending_memory_confirm)
        return None
    return pending_memory_confirm.get(uid)


def pop_pending_confirm(user_id: str) -> dict | None:
    uid = str(user_id)
    remote_payload = None
    client = _get_bot_redis()
    if client is not None:
        key = _confirm_redis_key(uid)
        try:
            if hasattr(client, 'getdel'):
                raw = client.getdel(key)
            else:
                raw = client.get(key)
                client.delete(key)
            if raw is not None:
                parsed = json.loads(raw.decode('utf-8') if isinstance(raw, bytes) else raw)
                if isinstance(parsed, dict):
                    remote_payload = parsed
        except (_BOT_REDIS_ERRORS, ValueError, TypeError) as exc:
            logger.warning('弹出 Redis QQ Bot 确认态失败：%s', exc)

    expired = _is_local_confirm_expired(uid)
    _CONFIRM_EXPIRIES.pop(uid, None)
    existed = pending_memory_confirm.pop(uid, None)
    if existed is not None:
        _save_pending_confirms(pending_memory_confirm)
        if expired:
            existed = None
    return remote_payload if remote_payload is not None else existed


def extract_plain_text(message) -> str:
    if isinstance(message, str):
        return message.strip()
    if isinstance(message, list):
        parts = []
        for seg in message:
            if isinstance(seg, dict) and seg.get('type') == 'text':
                parts.append(str((seg.get('data') or {}).get('text') or ''))
        return ''.join(parts).strip()
    return ''


async def send_private_msg(ws, user_id: str, text: str = '', audio_base64: str | None = None):
    if audio_base64:
        await ws.send(json.dumps({
            'action': 'send_private_msg',
            'params': {
                'user_id': int(user_id),
                'message': [
                    {'type': 'record', 'data': {'file': f'base64://{audio_base64}'}},
                ],
            },
        }, ensure_ascii=False))
        return
    if text:
        await ws.send(json.dumps({
            'action': 'send_private_msg',
            'params': {
                'user_id': int(user_id),
                'message': text,
            },
        }, ensure_ascii=False))


async def api_request(client: httpx.AsyncClient, method: str, path: str, **kwargs):
    headers = kwargs.pop('headers', {})
    headers['X-Bot-Secret'] = BOT_API_SECRET
    resp = await client.request(
        method,
        f'{AIFRIENDS_API_BASE}{path}',
        headers=headers,
        timeout=90.0,
        **kwargs,
    )
    try:
        data = resp.json()
    except Exception:
        data = {'result': 'error', 'message': f'后端返回非 JSON（HTTP {resp.status_code}）'}
    return resp.status_code, data


_CHAT_GUIDE_LINES = (
    '1. 开始聊天：直接发文字，就会和当前角色对话（记忆确认提示时回「记住」或「不用」）',
    '2. 查/换角色：先发 /角色列表 查看可用角色，再发 /切换 角色名（例：/切换 大肥鱼）',
    '3. 语音模式：发 /语音 on 开启语音回复（仅发语音条）；发 /语音 off 恢复文字回复',
    '4. 长期记忆：发 /记忆 查看已记住的信息；发 /清空记忆 清空当前角色记忆',
    '5. 绑定状态：发 /状态 查看已绑账号、当前角色和语音开关',
    '6. 指令菜单：随时发 /指令 或 /帮助 查看本操作说明',
)


def _admin_command_lines() -> list[str]:
    return [
        '',
        '【管理员指令】',
        '/待审核 — 查看待审批申请',
        '/通过 <QQ号> [备注] — 审批通过（例：/通过 2478765067）',
        '/拒绝 <QQ号> [备注] — 拒绝申请',
        '/停用 <QQ号> [备注] — 停用已有权限',
    ]


def build_help_text(is_admin: bool) -> str:
    lines = [
        '【AIFriends QQ 助手操作指令】',
        f'绑定账号：先打开 {BIND_PAGE_URL} 登录并生成绑定码，再私聊发 /绑定 <绑定码>（例：/绑定 A1B2C3D4）或 /绑定 <用户名> <密码>',
        '',
        '【日常使用】',
        *_CHAT_GUIDE_LINES,
    ]
    if is_admin:
        lines.extend(_admin_command_lines())
    return '\n'.join(lines)


def build_approved_welcome_text(
    username: str,
    *,
    already_bound: bool = False,
    is_admin: bool = False,
    active_character: str | None = None,
) -> str:
    header = (
        f'你的 QQ 已通过审核并绑定账号 {username}，可以直接开始聊天。'
        if already_bound
        else f'你的 AIFriends（{username}）QQ 私聊权限已审核通过！'
    )
    lines = [header]
    if active_character:
        lines.append(f'当前默认角色：{active_character}（直接发消息即可开始对话）')
    lines.extend(['', '【常用交互指令】', *_CHAT_GUIDE_LINES])
    if is_admin:
        lines.extend(_admin_command_lines())
    return '\n'.join(lines)


async def handle_bind_command(ws, client: httpx.AsyncClient, user_id: str, args: list[str]):
    if len(args) == 1:
        payload = {'qq_id': user_id, 'code': args[0]}
    elif len(args) >= 2:
        payload = {'qq_id': user_id, 'username': args[0], 'password': ' '.join(args[1:])}
    else:
        await send_private_msg(
            ws,
            user_id,
            f'请先前往网站生成绑定码：{BIND_PAGE_URL}\n'
            '（登录后在「编辑资料 -> QQ 机器人绑定」点击「生成绑定码」），然后私聊发送：\n'
            '/绑定 <网站绑定码>\n'
            '或直接验证账号：\n'
            '/绑定 <AIFriends用户名> <密码>',
        )
        return

    status_code, data = await api_request(client, 'POST', '/api/bot/bind/apply/', json=payload)
    if status_code == 200 and data.get('result') == 'already_approved':
        msg = build_approved_welcome_text(
            data.get('username') or '',
            already_bound=True,
            is_admin=user_id in ADMIN_QQ_IDS,
            active_character=data.get('active_character'),
        )
    else:
        msg = data.get('message') or '申请处理异常'
    await send_private_msg(ws, user_id, msg)

    if status_code == 200 and data.get('result') == 'success' and data.get('status') == 'pending':
        notice = (
            f'【新的 QQ 绑定申请】\n'
            f'QQ号：{user_id}\n'
            f'AIFriends 账号：{data.get("username")}\n'
            f'校验方式：{data.get("verify_method")}\n'
            f'回复：/通过 {user_id} 或 /拒绝 {user_id}'
        )
        for admin_qq in ADMIN_QQ_IDS:
            if admin_qq != user_id:
                await send_private_msg(ws, admin_qq, notice)


async def handle_admin_command(
    ws,
    client: httpx.AsyncClient,
    admin_qq: str,
    cmd: str,
    args: list[str],
):
    action_map = {
        '/待审核': 'list_pending',
        '/通过': 'approve',
        '/拒绝': 'reject',
        '/停用': 'revoke',
    }
    action = action_map[cmd]
    payload = {'admin_qq_id': admin_qq, 'action': action}
    if action != 'list_pending':
        if not args:
            await send_private_msg(ws, admin_qq, f'用法：{cmd} <目标QQ号> [备注]')
            return
        payload['target_qq_id'] = args[0]
        if len(args) > 1:
            payload['note'] = ' '.join(args[1:])

    status_code, data = await api_request(client, 'POST', '/api/bot/admin/review/', json=payload)
    if status_code != 200 or data.get('result') != 'success':
        await send_private_msg(ws, admin_qq, data.get('message') or '审批操作失败')
        return

    if action == 'list_pending':
        pending = data.get('pending') or []
        if not pending:
            await send_private_msg(ws, admin_qq, '当前没有待审核的 QQ 绑定申请。')
            return
        lines = ['【待审核申请列表】']
        for item in pending:
            lines.append(
                f'- QQ: {item["qq_id"]} | 账号: {item["username"]} '
                f'| {item["verify_method"]} | {item["create_time"]}'
            )
        await send_private_msg(ws, admin_qq, '\n'.join(lines))
        return

    target_qq = data['qq_id']
    username = data['username']
    status_display = data['status_display']
    await send_private_msg(ws, admin_qq, f'已处理：QQ {target_qq}（{username}）-> {status_display}')

    if action == 'approve':
        await send_private_msg(
            ws,
            target_qq,
            build_approved_welcome_text(
                username,
                already_bound=False,
                is_admin=target_qq in ADMIN_QQ_IDS,
                active_character=data.get('active_character'),
            ),
        )
    elif action == 'reject':
        await send_private_msg(
            ws,
            target_qq,
            '你的 QQ 私聊绑定申请未通过管理员审核，暂时请使用 AIFriends 网页端。',
        )


async def handle_user_command(
    ws,
    client: httpx.AsyncClient,
    user_id: str,
    cmd: str,
    args: list[str],
):
    if cmd == '/状态':
        code, data = await api_request(client, 'GET', '/api/bot/status/', params={'qq_id': user_id})
        if code != 200:
            await send_private_msg(ws, user_id, data.get('message') or '查询失败')
            return
        tts_text = '开启' if data.get('tts_enabled') else '关闭'
        await send_private_msg(
            ws,
            user_id,
            f'账号：{data.get("username")}\n'
            f'当前角色：{data.get("active_character") or "未选择"}\n'
            f'语音回复：{tts_text}',
        )
        return

    if cmd == '/角色列表':
        code, data = await api_request(client, 'GET', '/api/bot/characters/', params={'qq_id': user_id})
        if code != 200:
            await send_private_msg(ws, user_id, data.get('message') or '获取角色失败')
            return
        chars = data.get('characters') or []
        if not chars:
            await send_private_msg(ws, user_id, '网站内暂无角色，请先在 AIFriends 网页端创建。')
            return
        lines = ['【可用角色列表】']
        for c in chars:
            tag = ' [当前]' if c.get('is_active') else (' [好友]' if c.get('is_friend') else '')
            lines.append(f'{c["id"]}. {c["name"]}（作者：{c["author"]}）{tag}')
        lines.append('\n发送：/切换 <ID或角色名>')
        await send_private_msg(ws, user_id, '\n'.join(lines))
        return

    if cmd == '/切换':
        if not args:
            await send_private_msg(ws, user_id, '用法：/切换 <角色ID或角色名>')
            return
        pop_pending_confirm(user_id)
        code, data = await api_request(
            client,
            'POST',
            '/api/bot/switch/',
            json={'qq_id': user_id, 'target': ' '.join(args)},
        )
        if code != 200:
            await send_private_msg(ws, user_id, data.get('message') or '切换失败')
            return
        await send_private_msg(ws, user_id, f'已切换到角色「{data["character_name"]}」，直接发消息即可聊天。')
        return

    if cmd in ('/记忆', '/清空记忆'):
        action = 'clear' if cmd == '/清空记忆' else 'get'
        if action == 'clear':
            pop_pending_confirm(user_id)
        code, data = await api_request(
            client,
            'POST',
            '/api/bot/memory/',
            json={'qq_id': user_id, 'action': action},
        )
        if code != 200:
            await send_private_msg(ws, user_id, data.get('message') or '操作失败')
            return
        if action == 'clear':
            await send_private_msg(ws, user_id, data.get('message'))
        else:
            await send_private_msg(
                ws,
                user_id,
                f'【{data.get("character_name")} 长期记忆】\n{data.get("memory")}',
            )
        return

    if cmd in ('/语音', '/语言'):
        flag = (args[0].lower() if args else '')
        if flag not in ('on', 'off', '开', '关'):
            await send_private_msg(ws, user_id, '用法：/语音 on 或 /语音 off')
            return
        enabled = flag in ('on', '开')
        code, data = await api_request(
            client,
            'POST',
            '/api/bot/tts/',
            json={'qq_id': user_id, 'enabled': enabled},
        )
        if code != 200:
            await send_private_msg(ws, user_id, data.get('message') or '设置失败')
            return
        status_text = (
            '已开启语音条回复（仅发送语音，不再附带文字）。'
            if data.get('tts_enabled')
            else '已关闭语音条回复。'
        )
        await send_private_msg(ws, user_id, status_text)


async def handle_chat(ws, client: httpx.AsyncClient, user_id: str, text: str):
    pending = get_pending_confirm(user_id)
    if pending is not None:
        normalized = text.strip().lower().rstrip('。.!！~')
        if normalized in YES_WORDS:
            approve = True
        elif normalized in NO_WORDS:
            approve = False
        else:
            fact = pending.get('fact', '')
            await send_private_msg(
                ws,
                user_id,
                f'正在等待你确认是否记住：「{fact}」\n请回复「记住」或「不用」。',
            )
            return

        pop_pending_confirm(user_id)
        code, data = await api_request(
            client,
            'POST',
            '/api/bot/chat/resume/',
            json={'qq_id': user_id, 'approve': approve},
        )
        if code != 200:
            await send_private_msg(ws, user_id, data.get('message') or '恢复对话失败')
            return
        if data.get('interrupt'):
            set_pending_confirm(user_id, data['interrupt'])
        reply = data.get('content') or ('已记住。' if approve else '好的，不会保存。')
        await send_private_msg(ws, user_id, reply, data.get('audio_base64'))
        return

    code, data = await api_request(
        client,
        'POST',
        '/api/bot/chat/',
        json={'qq_id': user_id, 'message': text},
    )
    if code != 200:
        await send_private_msg(ws, user_id, data.get('message') or '对话失败')
        return

    interrupt_payload = data.get('interrupt')
    reply = (data.get('content') or '').strip()
    if interrupt_payload:
        set_pending_confirm(user_id, interrupt_payload)
        if not reply:
            reply = f'是否需要我记住这件事：「{interrupt_payload.get("fact", "")}」？（请回复「记住」或「不用」）'

    if reply or data.get('audio_base64'):
        await send_private_msg(ws, user_id, reply, data.get('audio_base64'))


MAX_QUEUED_PER_USER = max(1, int(os.getenv('QQBOT_MAX_QUEUED_PER_USER', '2')))
_USER_LOCKS: dict[str, asyncio.Lock] = {}
_USER_QUEUE_DEPTH: dict[str, int] = {}


async def _dispatch_locked_message(ws, client: httpx.AsyncClient, user_id: str, text: str):
    if text.startswith('/'):
        parts = text.split()
        cmd = parts[0]
        args = parts[1:]

        if cmd == '/绑定':
            await handle_bind_command(ws, client, user_id, args)
            return
        if cmd in ('/待审核', '/通过', '/拒绝', '/停用'):
            await handle_admin_command(ws, client, user_id, cmd, args)
            return
        if cmd in ('/状态', '/角色列表', '/切换', '/记忆', '/清空记忆', '/语音', '/语言'):
            await handle_user_command(ws, client, user_id, cmd, args)
            return

    await handle_chat(ws, client, user_id, text)


async def dispatch_event(ws, client: httpx.AsyncClient, event: dict):
    if event.get('post_type') != 'message' or event.get('message_type') != 'private':
        return
    if str(event.get('user_id') or '') == str(event.get('self_id') or ''):
        return

    user_id = str(event.get('user_id') or '').strip()
    text = extract_plain_text(event.get('message'))
    if not user_id or not text:
        return

    if text.startswith('/'):
        cmd = text.split()[0]
        if cmd.lower() in ('/指令', '/帮助', '/help', '/菜单', '/commands'):
            await send_private_msg(ws, user_id, build_help_text(user_id in ADMIN_QQ_IDS))
            return

    pending_depth = _USER_QUEUE_DEPTH.get(user_id, 0)
    if pending_depth >= MAX_QUEUED_PER_USER:
        await send_private_msg(ws, user_id, '上一条消息还在回复中，请稍等片刻再发～')
        return

    _USER_QUEUE_DEPTH[user_id] = pending_depth + 1
    lock = _USER_LOCKS.get(user_id)
    if lock is None:
        lock = asyncio.Lock()
        _USER_LOCKS[user_id] = lock
    try:
        async with lock:
            await _dispatch_locked_message(ws, client, user_id, text)
    finally:
        remaining = _USER_QUEUE_DEPTH.get(user_id, 1) - 1
        if remaining <= 0:
            _USER_QUEUE_DEPTH.pop(user_id, None)
            if not lock.locked():
                _USER_LOCKS.pop(user_id, None)
        else:
            _USER_QUEUE_DEPTH[user_id] = remaining


async def run_bot():
    if not BOT_API_SECRET:
        raise RuntimeError('请先在 .env 中设置 BOT_API_SECRET')

    headers = {}
    if NAPCAT_TOKEN:
        headers['Authorization'] = f'Bearer {NAPCAT_TOKEN}'

    backoff = 2
    async with httpx.AsyncClient() as client:
        while True:
            try:
                logger.info('正在连接 NapCat OneBot WS: %s', NAPCAT_WS_URL)
                async with websockets.connect(
                    NAPCAT_WS_URL,
                    additional_headers=headers or None,
                    ping_interval=20,
                    ping_timeout=20,
                    max_size=None,
                ) as ws:
                    logger.info('NapCat OneBot WS 连接成功')
                    backoff = 2
                    async for raw in ws:
                        try:
                            event = json.loads(raw)
                        except Exception:
                            continue
                        if isinstance(event, dict) and 'post_type' in event:
                            asyncio.create_task(dispatch_event(ws, client, event))
            except Exception as exc:
                logger.warning('WS 连接断开 (%s)，%d 秒后重连...', exc, backoff)
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 30)


if __name__ == '__main__':
    asyncio.run(run_bot())
