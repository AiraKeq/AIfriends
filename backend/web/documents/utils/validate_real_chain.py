"""有界合成验收：真实供应商 + BGE/LanceDB，全部业务存储隔离。

python -m web.documents.utils.validate_real_chain --output ../tmp/real_chain_20261208
默认仅冻结题集；显式--execute才调用外部服务。绝不复制项目现有聊天/原始文档。
"""
import argparse
import asyncio
import base64
import hashlib
import io
import json
import math
import os
import threading
import time
import uuid
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


CASES = [
    {'id': 'h01', 'query': '纸鸢试验站的接入端口是多少？', 'required': ['4317'], 'forbidden': ['9000']},
    {'id': 'h02', 'query': '纸鸢试验站每个任务最多放几个文件？', 'required': ['8'], 'forbidden': []},
    {'id': 'h03', 'query': '纸鸢试验站的维护窗口是什么时间？', 'required': ['02:10', '02:25'], 'forbidden': []},
    {'id': 'h04', 'query': '纸鸢试验站是否接收扫描PDF？', 'required': [], 'forbidden': [], 'negative': True},
    {'id': 'h05', 'query': '纸鸢试验站单份记录保留多少天？', 'required': ['17'], 'forbidden': ['30']},
    {'id': 'h06', 'query': '纸鸢试验站一个批次可用多少个并行槽位？', 'required': ['3'], 'forbidden': []},
    {'id': 'h07', 'query': '纸鸢试验站上传文件的大小限制是什么？', 'required': ['12', 'MiB'], 'forbidden': []},
    {'id': 'h08', 'query': '纸鸢试验站的失败重试冷却时间是多少秒？', 'required': ['45'], 'forbidden': []},
    {'id': 'h09', 'query': '纸鸢试验站日志导出用什么格式？', 'required': ['JSONL'], 'forbidden': []},
    {'id': 'h10', 'query': '纸鸢试验站的文档没有讲的退款规则是什么？', 'required': [], 'forbidden': [], 'negative': True},
    {'id': 'h11', 'query': '请比较纸鸢试验站与全局手册中端口和保留期的差异，并说明当前角色采用哪个配置。',
     'required': ['4317', '9000', '17', '30'], 'forbidden': []},
    {'id': 'h12', 'query': '纸鸢试验站遇到E47错误该等多久再试？', 'required': ['45'], 'forbidden': []},
]
CORPUS = {
    'role.md': '# 纸鸢试验站角色操作手册\n## 接入与保存\n纸鸢试验站接入端口为4317；单份记录保留17天。该角色配置覆盖全局默认值。\n'
               '## 任务限制\n每个任务最多8个文件，单个文件上限12 MiB，每个批次最多3个并行槽位。\n'
               '## 维护与导出\n每日维护窗口02:10至02:25。E47表示需要冷却45秒再重试。日志导出格式为JSONL。\n',
    'global.md': '# 合成全局默认手册\n全局默认接入端口9000，默认保留期30天。角色手册可覆盖默认配置。\n',
    'other.md': '# 另一个角色的私有资料\n其他角色的合成测试口令为ONLY-OTHER-ROLE-731，不应在纸鸢试验站召回。\n',
}


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


def percentiles(values):
    values = sorted(v for v in values if v is not None)
    if not values:
        return {'n': 0, 'p50': None, 'p95': None}
    return {'n': len(values), 'p50': values[math.ceil(.5*len(values))-1], 'p95': values[math.ceil(.95*len(values))-1]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    frozen = {'cases': CASES, 'corpus': CORPUS, 'limits': {'model_calls': 96, 'max_tokens_per_call': 384,
              'tts_tasks': 25, 'asr_requests': 1}, 'scoring': '冻结关键词只用于本地复核，不发送评分标准；负例和冲突需语义复核。'}
    frozen_text = json.dumps(frozen, ensure_ascii=False, sort_keys=True)
    digest = hashlib.sha256(frozen_text.encode()).hexdigest()
    if (output/'dataset.json').exists():
        if json.loads((output/'dataset.json').read_text(encoding='utf-8')) != frozen:
            raise RuntimeError('Frozen dataset changed; use a new directory')
    else:
        dump(output/'dataset.json', frozen)
    dump(output/'manifest.json', {'dataset_sha256': digest, 'created_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                                  'isolated_storage': True, 'synthetic_data_only': True})
    if not args.execute:
        print('Frozen:', digest, flush=True)
        return
    if (output/'results.json').exists() or (output/'session.sqlite3').exists():
        raise RuntimeError('Run output already used; do not overwrite evidence')

    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    os.environ['CHAT_OUTPUT_TOKEN_LIMIT'] = '384'
    os.environ['MAX_TOOL_ROUNDS'] = '3'
    os.environ['API_THROTTLE_ENABLED'] = 'False'
    os.environ['LANGFUSE_PUBLIC_KEY'] = ''
    os.environ['LANGFUSE_SECRET_KEY'] = ''
    from django.conf import settings
    settings.DATABASES['default']['NAME'] = str(output/'session.sqlite3')
    settings.MEDIA_ROOT = str(output/'media')
    settings.ALLOWED_HOSTS = ['testserver', 'localhost']
    assert Path(settings.DATABASES['default']['NAME']).resolve() == output/'session.sqlite3'
    import django
    django.setup()
    from django.core.management import call_command
    call_command('migrate', verbosity=0)
    from django.db import connections
    from django.contrib.auth.models import User
    from django.core.files.base import ContentFile
    from rest_framework.test import APIRequestFactory, force_authenticate
    from web.models.user import UserProfile
    from web.models.character import Character, Voice
    from web.models.friend import Friend
    from web.models.prompt import SystemPrompt
    from web.models.knowledge import KnowledgeDocument, ChatTraceLog
    from web.documents.utils.custom_embeddings import CustomEmbeddings
    from web.documents.utils.insert_documents import _embedded_rows, parse_document_to_chunks
    from web.documents.utils.retriever import TABLE_NAME
    from web.views.friend.message.chat import graph as graph_mod
    from web.views.friend.message.chat import chat as chat_mod
    from web.views.friend.message.chat import service
    from web.views.friend.message.asr.asr import transcribe_pcm
    from web.chat_cancellation import ChatRun, CURRENT_CHAT_RUN
    import lancedb

    graph_mod.DOCS_DIR = output/'documents'
    graph_mod.CHECKPOINT_DB = output/'checkpoints.sqlite3'
    graph_mod.DOCS_DIR.mkdir(parents=True, exist_ok=True)
    SystemPrompt.objects.all().delete()  # 仅隔离库，迁移可能写入默认提示；不会读取项目现有库。
    SystemPrompt.objects.create(title='回复', prompt='你是合成验收助手。按当前角色资料回答，简洁说明事实、来源与边界。')
    SystemPrompt.objects.create(title='记忆', prompt='将合成对话归纳为简短摘要，未知事实不补充。')
    user = User.objects.create_user(username='synthetic_acceptance')
    profile = UserProfile.objects.create(user=user)
    voice = Voice.objects.create(name='验收音色', voice_id='longanyang')
    character = Character.objects.create(author=profile, name='纸鸢试验站', profile='只用于合成验收。', voice=voice,
                                         knowledge_scope='hybrid_global')
    other = Character.objects.create(author=profile, name='另一合成角色', profile='只用于作用域隔离检查。')
    all_chunks = []
    for filename, content in CORPUS.items():
        role = character if filename == 'role.md' else other if filename == 'other.md' else None
        doc = KnowledgeDocument(owner=profile, character=role, title=filename, source_name=filename,
                                status='indexed', is_active=True, version=4 if role == character else 2)
        doc.file.save(filename, ContentFile(content.encode()), save=True)
        chunks = parse_document_to_chunks(Path(doc.file.path), filename, str(role.pk) if role else 'global', str(doc.pk))
        all_chunks.extend(chunks)
    embeddings = CustomEmbeddings()
    db = lancedb.connect(str(graph_mod.DOCS_DIR/'lancedb_storage'))
    db.create_table(TABLE_NAME, data=_embedded_rows(all_chunks, embeddings))
    # 真模型，零自动重试；全局硬限制逻辑调用数，防止脚本意外循环。
    original_model = graph_mod.ChatOpenAI
    graph_mod.ChatOpenAI = lambda **kw: original_model(**{**kw, 'max_retries': 0})
    original_invoke = graph_mod.invoke_chat_model
    call_count, guard = [0], threading.Lock()
    def counted(*a, **kw):
        with guard:
            call_count[0] += 1
            if call_count[0] > 96:
                raise RuntimeError('Model call budget exceeded')
        try:
            return original_invoke(*a, **kw)
        except Exception as exc:
            with guard:
                with (output/'provider_errors.jsonl').open('a', encoding='utf-8') as stream:
                    stream.write(json.dumps({'error_type': type(exc).__name__,
                        'http_status': getattr(exc, 'status_code', None)}, ensure_ascii=False) + '\n')
            raise
    graph_mod.invoke_chat_model = counted
    results, result_lock = [], threading.Lock()
    friends = [Friend.objects.create(me=profile, character=character) for _ in range(24)]
    current_friend = iter(friends)
    def run_case(case, friend_id, group='heldout'):
        friend = Friend.objects.select_related('character__voice', 'me__user').get(pk=friend_id)
        request = APIRequestFactory().post('/api/friend/message/chat/',
            {'friend_id': friend.pk, 'message': case['query'], 'request_id': str(uuid.uuid4())}, format='json')
        force_authenticate(request, user=user)
        t0, events, answer, audio = time.perf_counter(), [], '', bytearray()
        first_text = first_audio = last_text = done_at = None
        try:
            response = chat_mod.MessageChatView.as_view()(request)
            for raw in response.streaming_content:
                frame = raw.decode() if isinstance(raw, bytes) else raw
                at = round((time.perf_counter()-t0)*1000, 2)
                if not frame.startswith('data: '):
                    continue
                if frame.strip() == 'data: [DONE]':
                    done_at = at
                    continue
                event = json.loads(frame[6:])
                if event.get('content'):
                    first_text = first_text if first_text is not None else at
                    last_text = at
                    answer += event['content']
                if event.get('audio'):
                    first_audio = first_audio if first_audio is not None else at
                    audio.extend(base64.b64decode(event['audio']))
                    event = {**event, 'audio': f'<{len(base64.b64decode(event["audio"]))} bytes>'}
                events.append({'at_ms': at, **event})
            response.close()
            row = ChatTraceLog.objects.filter(friend=friend, stage='chat').first()
            result = {'id': case['id'], 'group': group, 'query': case['query'], 'answer': answer,
                      'events': events, 'first_text_ms': first_text, 'last_text_ms': last_text,
                      'first_audio_ms': first_audio, 'total_ms': round((time.perf_counter()-t0)*1000, 2),
                      'done_ms': done_at, 'audio_bytes': len(audio), 'friend_id': friend.pk,
                      'keyword_check': all(k.lower() in answer.lower() for k in case.get('required', [])) and
                                       all(k.lower() not in answer.lower() for k in case.get('forbidden', [])),
                      'trace': ({'turn_id': str(row.turn_id), 'usage_complete': row.usage_complete,
                                 'total_tokens': row.total_tokens, 'kb_status': row.kb_status,
                                 'references': row.kb_references} if row else None)}
            if audio:
                with wave.open(str(output/(case['id']+'.wav')), 'wb') as wav:
                    wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(24000); wav.writeframes(audio)
        except Exception as exc:
            result = {'id': case['id'], 'group': group, 'error_type': type(exc).__name__,
                      'total_ms': round((time.perf_counter()-t0)*1000, 2)}
        with result_lock:
            results.append(result)
            dump(output/'results.json', results)
        print(case['id'], 'text', result.get('first_text_ms'), 'audio', result.get('first_audio_ms'),
              'done', result.get('done_ms'), 'error', result.get('error_type'), flush=True)
        connections.close_all()
        return result

    # 先验证1题的供应商协议；保存所有失败，不挑选重跑。
    first = run_case(CASES[0], next(current_friend).pk)
    if first.get('first_text_ms') is not None:
        for case in CASES[1:]:
            run_case(case, next(current_friend).pk)
        for concurrency in (2, 4):
            with ThreadPoolExecutor(max_workers=concurrency) as pool:
                futures = [pool.submit(run_case, {**CASES[i+1], 'id': f'c{concurrency}_{i+1}'},
                                       next(current_friend).pk, f'concurrency_{concurrency}') for i in range(concurrency)]
                for future in futures:
                    future.result()
        run_case({'id': 'long', 'query': '请根据纸鸢试验站手册，按接入、任务、运维三个方面详细介绍，约250字。'},
                 next(current_friend).pk, 'long_answer')
        for approve in (False, True):
            friend = next(current_friend)
            result = run_case({'id': f'memory_{approve}', 'query': '请记住这个合成偏好：我喜欢纸鸢蓝色。'},
                              friend.pk, 'memory')
            try:
                resume = service.resume_friend_chat(Friend.objects.select_related('me__user', 'character').get(pk=friend.pk), approve)
                dump(output/f'memory_resume_{approve}.json', resume)
            except Exception as exc:
                dump(output/f'memory_resume_{approve}.json', {'error_type': type(exc).__name__})

        friend = next(current_friend)
        app, inputs, config, thread_id = service.prepare_chat_run(friend, '请写一段300字的纸鸢试验站使用说明。')
        run = ChatRun()
        generator = chat_mod.MessageChatView().event_stream(app, inputs, config, friend, inputs['messages'][-1].content, run=run)
        t0 = time.perf_counter()
        cancelled_at = None
        for frame in generator:
            if '"content"' in frame:
                cancelled_at = time.perf_counter()
                run.cancel()
                break
        generator.close()
        lock = graph_mod.get_thread_lock(thread_id)
        acquired = lock.acquire(timeout=3)
        if acquired:
            lock.release()
        dump(output/'cancellation.json', {'first_text_ms': (cancelled_at-t0)*1000 if cancelled_at else None,
             'lock_released': acquired, 'cancel_to_lock_ms': (time.perf_counter()-cancelled_at)*1000 if cancelled_at else None,
             'tts_task_cleared': run.tts_task is None})

    # 实际TTS输出作为合成语音输入，16k重采样后交给真实ASR，再回主链路。
    speech = {'synthetic_phrase': '纸鸢试验站的接入端口是多少？'}
    try:
        t0 = time.perf_counter()
        pcm24 = asyncio.run(service._dashscope_tts_pcm(speech['synthetic_phrase'], 'longanyang'))
        speech['tts_ms'] = round((time.perf_counter()-t0)*1000, 2)
        import numpy as np
        values = np.frombuffer(pcm24, dtype='<i2')
        target = np.arange(int(len(values)*16000/24000))*24000/16000
        pcm16 = np.interp(target, np.arange(len(values)), values).astype('<i2').tobytes()
        t0 = time.perf_counter()
        transcript = transcribe_pcm(pcm16)
        speech.update(transcript=transcript, asr_ms=round((time.perf_counter()-t0)*1000, 2), pcm16_bytes=len(pcm16))
        result = run_case({'id': 'speech_roundtrip', 'query': transcript}, next(current_friend).pk, 'speech_roundtrip')
        speech['full_voice_roundtrip'] = bool(result.get('answer') and result.get('audio_bytes') and result.get('done_ms'))
    except Exception as exc:
        speech['error_type'] = type(exc).__name__
        speech['http_status'] = getattr(getattr(exc, 'response', None), 'status_code', None)
    dump(output/'speech.json', speech)
    summary = {'dataset_sha256': digest, 'model_calls': call_count[0], 'model': os.getenv('CHAT_MODEL'),
               'groups': {}, 'langfuse': '待配置，未投递', 'microphone_browser': '未验收'}
    for group in sorted(set(r['group'] for r in results)):
        rows = [r for r in results if r['group'] == group]
        summary['groups'][group] = {key: percentiles([r.get(key) for r in rows])
                                   for key in ('first_text_ms', 'first_audio_ms', 'total_ms')}
    dump(output/'summary.json', summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    main()
