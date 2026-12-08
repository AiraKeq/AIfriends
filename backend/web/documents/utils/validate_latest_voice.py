"""最后一次最新代码语音验收：既有合成WAV -> ASR视图 -> 聊天视图 -> TTS。"""
import hashlib
import json
import os
import time
import wave
from pathlib import Path


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    if (output/'results.json').exists():
        raise RuntimeError('Evidence exists')
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    os.environ.update(CHAT_OUTPUT_TOKEN_LIMIT='384', MAX_TOOL_ROUNDS='3', LANGFUSE_PUBLIC_KEY='', LANGFUSE_SECRET_KEY='')
    from django.conf import settings
    settings.DATABASES['default']['NAME'] = str(source/'session.sqlite3')
    settings.MEDIA_ROOT = str(source/'media')
    settings.ALLOWED_HOSTS = ['testserver']
    settings.API_THROTTLE_ENABLED = False
    import django
    django.setup()
    import numpy as np
    from django.core.files.uploadedfile import SimpleUploadedFile
    from rest_framework.test import APIRequestFactory, force_authenticate
    from web.models.user import UserProfile
    from web.models.friend import Friend
    from web.models.character import Character
    from web.models.knowledge import ChatTraceLog
    from web.views.friend.message.chat import graph, chat
    from web.views.friend.message.asr.asr import ASRView
    from web.documents.utils.validate_real_chain import dump

    graph.DOCS_DIR = source/'documents'
    graph.CHECKPOINT_DB = output/'checkpoints.sqlite3'
    chat._DEBUG_LOG = output/'tts.log'
    original = graph.ChatOpenAI
    graph.ChatOpenAI = lambda **kw: original(**{**kw, 'max_retries': 0})
    invoke, calls = graph.invoke_chat_model, [0]
    def counted(*a, **kw):
        calls[0] += 1
        if calls[0] > 4:
            raise RuntimeError('Final model budget exceeded')
        return invoke(*a, **kw)
    graph.invoke_chat_model = counted
    profile = UserProfile.objects.select_related('user').get(user__username='synthetic_acceptance')
    friend = Friend.objects.create(me=profile, character=Character.objects.get(name='纸鸢试验站'))
    with wave.open(str(source/'h01.wav'), 'rb') as wav:
        source_rate = wav.getframerate()
        values = np.frombuffer(wav.readframes(wav.getnframes()), dtype='<i2')
    target = np.arange(int(len(values)*16000/source_rate))*source_rate/16000
    pcm = np.interp(target, np.arange(len(values)), values).astype('<i2').tobytes()
    factory = APIRequestFactory()
    req = factory.post('/api/friend/message/asr/asr/', {'audio': SimpleUploadedFile('synthetic.pcm', pcm)})
    force_authenticate(req, user=profile.user)
    t0 = time.perf_counter()
    response = ASRView.as_view()(req)
    result = {'synthetic_audio': True, 'asr_status': response.status_code,
              'asr_ms': round((time.perf_counter()-t0)*1000, 2), 'asr': response.data}
    if response.status_code != 200 or response.data.get('result') != 'success':
        dump(output/'results.json', result)
        return
    query = '以下为合成语音识别结果，请只核对其中的接入端口并简短引用当前资料：' + response.data['text']
    req = factory.post('/api/friend/message/chat/', {'friend_id': friend.pk, 'message': query}, format='json')
    force_authenticate(req, user=profile.user)
    t0, events, answer = time.perf_counter(), [], ''
    text_at = audio_at = None
    response = chat.MessageChatView.as_view()(req)
    for raw in response.streaming_content:
        frame = raw.decode() if isinstance(raw, bytes) else raw
        at = round((time.perf_counter()-t0)*1000, 2)
        if frame.strip() == 'data: [DONE]':
            events.append({'at_ms': at, 'event': 'done'})
        elif frame.startswith('data: '):
            item = json.loads(frame[6:])
            if item.get('content'):
                text_at = text_at if text_at is not None else at
                answer += item['content']
            if item.get('audio'):
                audio_at = audio_at if audio_at is not None else at
                item['audio'] = '<audio frame>'
            events.append({'at_ms': at, **item})
    response.close()
    trace = ChatTraceLog.objects.filter(friend=friend).first()
    result.update(answer=answer, events=events, first_text_ms=text_at, first_audio_ms=audio_at,
                  model_calls=calls[0], chat_total_ms=round((time.perf_counter()-t0)*1000, 2),
                  usage_complete=trace.usage_complete if trace else None,
                  references=trace.kb_references if trace else [],
                  code_sha256={str(Path(p)): hashlib.sha256(Path(p).read_bytes()).hexdigest()
                               for p in [graph.__file__, chat.__file__]})
    dump(output/'results.json', result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('events','code_sha256','references')}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
