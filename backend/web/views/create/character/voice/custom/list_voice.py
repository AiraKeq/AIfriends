"""列出已经复刻过的音色。"""
import os

import requests
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView


def _headers():
    return {
        'Authorization': f"Bearer {os.getenv('DASHSCOPE_API_KEY')}",
        'Content-Type': 'application/json',
    }


def list_voice():
    payload = {
        'model': 'voice-enrollment',
        'input': {
            'action': 'list_voice',
            'page_size': 100,
            'page_index': 0,
        },
    }
    response = requests.post(
        os.getenv('VOICE_URL'),
        headers=_headers(),
        json=payload,
        timeout=60,
    )
    return response.json()


class ListVoiceView(APIView):
    """GET /api/create/character/voice/custom/list/"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not os.getenv('DASHSCOPE_API_KEY'):
            return Response(
                {'result': '还没配 DASHSCOPE_API_KEY'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            raw = list_voice()
        except Exception as exc:  # noqa: BLE001
            return Response({'result': f'查询失败：{exc}'})

        voices = (raw.get('output') or {}).get('voice_list') or []
        # 只把前端需要的字段挑出来，原始结构太大
        simplified = [
            {
                'voice_id': v.get('voice_id'),
                'prefix': v.get('prefix'),
                'target_model': v.get('target_model'),
                'gmt_create': v.get('gmt_create'),
            }
            for v in voices
        ]
        return Response({
            'result': 'success',
            'voices': simplified,
            'raw': raw,
        })
