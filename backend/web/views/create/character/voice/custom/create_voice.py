"""声音复刻：把一段参考音频变成可用的 voice_id。

★ 和教程的差别 ★
  教程读的是 API_KEY，因为它全部走阿里云；
  本项目的 API_KEY 是 DeepSeek 的，所以这里单独用 DASHSCOPE_API_KEY。

★ 音频怎么传 ★
  不要求公网可访问 —— 阿里云的 url 字段接受 Base64 Data URI：
      data:audio/wav;base64,....
  所以前端上传的文件在后端转一下就行，不需要先传到 OSS。
"""
import base64
import os

import requests
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

# cosyvoice-v3-flash 是教程用的目标模型；换别的改这里
TARGET_MODEL = 'cosyvoice-v3-flash'


def _headers():
    return {
        'Authorization': f"Bearer {os.getenv('DASHSCOPE_API_KEY')}",
        'Content-Type': 'application/json',
    }


def create_voice(voice_url, prefix, target_model=TARGET_MODEL):
    """调阿里云 voice-enrollment 创建音色。

    @param voice_url    公网 URL 或 base64 data URI
    @param prefix       音色名前缀：只能英文数字，最多 10 个字符
    @param target_model 复刻的目标模型（cosyvoice-v3-flash / cosyvoice-v3-plus）
    @returns 阿里云原始响应 dict
    """
    payload = {
        'model': 'voice-enrollment',
        'input': {
            'action': 'create_voice',
            'target_model': target_model,
            'prefix': prefix,
            'url': voice_url,
        },
    }
    response = requests.post(
        os.getenv('VOICE_URL'),
        headers=_headers(),
        json=payload,
        timeout=120,
    )
    return response.json()


class CreateVoiceView(APIView):
    """POST /api/create/character/voice/custom/create/

    表单：audio=<音频文件>，prefix=<音色前缀>
    返回：{result, voice_id, raw}
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not os.getenv('DASHSCOPE_API_KEY'):
            return Response(
                {'result': '还没配 DASHSCOPE_API_KEY，无法复刻'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        audio = request.FILES.get('audio')
        if not audio:
            return Response({'result': '音频不存在'}, status=status.HTTP_400_BAD_REQUEST)

        prefix = ''.join(
            c for c in (request.data.get('prefix') or 'aifriends') if c.isalnum()
        )[:10] or 'aifriends'
        mime = audio.content_type or 'audio/wav'
        b64 = base64.b64encode(audio.read()).decode()
        data_uri = f'data:{mime};base64,{b64}'

        try:
            raw = create_voice(data_uri, prefix)
        except Exception as exc:  # noqa: BLE001
            return Response({'result': f'复刻失败：{exc}'})

        voice_id = (raw.get('output') or {}).get('voice_id')
        if not voice_id:
            return Response({
                'result': '复刻失败',
                'detail': raw,
            })

        return Response({
            'result': 'success',
            'voice_id': voice_id,
            'raw': raw,
        })
