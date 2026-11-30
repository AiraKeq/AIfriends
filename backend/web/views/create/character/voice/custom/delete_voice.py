"""删除复刻过的音色。"""
import os

import requests
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.models.character import Voice


def _headers():
    return {
        'Authorization': f"Bearer {os.getenv('DASHSCOPE_API_KEY')}",
        'Content-Type': 'application/json',
    }


def delete_voice(voice_id):
    payload = {
        'model': 'voice-enrollment',
        'input': {
            'action': 'delete_voice',
            'voice_id': voice_id,
        },
    }
    response = requests.post(
        os.getenv('VOICE_URL'),
        headers=_headers(),
        json=payload,
        timeout=60,
    )
    return response.json()


class DeleteVoiceView(APIView):
    """POST /api/create/character/voice/custom/delete/  {voice_id}

    阿里云删掉之后，本地 Voice 表里对应那条也要清 —— 否则下拉里会留一个
    点下去就报错的死音色。
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        voice_id = (request.data.get('voice_id') or '').strip()
        if not voice_id:
            return Response({'result': '缺少 voice_id'}, status=status.HTTP_400_BAD_REQUEST)

        if not os.getenv('DASHSCOPE_API_KEY'):
            return Response(
                {'result': '还没配 DASHSCOPE_API_KEY'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            raw = delete_voice(voice_id)
        except Exception as exc:  # noqa: BLE001
            return Response({'result': f'删除失败：{exc}'})

        Voice.objects.filter(voice_id=voice_id).delete()
        return Response({'result': 'success', 'raw': raw})
