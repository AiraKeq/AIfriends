"""只复验真实验收暴露的时序问题；独立诊断结果不覆盖12题保留集。"""
import argparse
import asyncio
import hashlib
import json
import os
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    if (output/'results.json').exists():
        raise RuntimeError('Evidence already exists')
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    os.environ['CHAT_OUTPUT_TOKEN_LIMIT'] = '384'
    os.environ['MAX_TOOL_ROUNDS'] = '3'
    os.environ['LANGFUSE_PUBLIC_KEY'] = ''
    os.environ['LANGFUSE_SECRET_KEY'] = ''
    from django.conf import settings
    settings.DATABASES['default']['NAME'] = str(source/'session.sqlite3')
    settings.MEDIA_ROOT = str(source/'media')
    settings.ALLOWED_HOSTS = ['testserver']
    settings.API_THROTTLE_ENABLED = False
    import django
    django.setup()
    from django.db import connections
    from rest_framework.test import APIRequestFactory, force_authenticate
    from web.models.friend import Friend, FriendMessage
    from web.models.character import Character
    from web.models.knowledge import ChatTraceLog
    from web.models.user import UserProfile
    from web.chat_cancellation import ChatRun
    from web.views.friend.message.chat import graph, chat, service
    from web.views.friend.message.memory.update import update_memory
    from web.documents.utils.validate_real_chain import dump, percentiles

    graph.DOCS_DIR = source/'documents'
    graph.CHECKPOINT_DB = output/'checkpoints.sqlite3'
    chat._DEBUG_LOG = output/'tts.log'
    profile = UserProfile.objects.select_related('user').get(user__username='synthetic_acceptance')
    character = Character.objects.get(name='纸鸢试验站')
    original = graph.ChatOpenAI
    graph.ChatOpenAI = lambda **kw: original(**{**kw, 'max_retries': 0})
    invoke, counter, guard = graph.invoke_chat_model, [0], threading.Lock()
    def counted(*a, **kw):
        with guard:
            counter[0] += 1
            if counter[0] > 26:
                raise RuntimeError('Diagnostic model budget exceeded')
        return invoke(*a, **kw)
    graph.invoke_chat_model = counted
    friends = [Friend.objects.create(me=profile, character=character) for _ in range(9)]
    results = []
    def request(label, friend_id, message):
        friend = Friend.objects.select_related('character__voice', 'me__user').get(pk=friend_id)
        req = APIRequestFactory().post('/api/friend/message/chat/', {'friend_id': friend.pk, 'message': message}, format='json')
        force_authenticate(req, user=profile.user)
        t0, answer, events = time.perf_counter(), '', []
        first_text = first_audio = last_text = None
        try:
            response = chat.MessageChatView.as_view()(req)
            for raw in response.streaming_content:
                frame = raw.decode() if isinstance(raw, bytes) else raw
                at = round((time.perf_counter()-t0)*1000, 2)
                if frame.strip() == 'data: [DONE]':
                    events.append({'at_ms': at, 'event': 'done'})
                elif frame.startswith('data: '):
                    item = json.loads(frame[6:])
                    if item.get('content'):
                        first_text = first_text if first_text is not None else at
                        last_text = at
                        answer += item['content']
                    if item.get('audio'):
                        first_audio = first_audio if first_audio is not None else at
                        item['audio'] = '<audio frame>'
                    events.append({'at_ms': at, **item})
            response.close()
            result = {'id': label, 'friend_id': friend_id, 'answer': answer, 'events': events,
                      'first_text_ms': first_text, 'first_audio_ms': first_audio, 'last_text_ms': last_text,
                      'total_ms': round((time.perf_counter()-t0)*1000, 2)}
        except Exception as exc:
            result = {'id': label, 'friend_id': friend_id, 'error_type': type(exc).__name__}
        with guard:
            results.append(result)
            dump(output/'results.json', results)
        print(label, result.get('first_text_ms'), result.get('first_audio_ms'), result.get('total_ms'), flush=True)
        connections.close_all()
        return result

    for index, approve in enumerate((False, True)):
        friend = friends[index]
        result = request(f'memory_{approve}', friend.pk, '请记住这个合成偏好：我喜欢纸鸢蓝色。')
        result['resume'] = service.resume_friend_chat(Friend.objects.select_related('me__user', 'character').get(pk=friend.pk), approve)
        result['saved_memory'] = Friend.objects.get(pk=friend.pk).memory
        result['stages'] = list(ChatTraceLog.objects.filter(friend=friend).values('turn_id','stage','total_tokens','usage_complete'))
        result['stages'] = [{**r, 'turn_id': str(r['turn_id'])} for r in result['stages']]
        dump(output/'results.json', results)

    # 使用闲聊长回答确保生成足够长度；不将诊断题计入保留集。
    request('long_answer', friends[2].pk, '请给我写一封200字的鼓励信，用三段话，不要调用资料检索，不涉及我个人的新事实。')
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(request, f'concurrency4_{i}', friends[i+3].pk,
                               '纸鸢试验站的接入端口是多少？请只回答端口和简短来源。') for i in range(4)]
        for future in futures:
            future.result()

    friend = friends[7]
    app, inputs, config, thread = service.prepare_chat_run(friend, '请写一封200字的鼓励信。')
    run = ChatRun()
    stream = chat.MessageChatView().event_stream(app, inputs, config, friend, inputs['messages'][-1].content, run=run)
    cancelled = None
    for frame in stream:
        if '"content"' in frame:
            cancelled = time.perf_counter()
            run.cancel()
            break
    stream.close()
    lock = graph.get_thread_lock(thread)
    released = lock.acquire(timeout=3)
    if released:
        lock.release()
    cancellation = {'cancel_to_generator_close_ms': (time.perf_counter()-cancelled)*1000 if cancelled else None,
                    'cancel_to_lock_ms': (run.lock_released_at-cancelled)*1000 if cancelled and run.lock_released_at else None,
                    'lock_released': released, 'tts_task_cleared': run.tts_task is None}
    dump(output/'cancellation.json', cancellation)

    # 真实摘要调用计入同一轮，使用纯合成消息。
    friend = friends[8]
    turn_id = uuid.uuid4()
    FriendMessage.objects.create(friend=friend, turn_id=turn_id, user_message='这是一次合成摘要验收。', input='', output='合成对话完成。')
    t0 = time.perf_counter()
    updated = update_memory(friend, turn_id=turn_id)
    rows = list(ChatTraceLog.objects.filter(friend=friend).values('stage','total_tokens','usage_complete','turn_id'))
    dump(output/'summary_stage.json', {'updated': updated, 'latency_ms': (time.perf_counter()-t0)*1000,
                                      'rows': [{**r, 'turn_id': str(r['turn_id'])} for r in rows]})
    parallel = [r for r in results if r['id'].startswith('concurrency4_')]
    dump(output/'summary.json', {'model_calls': counter[0]+1, 'langfuse': '待配置',
         'concurrency4': {k: percentiles([r.get(k) for r in parallel]) for k in ['first_text_ms','first_audio_ms','total_ms']},
         'cancellation': cancellation,
         'code_sha256': {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(graph.__file__), Path(chat.__file__)]}})


if __name__ == '__main__':
    main()
