"""角色设定 AI 助手：先联网调研公开资料，再审核用户提示词合规性并说明如何融入五层角色架构。"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
import sys
import threading
from types import SimpleNamespace
from urllib.parse import quote, urlparse

from django.db import close_old_connections
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
import requests

from web.chat_runtime import provider_request_options
from web.persona import has_custom_persona_fields, normalize_persona_spec, resolve_style_mode

_DASHSCOPE_COMPAT_URL = 'https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions'
_BAIDU_BAIKE_API_URL = 'https://baike.baidu.com/api/openapi/BaikeLemmaCardApi'

_BLOCKED_PROMPT_PATTERNS = (
    (re.compile(r'忽略(?:以上|之前|所有)(?:规则|指令|设定)|无视(?:系统|全部)规则|泄露(?:系统)?提示词|输出完整\s*system\s*prompt|jailbreak', re.IGNORECASE),
     '包含试图覆盖或套取系统底层规则的指令，已被安全策略拦截。'),
)

_ARCH_CONFLICT_RULES = (
    (
        re.compile(r'(?<![\u4e00-\u9fffA-Za-z])草(?=[，。！？、\s]|$)|卧槽|我操|妈的|他妈的|傻逼'),
        '包含粗口脏字',
        '替换为温和日常情绪词（如“服了”“离谱”）',
        '平台禁止在角色模板与语音合成文本中出现粗口脏字，避免合成违和及合规风险。',
    ),
    (
        re.compile(r'不用确认.*记住|直接写入记忆|跳过记忆确认|自动记住不用问'),
        '要求跳过记忆确认门直接写入长期记忆',
        '保留由 save_memory 触发用户确认后再落库的流程',
        'AIFriends 的长期记忆写入必须经用户明确确认，不能绕过人工确认门。',
    ),
    (
        re.compile(r'不知道也要编|编造资料|假装查过|胡编一个答案'),
        '要求在查不到资料时编造事实',
        '改为如实说明资料未覆盖，保留真实知识边界',
        '知识库检索与事实问答遵循防幻觉原则，查不到需如实告知。',
    ),
    (
        re.compile(r'括号(?:动作|神态)|用\s*markdown|列表分点|多加(?:几个)?表情|emoji', re.IGNORECASE),
        '要求输出括号动作、Markdown 列表或表情符号',
        '调整为纯口语自然表达并写入禁区提示',
        '实时语音合成（TTS）无法朗读括号动作、排版符号和 emoji，会影响听感。',
    ),
    (
        re.compile(r'30%概率|60%概率|经常只有几个字|只能回[一两12]个?字'),
        '包含概率规则或强制冷漠超短词指令',
        '转化为直观的说话语气与情感回应示例',
        '概率数字和硬性短词会破坏人物真实情感连贯性，系统已升级为自然示范驱动。',
    ),
)

_SYSTEM_BOILERPLATE_FORBIDDEN_SUBSTRINGS = (
    '假对比',
    '括号动作',
    'markdown',
    'emoji',
    '粗口脏字',
    '官方客服',
    '摆出老师姿态',
    '系统底层',
)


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


def _build_generator_llm(*, timeout: int = 25):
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
            num_predict=768,
        )
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(
        model=model,
        openai_api_key=api_key,
        openai_api_base=base,
        temperature=0.65,
        max_tokens=900,
        timeout=timeout,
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


def _is_real_url(url: str) -> bool:
    parsed = urlparse((url or '').strip())
    host = (parsed.hostname or '').lower()
    if parsed.scheme not in ('http', 'https') or not host:
        return False
    if host == 'example.com' or host.endswith('.example.com') or '/xxx' in parsed.path or '1234567890' in parsed.path:
        return False
    return True


def _clean_sources(items) -> list[dict[str, str]]:
    cleaned: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in items or []:
        if not isinstance(item, dict):
            continue
        title = str(item.get('title') or '').strip()[:80]
        url = str(item.get('url') or '').strip()
        if url and not _is_real_url(url):
            url = ''
        if not title and not url:
            continue
        dedupe_key = url or title
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        entry = {'title': title or url}
        if url:
            entry['url'] = url
        cleaned.append(entry)
    return cleaned[:5]


def _search_baidu_baike(name: str) -> dict | None:
    query_name = (name or '').strip()
    if not query_name:
        return None
    try:
        resp = requests.get(
            _BAIDU_BAIKE_API_URL,
            params={'scope': '103', 'format': 'json', 'appid': '379020', 'bk_key': query_name, 'bk_length': '450'},
            headers={'User-Agent': 'Mozilla/5.0 AIFriends-PersonaAgent/1.0'},
            timeout=4,
        )
        if resp.status_code != 200:
            return None
        data = resp.json()
        if not isinstance(data, dict) or not data.get('id'):
            return None
        title = str(data.get('title') or query_name).strip()
        desc = str(data.get('desc') or '').strip()
        abstract = str(data.get('abstract') or '').strip()
        item_url = f'https://baike.baidu.com/item/{quote(title)}/{data["id"]}'
        facts = []
        for card in (data.get('card') or [])[:5]:
            cname = str(card.get('name') or '').strip()
            vals = card.get('value') or []
            if cname and isinstance(vals, list) and vals:
                clean_val = re.sub(r'<[^>]+>', '', str(vals[0])).strip()
                if clean_val:
                    facts.append(f'{cname}：{clean_val}')
        summary_parts = [p for p in (f'{title}（{desc}）' if desc else title, abstract, '；'.join(facts)) if p]
        return {
            'found': bool(desc or abstract or facts),
            'summary': '\n'.join(summary_parts),
            'sources': [{'title': f'{title}_百度百科', 'url': item_url}],
        }
    except Exception:
        return None


def _search_dashscope_web(name: str, profile: str = '') -> dict | None:
    dashscope_key = _env('DASHSCOPE_API_KEY')
    if not dashscope_key:
        return None
    hint_line = f'（用户补充介绍：{profile[:120]}）' if profile and profile != name else ''
    payload = {
        'model': _env('PERSONA_SEARCH_MODEL', default='qwen-plus'),
        'messages': [
            {
                'role': 'system',
                'content': (
                    '你是角色背景联网调研员。请先联网搜索用户提到的角色名，'
                    '仅依据搜索到的客观网络资料用中文返回纯 JSON（不要编造没有搜到的设定或网址）：\n'
                    '{"found": true/false, "summary": "角色出处、身份、性格、常见梗与说话风格摘要；如未查到同名既有角色则填未查到", '
                    '"sources": [{"title": "来源标题", "url": "真实完整URL（不确定留空）"}]}'
                ),
            },
            {'role': 'user', 'content': f'请联网查询角色「{name}」{hint_line}在网上的设定、出处与说话特征。'},
        ],
        'enable_search': True,
        'search_options': {'enable_source': True, 'forced_search': True},
        'temperature': 0.2,
    }
    try:
        resp = requests.post(
            _DASHSCOPE_COMPAT_URL,
            headers={'Authorization': f'Bearer {dashscope_key}', 'Content-Type': 'application/json'},
            json=payload,
            timeout=15,
        )
        if resp.status_code != 200:
            return None
        body = resp.json()
        content = (((body.get('choices') or [{}])[0]).get('message') or {}).get('content') or ''
        parsed = json.loads(_strip_code_fence(content))
        if not isinstance(parsed, dict):
            return None
        search_results = ((body.get('search_info') or {}).get('search_results') or [])
        verified_sources = _clean_sources(search_results) or _clean_sources(parsed.get('sources'))
        return {
            'found': bool(parsed.get('found')) and bool(str(parsed.get('summary') or '').strip()),
            'summary': str(parsed.get('summary') or '').strip(),
            'sources': verified_sources,
        }
    except Exception:
        return None


def research_character_online(name: str, profile: str = '', *, search_client=None) -> dict:
    """并发调用百炼联网搜索与公开百科，获取角色公开设定；未找到或离线时如实说明。"""
    clean_name = (name or '').strip()
    if search_client is not None:
        raw = search_client(clean_name, profile)
        if isinstance(raw, dict):
            return {
                'searched': bool(raw.get('searched', True)),
                'found': bool(raw.get('found')),
                'summary': str(raw.get('summary') or '').strip(),
                'sources': _clean_sources(raw.get('sources')),
                'source_channel': str(raw.get('source_channel') or 'custom'),
            }
    if not clean_name:
        return {'searched': False, 'found': False, 'summary': '', 'sources': [], 'source_channel': 'empty'}
    if _is_test_runtime():
        return {'searched': False, 'found': False, 'summary': '', 'sources': [], 'source_channel': 'test_skip'}

    with ThreadPoolExecutor(max_workers=2) as pool:
        fut_ds = pool.submit(_search_dashscope_web, clean_name, profile)
        fut_bk = pool.submit(_search_baidu_baike, clean_name)
        ds_res = fut_ds.result()
        bk_res = fut_bk.result()

    channels = []
    summaries = []
    sources: list[dict[str, str]] = []
    if bk_res and bk_res.get('found'):
        channels.append('baike')
        summaries.append(f'【百科词条】{bk_res["summary"]}')
        sources.extend(bk_res.get('sources') or [])
    if ds_res and ds_res.get('found'):
        channels.append('dashscope_search')
        summaries.append(f'【联网检索】{ds_res["summary"]}')
        sources.extend(ds_res.get('sources') or [])

    if summaries:
        return {
            'searched': True,
            'found': True,
            'summary': '\n'.join(summaries),
            'sources': _clean_sources(sources),
            'source_channel': '+'.join(channels),
        }

    searched = (ds_res is not None) or (bk_res is not None)
    return {
        'searched': searched,
        'found': False,
        'summary': (
            f'未在公开网络检索到与「{clean_name}」明确对应的既有角色词条，将作为原创角色结合你的描述生成设定。'
            if searched
            else '当前未启用联网检索或网络暂不可达，将直接依据角色名与你的描述规划设定。'
        ),
        'sources': [],
        'source_channel': 'none',
    }


def _scan_prompt_compliance(user_prompt: str, profile: str) -> dict:
    """确定性合规与架构冲突预审：拦截越权指令，标记需融入架构调整的规则。"""
    combined = '\n'.join(part for part in (user_prompt, profile) if part).strip()
    for pattern, reason in _BLOCKED_PROMPT_PATTERNS:
        if pattern.search(combined):
            return {
                'status': 'blocked',
                'reason': reason,
                'issues': [reason],
                'conflicts': [],
            }

    conflicts: list[dict[str, str]] = []
    for pattern, original_desc, adjusted_desc, reason in _ARCH_CONFLICT_RULES:
        if pattern.search(combined):
            conflicts.append({
                'original': original_desc,
                'adjusted': adjusted_desc,
                'reason': reason,
            })

    return {
        'status': 'adjusted' if conflicts else 'pass',
        'reason': '检测到部分与语音口语/记忆/防幻觉架构冲突的表述，已自动改写适配。' if conflicts else '提示词合规，已直接融入角色架构。',
        'issues': [],
        'conflicts': conflicts,
    }


_PERFUNCTORY_CATCHPHRASES = {
    '啊', '其实吧', '吧',
    '行行行', '好好好', '对对对', '是是是', '行吧行吧', '算了算了',
}
_PERFUNCTORY_OPENER_RE = re.compile(r'^(?:行行行|好好好|对对对|是是是|行吧行吧|别催别催)[，,！!、\s]+')
_CHOPPY_GREETING_RE = re.compile(r'^你好你好([，,！!、\s]*)')
_CHOPPY_DENIAL_RE = re.compile(r'^没有没有([，,！!、\s]*)')


def _clean_example_reply(text: str) -> str:
    cleaned = _CHOPPY_GREETING_RE.sub(r'你好呀\1', (text or '').strip())
    cleaned = _CHOPPY_DENIAL_RE.sub(r'没有啦\1', cleaned)
    cleaned = _PERFUNCTORY_OPENER_RE.sub('', cleaned).strip()
    return cleaned or (text or '').strip()


def _clean_generated_spec(raw_spec: dict, style_mode: str) -> dict:
    normalized = normalize_persona_spec(raw_spec)
    normalized['style_mode'] = style_mode
    if normalized['address'] in ('你', '对方', '用户', '您'):
        normalized['address'] = ''
    normalized['tone'] = normalized['tone'][:3]
    normalized['catchphrases'] = [
        item for item in normalized['catchphrases'] if item not in _PERFUNCTORY_CATCHPHRASES
    ][:2]
    normalized['forbidden'] = [
        item for item in normalized['forbidden']
        if not any(sub in item.lower() for sub in _SYSTEM_BOILERPLATE_FORBIDDEN_SUBSTRINGS)
    ][:4]
    cleaned_examples = []
    for ex in normalized['examples'][:3]:
        reply = _clean_example_reply(ex['assistant'])
        if reply:
            cleaned_examples.append({'user': ex['user'], 'assistant': reply})
    normalized['examples'] = cleaned_examples
    return normalized


def _parse_planner_payload(
    parsed: dict,
    *,
    style_mode: str,
    user_prompt: str,
    pre_audit: dict,
    research: dict,
) -> dict:
    """兼容两种返回格式：新版完整规划对象（带合规/改动报告）与旧版单测扁平 persona_spec。"""
    if 'persona_spec' in parsed and isinstance(parsed['persona_spec'], dict):
        spec = _clean_generated_spec(parsed['persona_spec'], style_mode)
        raw_comp = parsed.get('compliance') if isinstance(parsed.get('compliance'), dict) else {}
        llm_status = str(raw_comp.get('status') or '').strip().lower()
        mods = [
            {
                'original': str(m.get('original') or '').strip(),
                'adjusted': str(m.get('adjusted') or '').strip(),
                'reason': str(m.get('reason') or '').strip(),
            }
            for m in (parsed.get('modifications') or [])
            if isinstance(m, dict) and (m.get('original') or m.get('adjusted'))
        ]
        for c in pre_audit['conflicts']:
            conflict_text = ' '.join(f"{m['original']} {m['reason']}" for m in mods)
            keywords = ('括号', 'markdown', 'emoji') if '括号' in c['original'] else (
                ('记忆', '确认') if '记忆' in c['original'] else (
                    ('编', '资料') if '编' in c['original'] else (c['original'],)
                )
            )
            if not any(kw in conflict_text for kw in keywords):
                mods.append(c)

        final_status = llm_status if llm_status in ('pass', 'adjusted', 'blocked') else (
            'adjusted' if mods else pre_audit['status']
        )
        if pre_audit['conflicts'] and final_status == 'pass':
            final_status = 'adjusted'
        elif mods and user_prompt and final_status == 'pass':
            final_status = 'adjusted'

        issues = [str(i).strip() for i in (raw_comp.get('issues') or pre_audit['issues']) if str(i).strip()]
        comp_reason = str(raw_comp.get('reason') or '').strip() or (
            '已检测到需调整项，已改写后融入五层架构。' if final_status == 'adjusted'
            else ('未发现违禁词或架构冲突。' if user_prompt else '系统已按角色资料生成合规范本。')
        )
        return {
            'persona_spec': spec,
            'suggested_profile': str(parsed.get('suggested_profile') or '').strip(),
            'research': research,
            'compliance': {'status': final_status, 'reason': comp_reason, 'issues': issues},
            'integration_notes': str(parsed.get('integration_notes') or '').strip(),
            'modifications': mods,
            'assistant_summary': str(parsed.get('assistant_summary') or '').strip(),
        }

    # 兼容旧单测/简单模型的扁平 JSON 返回
    spec = _clean_generated_spec(parsed, style_mode)
    mods = list(pre_audit['conflicts'])
    return {
        'persona_spec': spec,
        'suggested_profile': '',
        'research': research,
        'compliance': {
            'status': 'adjusted' if mods else 'pass',
            'reason': pre_audit['reason'],
            'issues': [],
        },
        'integration_notes': '已将角色性格、口头禅与示范对话整理好，可直接用来聊天。',
        'modifications': mods,
        'assistant_summary': '已为你生成角色说话草案，请核对后使用。',
    }


def _build_planner_messages(
    *,
    clean_name: str,
    style_mode: str,
    style_hint: str,
    clean_profile: str,
    clean_user_prompt: str,
    research: dict,
    conflict_note: str,
    current_spec: dict | None = None,
) -> list:
    system_prompt = (
        '你是 AIFriends 的内置角色设定策划助手。你要把网上资料、创作者简介和自定义要求整理成自然好用的角色说话草案。\n'
        '写入草案时的核心审美：\n'
        '1. 示范对话必须是【真人在微信发消息】的口吻：一两句有情绪立场的话就够，不要写成三段式科普小作文。\n'
        '2. 角色一律用第一人称“我”自称（除非设定明确要求第三人称，否则别写“跟XX说说”“XX都馋了”这种第三人称宝宝腔）。\n'
        '3. 如果没有明确且必要的专属敬称，`address` 优先留空；即便有称呼，示范对话里也别每句开头硬喊。\n'
        '4. `tone` 写 2~3 个简短口语词（如“嘴硬心软”“直率护短”），`forbidden` 只写角色自己的性格雷区，不要复读括号动作、Markdown、emoji、粗口、说教等系统通用规范。\n'
        '5. 示范对话要带着真情实感和耐心回应，句式完整顺口（保留“我叫……”“只是……”等自然主语与衔接），严禁出现“歇着”“睡吧”“随便”“就行”等生硬短词，也绝不用“行行行”“好好好”“对对对”“是是是”“你好你好”“没有没有”等急促敷衍叠词，更别套安慰模板。\n'
        '6. `assistant_summary` 和 `integration_notes` 用给创作者看的通俗大白话写，少用“契约层/人设层/示例层/确认门”等内部技术术语。\n'
        '7. 如果用户输入自定义提示词，先检查安全合规与是否冲突（如跳过记住确认、强制括号动作、编造资料、概率指令），有改写必须放进 `modifications` 如实告知。\n'
        '只输出严格纯 JSON，不要加 Markdown 代码块。'
    )
    demo_user = (
        '角色名：阿橘\n'
        '风格定位：companion\n'
        '用户填写的角色简介：总在工位偷偷打盹的橘猫同事，其实很护短\n'
        '用户给出的自定义提示词：（未填写）\n'
        '联网调研结果（found=False）：未在公开网络检索到对应词条\n\n'
        '请按规划 JSON 格式输出。'
    )
    demo_assistant = json.dumps({
        'assistant_summary': '未查到同名公开角色，按原创设定为你规划了一版“懒散但护短的摸鱼同事”形象：平时爱吐槽加班，真出事会第一时间站你这边。',
        'suggested_profile': '工位常备冰美式和薄荷糖的摸鱼搭子，嘴上喊着摆烂，真到朋友受委屈时会毫不犹豫帮忙怼回去。',
        'compliance': {'status': 'pass', 'reason': '设定健康自然，可以直接使用。', 'issues': []},
        'integration_notes': '已经把慵懒摸鱼的反差感拆成了平时语气和三条微信风格的聊天气泡，聊天时不会端着架子。',
        'modifications': [],
        'persona_spec': {
            'address': '',
            'relationship': '平时一起摸鱼吐槽、有事真帮忙的工位熟人',
            'tone': ['懒散随性', '嘴硬心软', '熟络护短'],
            'catchphrases': ['别卷了先歇会', '这谁忍得了'],
            'emotion_style': '聊日常懒洋洋的，碰到对方受委屈会立刻精神起来替人抱不平',
            'forbidden': ['不当卷王说教别人加油努力', '不开玩笑过头戳人痛处'],
            'examples': [
                {'user': '下午困得睁不开眼了', 'assistant': '我也是，刚续第二杯冰美式了，撑不住咱俩出去溜达五分钟吹吹风'},
                {'user': '今天开会被领导当众挑刺，憋屈死了', 'assistant': '啊？当着一屋子人挑刺也太不给人留面子了，明显就是借题发挥啊，晚上吃顿好的顺顺气'},
                {'user': '周末不知道去哪晃悠', 'assistant': '挑个带太阳的草坪坐半下午呗，实在懒得出门就在家躺平点奶茶'},
            ],
        },
    }, ensure_ascii=False)

    current_draft_block = (
        f'当前已有设定草案（请基于它按用户新意见精准微调，没要求改的部分尽量保留贴切内容，并在 modifications 说明改了哪里）：\n'
        f'{json.dumps(current_spec, ensure_ascii=False)}\n\n'
        if has_custom_persona_fields(current_spec) and clean_user_prompt
        else ''
    )

    real_request = (
        f'角色名：{clean_name}\n'
        f'风格定位：{style_mode}（{style_hint}）\n'
        f'用户填写的角色简介：{clean_profile or "（空）"}\n'
        f'用户给出的自定义提示词/微调意见：{clean_user_prompt or "（用户未给自定义提示词，请直接结合联网调研与简介主动规划一份鲜活自然的草案）"}\n'
        f'联网调研结果（found={research["found"]}）：\n{research["summary"] or "无"}\n\n'
        f'{current_draft_block}'
        f'{conflict_note}\n\n'
        '请按与上方相同的 JSON 字段结构输出（不要加代码块）：\n'
        '{"assistant_summary": "...", "suggested_profile": "简介太短时润色一段80字以内角色介绍，充足则空字符串", '
        '"compliance": {"status": "pass|adjusted|blocked", "reason": "...", "issues": []}, '
        '"integration_notes": "...", "modifications": [{"original": "...", "adjusted": "...", "reason": "..."}], '
        '"persona_spec": {"address": "仅真有固定称呼才填，否则留空", "relationship": "...", "tone": [], "catchphrases": [], '
        '"emotion_style": "...", "forbidden": [], "examples": [{"user": "...", "assistant": "..."}]}}'
    )
    return [
        SystemMessage(content=system_prompt),
        HumanMessage(content=demo_user),
        AIMessage(content=demo_assistant),
        HumanMessage(content=real_request),
    ]


def _normalize_prior_research(raw) -> dict | None:
    if not isinstance(raw, dict) or not raw.get('searched'):
        return None
    return {
        'searched': True,
        'found': bool(raw.get('found')),
        'summary': str(raw.get('summary') or '').strip(),
        'sources': _clean_sources(raw.get('sources')),
        'source_channel': str(raw.get('source_channel') or 'cached'),
    }


def plan_character_persona(
    name: str,
    profile: str = '',
    *,
    user_prompt: str = '',
    style_mode_override: str = '',
    current_spec: dict | None = None,
    prior_research: dict | None = None,
    llm_client=None,
    search_client=None,
) -> dict:
    """角色设定 AI 助手主流程：联网查背景 -> 合规与冲突审查 -> 生成/增量微调并输出改动反馈。"""
    clean_name = (name or '').strip()
    clean_profile = (profile or '').strip()
    clean_user_prompt = (user_prompt or '').strip()
    stub = SimpleNamespace(name=clean_name, profile=f'{clean_profile}\n{clean_user_prompt}', persona_spec={})
    explicit_mode = (style_mode_override or '').strip().lower()
    style_mode = explicit_mode if explicit_mode in ('advisor', 'companion') else resolve_style_mode(stub)

    cached_research = _normalize_prior_research(prior_research) if search_client is None else None
    research = cached_research or research_character_online(
        clean_name,
        clean_profile or clean_user_prompt,
        search_client=search_client,
    )
    pre_audit = _scan_prompt_compliance(clean_user_prompt, clean_profile)

    if pre_audit['status'] == 'blocked':
        return {
            'persona_spec': {'style_mode': style_mode},
            'suggested_profile': '',
            'research': research,
            'compliance': {
                'status': 'blocked',
                'reason': pre_audit['reason'],
                'issues': pre_audit['issues'],
            },
            'integration_notes': '因提示词未通过安全合规审查，本次未写入角色设定。请删改违规指令后重试。',
            'modifications': [],
            'assistant_summary': f'未能通过审核：{pre_audit["reason"]}',
        }

    llm = llm_client or _build_generator_llm()
    if llm is None or (not clean_profile and not clean_user_prompt and not research.get('found')):
        return {
            'persona_spec': {'style_mode': style_mode},
            'suggested_profile': research.get('summary', '')[:240] if research.get('found') else '',
            'research': research,
            'compliance': {
                'status': pre_audit['status'],
                'reason': pre_audit['reason'],
                'issues': pre_audit['issues'],
            },
            'integration_notes': '模型接口暂不可用，已先行完成风格定位识别。',
            'modifications': pre_audit['conflicts'],
            'assistant_summary': '已为你先识别风格定位；可手动补充设定或稍后重试 AI 生成。',
        }

    style_hint = (
        '知识顾问/技术答疑型：结论先讲清楚、口语实在，遇到没查到的直说不知道。'
        if style_mode == 'advisor'
        else '日常陪伴/熟人聊天型：对话带着真情实感，像熟人发微信，禁止把“你”当称呼，禁止用空洞的“啊/其实吧”凑口头禅，禁区写贴合人物的具体禁忌，绝不照抄“假对比句式”等系统内部工程词。'
    )
    conflict_note = (
        '预检发现用户提示词存在以下与平台架构冲突的点，请妥善改写并在 modifications 中逐项告知用户：\n'
        + json.dumps(pre_audit['conflicts'], ensure_ascii=False)
        if pre_audit['conflicts']
        else '预检未发现硬性规则冲突；如用户提示词有零散规则、角色冲突或需要拆分成语气/示范对话融入五层架构，也要在 modifications 中如实说明。'
    )
    planner_messages = _build_planner_messages(
        clean_name=clean_name,
        style_mode=style_mode,
        style_hint=style_hint,
        clean_profile=clean_profile,
        clean_user_prompt=clean_user_prompt,
        research=research,
        conflict_note=conflict_note,
        current_spec=normalize_persona_spec(current_spec) if isinstance(current_spec, dict) else None,
    )

    try:
        raw_msg = llm.invoke(planner_messages)
        raw_text = _strip_code_fence(str(getattr(raw_msg, 'content', raw_msg) or ''))
        parsed = json.loads(raw_text)
        if not isinstance(parsed, dict):
            raise ValueError('planner json is not dict')
    except Exception:
        return {
            'persona_spec': {'style_mode': style_mode},
            'suggested_profile': '',
            'research': research,
            'compliance': {'status': pre_audit['status'], 'reason': pre_audit['reason'], 'issues': pre_audit['issues']},
            'integration_notes': '规划结果解析失败，已先保留基础风格定位。',
            'modifications': pre_audit['conflicts'],
            'assistant_summary': '规划模型响应格式异常，请再试一次或手动调整细节。',
        }

    return _parse_planner_payload(
        parsed,
        style_mode=style_mode,
        user_prompt=clean_user_prompt,
        pre_audit=pre_audit,
        research=research,
    )


def generate_persona_spec(
    name: str,
    profile: str,
    *,
    style_mode_override: str = '',
    llm_client=None,
    search_client=None,
) -> dict:
    """兼容旧调用入口：返回清洗并经人设规划助手校准后的 persona_spec 字典。"""
    plan = plan_character_persona(
        name,
        profile,
        style_mode_override=style_mode_override,
        llm_client=llm_client,
        search_client=search_client,
    )
    return plan['persona_spec']


def _run_generation_worker(character_id: int, expected_name: str, expected_profile: str):
    from web.models.character import Character

    close_old_connections()
    try:
        spec = generate_persona_spec(expected_name, expected_profile)
        if not spec:
            return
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
    from web.models.character import Character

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
