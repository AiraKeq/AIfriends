import base64
import hashlib
import io
import secrets
import threading
from django.core.cache import cache
from PIL import Image, ImageDraw, ImageFont
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

_LOCK = threading.Lock()


def validate_captcha(challenge_id, answer):
    if not isinstance(challenge_id, str) or not isinstance(answer, str):
        return False
    key = 'registration-captcha:' + challenge_id[:100]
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
        cache.set('registration-captcha:' + challenge_id, hashlib.sha256(code.encode()).hexdigest(), timeout=300)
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
