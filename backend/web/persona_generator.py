"""基于 Humanizer-zh 聊天去 AI 味规范，为新建/修改角色自动生成并校准 persona_spec。"""
from __future__ import annotations

import json
import os
import sys
import threading
from types import SimpleNamespace

from django.db import close_old_connections
from langchain_core.messages import HumanMessage

from web.chat_runtime import provider_request_options
from web.persona import normalize_persona_spec, resolve_style_mode


def _env(*names: str, default: str = '') -> str:
    for name in names:
        val = (os.getenv(name) or '').strip()
        if val:
            return val
    return default


def _is_test_runtime() -> bool:
    if (os.getenv('TESTING') or '').strip().lower() in ('1', 'true', 'yes'):
        return True
    return len(sys.argv) > 1 and sys.argv[1] == 'test'


def _build_generator_llm():
    api_key = _env('API_KEY', 'DEEPSEEK_API_KEY')
    base = _env('API_BASE', 'DEEPSEEK_BASE_URL', default='https://api.deepseek.com/v1')
    model = _env('CHAT_MODEL', 'DEEPSEEK_MODEL', default='deepseek-chat')
    if not api_key and '11434' not in base:
        return None
    if '11434' in base:
        from langchain_ollama import ChatOllama
        return ChatOllama(
            model=model,
            base_url=base.rstrip('/').removesuffix('/v1'),
            temperature=0.4,
            num_predict=512,
        )
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(
        model=model,
        openai_api_key=api_key,
        openai_api_base=base,
        temperature=0.5,
        max_tokens=512,
        timeout=15,
        max_retries=0,
        **provider_request_options(base, model),
    )


def _strip_code_fence(text: str) -> str:
    raw = (text or '').strip()
    if raw.startswith('```'):
        lines = raw.splitlines()
        if lines:
            lines = lines[1:]
        if lines and lines[-1].strip().startswith('```'):
            lines = lines[:-1]
        raw = '\n'.join(lines).strip()
    return raw


def generate_persona_spec(
    name: str,
    profile: str,
    *,
    style_mode_override: str = '',
    llm_client=None,
) -> dict:
    """根据角色名与简介生成并经 Humanizer-zh 去 AI 味校准的结构化 persona_spec。"""
    clean_name = (name or '').strip()
    clean_profile = (profile or '').strip()
    stub = SimpleNamespace(name=clean_name, profile=clean_profile, persona_spec={})
    explicit_mode = (style_mode_override or '').strip().lower()
    style_mode = explicit_mode if explicit_mode in ('advisor', 'companion') else resolve_style_mode(stub)

    llm = llm_client or _build_generator_llm()
    if llm is None or not clean_profile:
        return {'style_mode': style_mode}

    if style_mode == 'advisor':
        style_requirement = (
            '这是一个【知识顾问/专业答疑型】角色：需要说话实在、口语自然、重点清楚，不要端官方客服架子，也别假装是用户同公司同事。'
            'examples 里给 3 组问答示范：既包含把技术/规则讲明白的口语回答，也包含“没查到就直说没看到，不敢乱给你编/我就不乱说了”的边界示例。'
        )
    else:
        style_requirement = (
            '这是一个【日常陪伴/熟人聊天型】角色：记住人之间的交流是带有情感的，生硬短词只会体现出冷漠。'
            '除非角色简介明确设定了毒舌/话少/傲娇性格，否则默认应当温暖体贴、用带人情味的舒展自然口语（如“啊/吧/其实/挺不错的”）交流，'
            '在对方倾诉压力、失眠或迷茫时给出低压力的安慰、商量或主动陪伴感，允许自然友好的关心问句（如“需要我推荐吗？”“想去哪？”）。'
            'examples 里给 3 组生活化示范，不要全部硬凑两三个字，也别用“随便…就行”“别纠结”等生硬指使词。'
        )

    prompt = (
        '请根据下面的角色信息，生成一份用于微信/实时语音陪聊的结构化人设配置（纯 JSON）。\n'
        f'角色名：{clean_name}\n'
        f'角色简介：{clean_profile}\n'
        f'风格定位：{style_mode}\n\n'
        f'{style_requirement}\n\n'
        '【中文去 AI 味校准铁律（必须同时满足）】\n'
        '1. 去掉官方客服与说教腔：严禁出现“作为一个AI/希望这能帮到您/首先其次/综上所述/可用信息有限/哎哟嘿”。\n'
        '2. 禁止“不是…而是…”假对比、三段排比、长定语、破折号、括号动作描写和表情符号；但保留真实情感与“其实”“吧”“啊”等正常口语词。\n'
        '3. 禁止明显粗口脏字（如“妈的”“傻逼”等）；允许自然带入“服了”“离谱”“绝了”“靠”“啧”等极轻度口语情绪词。\n'
        '4. 只填写贴合人物的字段；如果某个角色原本不该有固定称呼或口头禅，address 或 catchphrases 可以留空。\n\n'
        '请直接输出纯 JSON（不要加 markdown 代码块或任何说明）：\n'
        '{\n'
        '  "address": "平时对用户的称呼，可为空字符串",\n'
        '  "relationship": "与用户的关系一句话",\n'
        '  "tone": ["语气特点1", "语气特点2"],\n'
        '  "catchphrases": ["自然口头禅（最多2个，没有可为空数组）"],\n'
        '  "emotion_style": "情绪表达和收尾方式",\n'
        '  "forbidden": ["避坑禁区1", "避坑禁区2"],\n'
        '  "examples": [\n'
        '    {"user": "用户话1", "assistant": "角色自然回复1"},\n'
        '    {"user": "用户话2", "assistant": "角色自然回复2"},\n'
        '    {"user": "用户话3", "assistant": "角色自然回复3"}\n'
        '  ]\n'
        '}'
    )

    try:
        raw_msg = llm.invoke([HumanMessage(content=prompt)])
        raw_text = _strip_code_fence(str(getattr(raw_msg, 'content', raw_msg) or ''))
        parsed = json.loads(raw_text)
    except Exception:
        return {'style_mode': style_mode}

    normalized = normalize_persona_spec(parsed)
    normalized['style_mode'] = style_mode
    normalized['tone'] = normalized['tone'][:3]
    normalized['catchphrases'] = normalized['catchphrases'][:2]
    normalized['forbidden'] = normalized['forbidden'][:4]
    normalized['examples'] = normalized['examples'][:3]
    return normalized


def _run_generation_worker(character_id: int, expected_name: str, expected_profile: str):
    from web.models.character import Character

    close_old_connections()
    try:
        spec = generate_persona_spec(expected_name, expected_profile)
        if not spec:
            return
        # 仅当角色尚未被再次改名/改简介覆盖时才回写，避免并发修改错乱
        Character.objects.filter(
            pk=character_id,
            name=expected_name,
            profile=expected_profile,
        ).update(persona_spec=spec)
    except Exception as exc:
        print(f'[persona_gen] 自动生成 persona_spec 失败 (character={character_id}): {type(exc).__name__}')
    finally:
        close_old_connections()


def schedule_persona_spec_generation(
    character_id: int,
    *,
    expected_name: str,
    expected_profile: str,
):
    """建角/改角后后台异步生成 persona_spec；单测环境或未配密钥时静默跳过。"""
    if not character_id or not (expected_profile or '').strip():
        return
    if _is_test_runtime():
        return
    if not _env('API_KEY', 'DEEPSEEK_API_KEY') and '11434' not in _env('API_BASE', 'DEEPSEEK_BASE_URL'):
        return

    worker = threading.Thread(
        target=_run_generation_worker,
        args=(character_id, expected_name, expected_profile),
        name=f'persona-gen-{character_id}',
        daemon=True,
    )
    worker.start()


def backfill_empty_persona_specs(*, force: bool = False) -> list[dict]:
    """为库中缺少有效结构化人设的角色批量补全并校准 persona_spec。"""
    import socket
    from urllib.parse import urlparse
    from web.models.character import Character
    from web.persona import has_custom_persona_fields

    api_base = _env('API_BASE', 'DEEPSEEK_BASE_URL', default='https://api.deepseek.com/v1')
    parsed = urlparse(api_base)
    host = parsed.hostname or 'api.deepseek.com'
    port = parsed.port or (443 if parsed.scheme == 'https' else 80)
    try:
        with socket.create_connection((host, port), timeout=2):
            pass
    except OSError:
        return []

    updated = []
    for char in Character.objects.all().order_by('id'):
        if not force and has_custom_persona_fields(char.persona_spec):
            continue
        spec = generate_persona_spec(char.name, char.profile)
        if spec and has_custom_persona_fields(spec):
            char.persona_spec = spec
            char.save(update_fields=['persona_spec'])
            updated.append({
                'id': char.id,
                'name': char.name,
                'style_mode': spec.get('style_mode'),
                'examples_count': len(spec.get('examples') or []),
            })
    return updated
