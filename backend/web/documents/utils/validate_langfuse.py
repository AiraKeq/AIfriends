"""Verify the production callback with an isolated synthetic chat and cloud readback.

Run from backend: ../.venv/Scripts/python.exe -m web.documents.utils.validate_langfuse
    --execute --output ../tmp/langfuse_<unique-name>
Credentials are read from the normal project configuration and never written to evidence.
"""
import argparse
import hashlib
import importlib.metadata
import json
import logging
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def safe_error(exc):
    return {'type': type(exc).__name__, 'http_status': getattr(exc, 'status_code', None)}


def redact_credentials(value):
    """The SDK's readback metadata contains public_key; never archive it."""
    serialized = json.dumps(value, ensure_ascii=False)
    for name, credential in os.environ.items():
        if any(part in name.upper() for part in ('KEY', 'SECRET', 'TOKEN', 'PASSWORD')) and len(credential) > 8:
            serialized = serialized.replace(credential, '[REDACTED]')
    return json.loads(serialized)


def read_observations(client, trace_id):
    """Read this exact trace only, respecting the v2 API's cursor pagination."""
    rows, cursor = [], None
    for _ in range(10):
        page = client.api.observations.get_many(
            trace_id=trace_id, cursor=cursor, limit=100,
            fields='basic,usage,model,metadata,trace_context,io',
            request_options={'timeout_in_seconds': 15, 'max_retries': 0},
        )
        rows.extend(item.model_dump(by_alias=True, mode='json') for item in page.data)
        cursor = page.meta.cursor
        if not cursor:
            return rows
    raise RuntimeError('Observation page budget exceeded')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not args.execute:
        parser.error('Use --execute to send one synthetic chat to configured providers')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise RuntimeError('Use a fresh directory; existing evidence is never overwritten')
    # SDK logs can contain credential identifiers or HTTP responses. Evidence is
    # deliberately restricted to safe status, exact synthetic IDs and token counts.
    logging.disable(logging.CRITICAL)
    result = {
        'created_at': datetime.now(timezone.utc).isoformat(),
        'synthetic_data_only': True,
        'isolated_database': True,
        'scope': 'production chat graph + LangChain callback; no ASR/TTS/resume/summary',
        'sdk_version': importlib.metadata.version('langfuse'),
        'status': 'started',
    }
    write_json(output / 'results.json', result)
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    os.environ.update(CHAT_OUTPUT_TOKEN_LIMIT='128', MAX_TOOL_ROUNDS='2')
    from django.conf import settings
    settings.DATABASES['default']['NAME'] = str(output / 'session.sqlite3')
    settings.MEDIA_ROOT = str(output / 'media')
    import django
    django.setup()
    from django.core.management import call_command
    call_command('migrate', verbosity=0)
    from django.contrib.auth.models import User
    from web.models.user import UserProfile
    from web.models.character import Character
    from web.models.friend import Friend
    from web.models.prompt import SystemPrompt
    from web.models.knowledge import ChatTraceLog
    from web.views.friend.message.chat import graph, service
    from langfuse import get_client

    graph.CHECKPOINT_DB = output / 'checkpoints.sqlite3'
    graph.DOCS_DIR = output / 'documents'
    graph.DOCS_DIR.mkdir()
    callbacks = graph.build_langfuse_callbacks()
    if not callbacks:
        result.update(status='callbacks_unavailable')
        write_json(output / 'results.json', result)
        return 1
    client = get_client(public_key=os.environ['LANGFUSE_PUBLIC_KEY'].strip())
    try:
        result['auth_check'] = bool(client.auth_check())
    except Exception as exc:
        result.update(status='authentication_failed', error=safe_error(exc))
        write_json(output / 'results.json', result)
        print(json.dumps(result, ensure_ascii=False), flush=True)
        return 1
    if not result['auth_check']:
        result.update(status='authentication_failed')
        write_json(output / 'results.json', result)
        return 1
    print('Langfuse authentication passed; running synthetic production graph', flush=True)

    # These are new tables in the isolated database, never the project's user DB.
    SystemPrompt.objects.all().delete()
    SystemPrompt.objects.create(title='回复', prompt='你是合成验收助手，只进行无隐私的链路测试。')
    user = User.objects.create_user(username='synthetic_langfuse_acceptance')
    profile = UserProfile.objects.create(user=user)
    character = Character.objects.create(author=profile, name='合成云端验收角色',
                                         profile='仅用于合成验收，无真实个人资料。',
                                         knowledge_scope='exclusive')
    friend = Friend.objects.create(me=profile, character=character)
    model_factory = graph.ChatOpenAI
    graph.ChatOpenAI = lambda **kw: model_factory(**{**kw, 'max_retries': 0, 'timeout': 30})
    original_invoke, calls = graph.invoke_chat_model, [0]

    def bounded_invoke(*a, **kw):
        calls[0] += 1
        if calls[0] > 3:
            raise RuntimeError('Synthetic model call budget exceeded')
        return original_invoke(*a, **kw)

    graph.invoke_chat_model = bounded_invoke
    query = '你好，这是合成验收。请只回复“云端链路验证完成”，不需要查询资料或保存记忆。'
    try:
        t0 = time.perf_counter()
        response = service.run_bot_chat(friend, query)
        row = ChatTraceLog.objects.get(friend=friend, stage='chat')
        trace_id = row.langfuse_trace_id
        result.update(
            model_calls=calls[0], elapsed_ms=round((time.perf_counter() - t0) * 1000, 2),
            answer=response['content'], interrupted=bool(response['interrupt']),
            local_trace={
                'id': row.pk, 'turn_id': str(row.turn_id), 'langfuse_trace_id': trace_id,
                'input_tokens': row.input_tokens, 'output_tokens': row.output_tokens,
                'total_tokens': row.total_tokens, 'usage_complete': row.usage_complete,
                'model_responses': row.model_responses,
            },
            code_sha256={str(Path(p).relative_to(settings.BASE_DIR)): hashlib.sha256(Path(p).read_bytes()).hexdigest()
                         for p in (graph.__file__, service.__file__)},
        )
        if not re.fullmatch(r'[0-9a-f]{32}', trace_id):
            result.update(status='missing_trace_id')
            write_json(output / 'results.json', result)
            return 1
        result['trace_url'] = client.get_trace_url(trace_id=trace_id)
        client.flush()
        result['status'] = 'awaiting_cloud_readback'
        write_json(output / 'results.json', result)
        print('Synthetic chat complete; reading back exact trace ' + trace_id, flush=True)
        polls = []
        for attempt in range(12):
            observations = read_observations(client, trace_id)
            generations = [o for o in observations if o.get('type') == 'GENERATION']
            polls.append({'attempt': attempt + 1, 'observations': len(observations),
                          'generations': len(generations)})
            if len(generations) >= row.model_responses and all(o.get('endTime') for o in generations):
                break
            time.sleep(5)
        # Preserve the exact synthetic observations; no other traces are queried.
        write_json(output / 'cloud_observations.json', redact_credentials(observations))
        total = sum(int((o.get('usageDetails') or {}).get('total', 0)) for o in generations)
        checks = {
            'trace_id_matches': bool(observations) and all(o.get('traceId') == trace_id for o in observations),
            'generation_count_matches': len(generations) == row.model_responses == calls[0],
            'token_total_matches': total == row.total_tokens and total > 0,
            'user_matches': any(o.get('userId') == str(user.pk) for o in observations),
            'session_matches': any(o.get('sessionId') == f'friend-{friend.pk}' for o in observations),
            'turn_matches': any((o.get('metadata') or {}).get('turn_id') == str(row.turn_id) for o in observations),
            'tags_match': any('aifriends' in (o.get('tags') or []) and
                              f'char:{character.pk}' in (o.get('tags') or []) for o in observations),
            'answer_returned': bool(response['content']) and not response['interrupt'],
        }
        result.update(status='passed' if all(checks.values()) else 'readback_mismatch',
                      checks=checks, polls=polls, cloud_observation_count=len(observations),
                      cloud_generation_count=len(generations), cloud_total_tokens=total)
    except Exception as exc:
        result.update(status='failed', model_calls=calls[0], error=safe_error(exc))
    finally:
        client.flush()
        write_json(output / 'results.json', result)
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    return 0 if result['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
