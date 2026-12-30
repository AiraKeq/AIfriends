import base64
import hashlib
import io
import logging
import secrets
import threading
from django.core.cache import cache
from PIL import Image, ImageDraw, ImageFont
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from web.redis_client import get_redis_client, get_redis_error_types, redis_key

logger = logging.getLogger(__name__)
_LOCK = threading.Lock()
_CAPTCHA_TTL_SECONDS = 300
_GETDEL_LUA = """
local v = redis.call('GET', KEYS[1])
if v then
    redis.call('DEL', KEYS[1])
end
return v
"""


def _consume_captcha_redis(client, full_key: str) -> str | None:
    if hasattr(client, 'getdel'):
        raw = client.getdel(full_key)
    else:
        raw = client.eval(_GETDEL_LUA, 1, full_key)
    if raw is None:
        return None
    if isinstance(raw, bytes):
        return raw.decode('utf-8', errors='replace')
    return str(raw)


def validate_captcha(challenge_id, answer):
    if not isinstance(challenge_id, str) or not isinstance(answer, str):
        return False
    key = 'registration-captcha:' + challenge_id[:100]
    expected = None
    client = get_redis_client()
    handled_by_redis = False
    if client is not None:
        try:
            expected = _consume_captcha_redis(client, redis_key(key))
            handled_by_redis = True
        except get_redis_error_types() as exc:
            logger.warning('Redis 验证码消费异常，降级到本地 cache: %s', exc)
    if not handled_by_redis:
        with _LOCK:
            expected = cache.get(key)
            cache.delete(key)
    actual = hashlib.sha256(answer.strip().upper().encode()).hexdigest()
    return bool(expected and secrets.compare_digest(expected, actual))


class RegistrationCaptchaView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        code = ''.join(secrets.choice('23456789ABCDEFGHJKLMNPQRSTUVWXYZ') for _ in range(5))
        challenge_id = secrets.token_urlsafe(24)
        key = 'registration-captcha:' + challenge_id
        code_hash = hashlib.sha256(code.encode()).hexdigest()
        client = get_redis_client()
        stored_in_redis = False
        if client is not None:
            try:
                client.setex(redis_key(key), _CAPTCHA_TTL_SECONDS, code_hash)
                stored_in_redis = True
            except get_redis_error_types() as exc:
                logger.warning('Redis 验证码写入异常，降级到本地 cache: %s', exc)
        if not stored_in_redis:
            cache.set(key, code_hash, timeout=_CAPTCHA_TTL_SECONDS)
        image = Image.new('RGB', (180, 64), '#f1f5f9')
        draw = ImageDraw.Draw(image)
        try:
            font = ImageFont.truetype('DejaVuSans.ttf', 30)
        except OSError:
            font = ImageFont.load_default(size=30)
        for _ in range(10):
            draw.line((secrets.randbelow(180), secrets.randbelow(64), secrets.randbelow(180), secrets.randbelow(64)), fill='#94a3b8')
        for index, letter in enumerate(code):
            draw.text((12 + 32 * index, 10 + secrets.randbelow(7)), letter, fill='#0f172a', font=font)
        output = io.BytesIO()
        image.save(output, format='PNG')
        response = Response({'challenge_id': challenge_id, 'image': 'data:image/png;base64,' + base64.b64encode(output.getvalue()).decode(), 'expires_in': 300})
        response['Cache-Control'] = 'no-store'
        return response
