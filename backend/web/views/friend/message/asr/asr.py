import os
import struct
import base64

import requests
from django.conf import settings
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.auth import is_guest_user
from web.models.friend import FriendMessage


def pcm_to_wav(pcm_data, sample_rate=16000):
    """前端送的是裸 PCM（16 位、单声道、16kHz），包上 WAV 头再交给识别接口。

    为什么不在前端转：
      WebAudio 能直接出 PCM，WAV 头只是 44 字节，后端拼一下最省事；
      前端拿不到录音的时长/采样率时，自己拼容易写错。
    """
    byte_rate = sample_rate * 2
    header = b'RIFF' + struct.pack('<I', 36 + len(pcm_data)) + b'WAVE'
    header += b'fmt ' + struct.pack('<IHHIIHH', 16, 1, 1, sample_rate, byte_rate, 2, 16)
    header += b'data' + struct.pack('<I', len(pcm_data))
    return header + pcm_data


class ASRView(APIView):
    """POST /api/friend/message/asr/asr/

    接收前端 VAD 切出来的 PCM，转成 WAV 交给识别接口，返回纯文本。
    识别失败要给出人能看懂的 `result`，前端会把原文吞掉而不是崩掉。
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        if is_guest_user(request.user):
            max_total_turns = getattr(settings, 'DEMO_MAX_TURNS', 5) * 3
            if FriendMessage.objects.filter(friend__me__user=request.user).count() >= max_total_turns:
                return Response({'result': '游客语音试玩次数已达上限，欢迎登录后继续使用'}, status=429)
        audio = request.FILES.get('audio')
        if not audio:
            return Response({'result': '音频不存在'})
        if audio.size > 2 * 16000 * 60 or audio.size % 2:
            return Response({'result': '音频需为不超过60秒的16kHz单声道16位PCM'}, status=400)

        try:
            text = transcribe_pcm(audio.read())
        except Exception:
            return Response({'result': '语音识别暂时不可用，请稍后重试'}, status=502)
        return Response({
            'result': 'success',
            'text': text,
        })


def transcribe_pcm(pcm_data):
    """DashScope Qwen ASR使用WAV Data URI；其他供应商需显式配置。"""
    wav_data = pcm_to_wav(pcm_data)
    provider = os.getenv('ASR_PROVIDER', 'dashscope').strip().lower()
    if provider == 'dashscope':
        key = os.getenv('DASHSCOPE_API_KEY', '')
        if not key:
            raise RuntimeError('ASR not configured')
        response = requests.post(
            os.getenv('DASHSCOPE_ASR_URL', 'https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions'),
            headers={'Authorization': f'Bearer {key}'},
            json={'model': os.getenv('ASR_MODEL', 'qwen3-asr-flash'),
                  'messages': [{'role': 'user', 'content': [{'type': 'input_audio', 'input_audio': {
                      'data': 'data:audio/wav;base64,' + base64.b64encode(wav_data).decode('ascii'),
                  }}]}], 'stream': False, 'asr_options': {'enable_itn': True}},
            timeout=(10, 45),
        )
        response.raise_for_status()
        text = response.json()['choices'][0]['message']['content']
    elif provider == 'openai_compatible':
        url, key = os.getenv('ASR_URL', ''), os.getenv('ASR_API_KEY', '')
        if not url or not key:
            raise RuntimeError('ASR not configured')
        response = requests.post(url, headers={'Authorization': f'Bearer {key}'},
                                 files={'file': ('voice.wav', wav_data, 'audio/wav')}, timeout=(10, 45))
        response.raise_for_status()
        text = response.json().get('text')
    else:
        raise ValueError('Unknown ASR provider')
    if not isinstance(text, str) or not text.strip():
        raise ValueError('Empty transcript')
    return text.strip()
