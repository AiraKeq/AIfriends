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
from web.views.friend.message.chat.voice_emotion import strip_stacked_self_subject
from web.web_search import research_via_searxng_and_llm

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
            num_predict=1400,
        )
    from langchain_openai import ChatOpenAI
    return ChatOpenAI(
        model=model,
        openai_api_key=api_key,
        openai_api_base=base,
        temperature=0.65,
        max_tokens=1600,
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
            params={'scope': '103', 'format': 'json', 'appid': '379020', 'bk_key': query_name, 'bk_length': '1200'},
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
        for card in (data.get('card') or [])[:8]:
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


def _normalize_research_habits(raw) -> dict:
    """将联网调研到的角色说话习惯、自称与口癖归一为前端可核对的结构化字典。"""
    src = raw if isinstance(raw, dict) else {}

    def _clean_items(val, limit: int = 5) -> list[str]:
        if isinstance(val, str):
            val = [part.strip() for part in re.split(r'[，,、；;\n]+', val) if part.strip()]
        if not isinstance(val, (list, tuple)):
            return []
        out: list[str] = []
        for item in val:
            text = str(item).strip()[:80]
            if text and text not in out:
                out.append(text)
        return out[:limit]

    return {
        'identity': str(src.get('identity') or '').strip()[:200],
        'self_reference': str(src.get('self_reference') or '').strip()[:32],
        'speech_habits': _clean_items(src.get('speech_habits'), 5),
        'catchphrases': _clean_items(src.get('catchphrases'), 5),
        'taboos': _clean_items(src.get('taboos'), 5),
        'sample_quotes': _clean_items(src.get('sample_quotes'), 4),
    }


def _merge_habits(primary: dict, secondary: dict) -> dict:
    """用补充检索填补首次检索缺失的说话习惯字段。"""
    merged = dict(primary)
    if not merged.get('identity') and secondary.get('identity'):
        merged['identity'] = secondary['identity']
    if not merged.get('self_reference') and secondary.get('self_reference'):
        merged['self_reference'] = secondary['self_reference']
    for key, limit in (('speech_habits', 5), ('catchphrases', 5), ('taboos', 5), ('sample_quotes', 4)):
        seen = list(merged.get(key) or [])
        for item in secondary.get(key) or []:
            if item not in seen:
                seen.append(item)
        merged[key] = seen[:limit]
    return merged


def _supplement_dashscope_speech_research(name: str, dashscope_key: str, base_summary: str) -> dict | None:
    """当首次联网未搜全自称/说话习惯/原话时，执行一次聚焦口语特征的定向补充检索。"""
    payload = {
        'model': _env('PERSONA_SEARCH_MODEL', default='qwen-plus'),
        'messages': [
            {
                'role': 'system',
                'content': (
                    '你是角色台词与说话习惯检索员。已知该角色基础简介，请专门联网搜索并补全 TA 的说话习惯，'
                    '仅依据真实搜索结果输出纯 JSON（未查到留空）：\n'
                    '{"self_reference": "常用自称（如 我/咱/角色名/本小姐）", '
                    '"speech_habits": ["说话语气、句式或表达习惯"], '
                    '"catchphrases": ["常见口癖或梗"], '
                    '"taboos": ["说话避讳或雷点"], '
                    '"sample_quotes": ["查到的原话或典型二创台词"], '
                    '"sources": [{"title": "来源标题", "url": "真实完整URL（不确定留空）"}]}'
                ),
            },
            {
                'role': 'user',
                'content': (
                    f'角色「{name}」（已有摘要：{base_summary[:180]}）。\n'
                    f'请专门联网搜索「{name}」平时怎么自称、怎么说话、有哪些口癖和代表性原话台词。'
                ),
            },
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
        return {
            'habits': _normalize_research_habits(parsed),
            'sources': _clean_sources(search_results) or _clean_sources(parsed.get('sources')),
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
                    '你是角色背景与说话习惯联网调研员。请先联网搜索用户提到的角色名，'
                    '必须搜齐角色的【身份出处】【自称方式】【说话方式与习惯】【口癖】【避讳】与【典型原话】，'
                    '仅依据搜索到的客观网络资料用中文返回纯 JSON（不要编造没有搜到的设定或网址）：\n'
                    '{"found": true/false, '
                    '"identity": "作品出处与核心身份", '
                    '"self_reference": "角色平时怎么自称（如 我 / 角色专属自称）", '
                    '"speech_habits": ["说话方式与语气习惯1", "说话方式与语气习惯2"], '
                    '"catchphrases": ["常见口癖/经典梗"], '
                    '"taboos": ["说话或互动雷区"], '
                    '"sample_quotes": ["查到的典型原话或二创常说台词"], '
                    '"summary": "角色出处、身份、性格与说话风格综合摘要；如未查到同名既有角色则填未查到", '
                    '"sources": [{"title": "来源标题", "url": "真实完整URL（不确定留空）"}]}'
                ),
            },
            {'role': 'user', 'content': f'请联网查询角色「{name}」{hint_line}在网上的设定、自称习惯、说话方式、口癖与代表台词。'},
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
        found = bool(parsed.get('found')) and bool(str(parsed.get('summary') or '').strip())
        habits = _normalize_research_habits(parsed)

        # 若已定位到角色，但自称或说话习惯/原话任一项缺失，自动补查一次口语特征
        if found and (not habits['self_reference'] or not habits['speech_habits'] or not habits['sample_quotes']):
            extra = _supplement_dashscope_speech_research(name, dashscope_key, str(parsed.get('summary') or ''))
            if extra:
                habits = _merge_habits(habits, extra['habits'])
                verified_sources = _clean_sources([*verified_sources, *(extra.get('sources') or [])])

        return {
            'found': found,
            'summary': str(parsed.get('summary') or '').strip(),
            'sources': verified_sources,
            'habits': habits,
        }
    except Exception:
        return None


def research_character_online(name: str, profile: str = '', *, search_client=None) -> dict:
    """并发调用百炼联网搜索与公开百科，获取角色公开设定与说话习惯；未找到或离线时如实说明。"""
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
                'habits': _normalize_research_habits(raw.get('habits')),
            }
    if not clean_name:
        return {
            'searched': False,
            'found': False,
            'summary': '',
            'sources': [],
            'source_channel': 'empty',
            'habits': _normalize_research_habits({}),
        }
    if _is_test_runtime():
        return {
            'searched': False,
            'found': False,
            'summary': '',
            'sources': [],
            'source_channel': 'test_skip',
            'habits': _normalize_research_habits({}),
        }

    with ThreadPoolExecutor(max_workers=2) as pool:
        fut_sx = pool.submit(research_via_searxng_and_llm, clean_name, profile)
        fut_bk = pool.submit(_search_baidu_baike, clean_name)
        sx_res = fut_sx.result()
        bk_res = fut_bk.result()

    channels = []
    summaries = []
    sources: list[dict[str, str]] = []
    habits = _normalize_research_habits({})
    if bk_res and bk_res.get('found'):
        channels.append('baike')
        summaries.append(f'【百科词条】{bk_res["summary"]}')
        sources.extend(bk_res.get('sources') or [])
    if sx_res and sx_res.get('found'):
        channels.append('searxng')
        summaries.append(f'【联网检索】{sx_res["summary"]}')
        sources.extend(sx_res.get('sources') or [])
        habits = _merge_habits(habits, _normalize_research_habits(sx_res.get('habits') or {}))

    if summaries:
        return {
            'searched': True,
            'found': True,
            'summary': '\n'.join(summaries),
            'sources': _clean_sources(sources),
            'source_channel': '+'.join(channels),
            'habits': habits,
        }

    searched = (sx_res is not None) or (bk_res is not None)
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
        'habits': habits,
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
    # 先剔除用户在提示词里自己声明的“不用/不要/禁止...”否定句，避免把禁止项误报成架构冲突
    affirmative_text = re.sub(
        r'(?:不要|不用|禁止|别|勿|拒绝|少用|不要写(?:大量)?)[^，。；！？\n]{0,6}'
        r'(?:括号(?:动作|神态)|markdown|列表分点|(?:几个)?表情|emoji)',
        '',
        combined,
        flags=re.IGNORECASE,
    )
    for pattern, original_desc, adjusted_desc, reason in _ARCH_CONFLICT_RULES:
        target_text = affirmative_text if '括号' in original_desc else combined
        if pattern.search(target_text):
            conflicts.append({
                'original': original_desc,
                'adjusted': adjusted_desc,
                'reason': reason,
            })

    if re.search(r'(?:不要写大量|少用|尽量不用)[^，。；！？\n]{0,6}括号', combined):
        conflicts.append({
            'original': '仅限制「不要写大量括号动作」',
            'adjusted': '升级为完全禁止任何括号动作或内心独白标签',
            'reason': '实时语音合成（TTS）会把任何残留的括号或星号动作直接朗读出来。',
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
_STIFF_OPENER_RE = re.compile(r'^(?:那挺好|挺好的|挺好|还行吧|还行|挺不错|不错的|那行|行吧|行啊)[，,！!、\s]+(.+)$')
_CS_SELF_PREFIX_RE = re.compile(r'^我这边(?=[也先在刚去就正看给帮])')
_CHOPPY_GREETING_RE = re.compile(r'^你好你好([，,！!、\s]*)')
_CHOPPY_DENIAL_RE = re.compile(r'^没有没有([，,！!、\s]*)')

_BANNED_BOILERPLATE_PHRASES = (
    '今天的活收尾', '垫一口', '吃口热乎的', '吃顿好的顺顺气', '当众挑刺', '摸鱼搭子',
    '希望这能帮到你', '希望能对你有所帮助', '总而言之', '综上所述', '值得一提的是',
    '从某种程度上来说', '还有什么我可以帮你的', '我完全理解你的感受', '随时为你效劳',
)
_STIFF_SHORT_TOKENS = (
    '那挺好', '挺好的', '挺好', '还行吧', '还行', '行吧', '行啊', '不错',
    '歇着', '睡吧', '快躺', '随便', '就行', '那先歇会儿', '我这边',
)
_GREETING_ONLY_USER_RE = re.compile(r'^(?:你好|嗨|哈喽|在吗|在不在|早|早安|晚安|hello|hi)[啊呀吗嘛呢!！。.\s]*$', re.IGNORECASE)
_IDENTITY_ASK_USER_RE = re.compile(r'你是谁|你叫(?:啥|什么)|怎么称呼|叫什么名字')
_BINARY_CHOICE_QUESTION_RE = re.compile(
    r'(?:^|[，,。\.！!？?\s])[^，。！？\n]{1,14}[，,]?\s*还是\s*[^，。！？\n]{1,14}[？?]'
)
_COMPARATIVE_PREACH_RE = re.compile(
    r'(?:总)?比[^，。！？\n]{1,12}强(?:[吧吗呢呀啊]|得多|多啦|多了)?'
)
_CLAUSE_VERB_RE = re.compile(
    r'[是我你在把被让给去来吃喝睡看听想做干忙买拿带喊叫说聊玩写等找帮陪躲溜晃]'
)


def _meaningful_len(text: str) -> int:
    return len(re.sub(r'[，,。\.！!？?、\s~～…]', '', text or ''))


def _clean_example_reply(text: str, *, self_aliases: tuple[str, ...] | list[str] = ()) -> str:
    cleaned = _CHOPPY_GREETING_RE.sub(r'你好呀\1', (text or '').strip())
    cleaned = _CHOPPY_DENIAL_RE.sub(r'没有啦\1', cleaned)
    cleaned = _PERFUNCTORY_OPENER_RE.sub('', cleaned).strip()
    m_stiff = _STIFF_OPENER_RE.match(cleaned)
    if m_stiff and _meaningful_len(m_stiff.group(1)) >= 6:
        cleaned = m_stiff.group(1).strip()
    cleaned = _CS_SELF_PREFIX_RE.sub('我', cleaned)
    if self_aliases:
        cleaned = strip_stacked_self_subject(cleaned, self_aliases)
    return cleaned or (text or '').strip()


def _clean_generated_spec(
    raw_spec: dict,
    style_mode: str,
    *,
    self_aliases: tuple[str, ...] | list[str] = (),
) -> dict:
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
        reply = _clean_example_reply(ex['assistant'], self_aliases=self_aliases)
        if reply:
            cleaned_examples.append({'user': ex['user'], 'assistant': reply})
    normalized['examples'] = cleaned_examples
    return normalized


_PRONOUN_SELF_REFERENCES = {'我', '咱', '咱们', '人家', '本鱼', '本喵', '本座', '本小姐', '本大爷', '本王', '老夫', '朕', '在下'}


def lint_persona_draft(
    spec: dict,
    *,
    style_mode: str,
    name: str = '',
    research: dict | None = None,
    user_prompt: str = '',
) -> list[str]:
    """用代码硬校验生成草案：拦截生硬短词、模板串戏、双主语“我+角色名”与缺“我”残句。"""
    if style_mode != 'companion':
        return []
    issues: list[str] = []
    examples = spec.get('examples') or []
    if len(examples) < 2:
        issues.append('示范对话至少需要 2~3 组（建议包含 1 组面对用户极短回复时的自然接话示范）。')
        return issues

    habits = (research or {}).get('habits') if isinstance(research, dict) else {}
    habits = habits if isinstance(habits, dict) else {}
    raw_self = (habits.get('self_reference') or '').strip()
    is_special_pronoun = raw_self in _PRONOUN_SELF_REFERENCES and raw_self != '我'
    unique_self_tokens = [raw_self, '我'] if is_special_pronoun else ['我']
    stacked_aliases = tuple(a for a in (name, raw_self) if a and a not in _PRONOUN_SELF_REFERENCES)

    non_greeting_total = 0
    has_self_count = 0

    for idx, ex in enumerate(examples[:3], start=1):
        u_txt = str(ex.get('user') or '').strip()
        a_txt = str(ex.get('assistant') or '').strip()
        is_greeting = bool(_GREETING_ONLY_USER_RE.match(u_txt))

        for bad in _STIFF_SHORT_TOKENS:
            if a_txt == bad or a_txt.startswith(bad):
                issues.append(f'示范 {idx} 出现生硬短词或客服腔「{bad}」，请改为主谓完整的真实反应。')
                break

        for leak in _BANNED_BOILERPLATE_PHRASES:
            if leak in a_txt:
                issues.append(f'示范 {idx} 串入了通用模板词「{leak}」，请替换为符合角色自身处境的话。')
                break

        if _BINARY_CHOICE_QUESTION_RE.search(a_txt):
            issues.append(f'示范 {idx} 使用了“是……还是……”二选一问卷式问句，请改为自然留白、单向确认或顺嘴单点猜一句。')
        if _COMPARATIVE_PREACH_RE.search(a_txt):
            issues.append(f'示范 {idx} 使用了“比……强”对比说教句式，请直接说出真实陪伴或具体感受。')

        if stacked_aliases:
            if re.search(rf'(?:^|[，,。\.！!？?、\s~～])我\s*(?:{"|".join(re.escape(a) for a in stacked_aliases)})', a_txt):
                issues.append(f'示范 {idx} 把“我”和角色名叠在一起写成双主语了，只用单个“我”即可。')
            elif not _IDENTITY_ASK_USER_RE.search(u_txt) and strip_stacked_self_subject(a_txt, stacked_aliases) != a_txt:
                issues.append(f'示范 {idx} 在日常发言里直接用角色名当主语了，别人没问你是谁时直接用“我”作主语即可。')

        if not is_greeting:
            non_greeting_total += 1
            if _meaningful_len(a_txt) < 8 or not _CLAUSE_VERB_RE.search(a_txt):
                issues.append(f'示范 {idx} 过短或缺少完整主谓，请补全真实动作与语气。')
            if any(tok in a_txt for tok in unique_self_tokens):
                has_self_count += 1

    if non_greeting_total >= 1 and has_self_count < min(2, non_greeting_total):
        target_label = raw_self if is_special_pronoun else '我'
        issues.append(f'示范对话缺少第一人称主语（需自然带出单个“{target_label}”），不能省掉主语像半截电报。')

    if isinstance(research, dict) and research.get('found') and not user_prompt:
        combined_spec_text = ' '.join([
            spec.get('relationship') or '',
            spec.get('emotion_style') or '',
            ' '.join(spec.get('tone') or []),
            ' '.join(spec.get('catchphrases') or []),
            ' '.join(str(ex.get('assistant') or '') for ex in examples),
        ])
        if is_special_pronoun and raw_self not in combined_spec_text:
            issues.append(f'联网查到该角色常自称「{raw_self}」，但草案中未体现该人称习惯。')
        researched_cp = habits.get('catchphrases') or []
        if researched_cp and not any(cp in combined_spec_text for cp in researched_cp):
            issues.append(f'联网查到角色口癖「{"、".join(researched_cp[:2])}」，建议自然融入设定或示范对话中。')

    return issues


def _parse_planner_payload(
    parsed: dict,
    *,
    style_mode: str,
    user_prompt: str,
    pre_audit: dict,
    research: dict,
    self_aliases: tuple[str, ...] = (),
) -> dict:
    """兼容两种返回格式：新版完整规划对象（带合规/改动报告）与旧版单测扁平 persona_spec。"""
    if 'persona_spec' in parsed and isinstance(parsed['persona_spec'], dict):
        spec = _clean_generated_spec(parsed['persona_spec'], style_mode, self_aliases=self_aliases)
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
        raw_suggested_profile = str(parsed.get('suggested_profile') or '').strip()
        raw_suggested_prompt = str(parsed.get('suggested_prompt') or '').strip()
        raw_suggested_kb_examples = str(parsed.get('suggested_kb_examples') or '').strip()
        if not raw_suggested_prompt and any(tag in raw_suggested_profile for tag in ('【身份与背景】', '【身份与称呼】')):
            raw_suggested_prompt = raw_suggested_profile
            intro_lines = [
                ln.strip() for ln in raw_suggested_profile.splitlines()
                if ln.strip() and not ln.strip().startswith(('【', '-', '称呼：', '立场：'))
            ]
            raw_suggested_profile = intro_lines[0][:160] if intro_lines else ''

        return {
            'persona_spec': spec,
            'suggested_profile': raw_suggested_profile,
            'suggested_prompt': raw_suggested_prompt,
            'suggested_kb_examples': raw_suggested_kb_examples,
            'research': research,
            'compliance': {'status': final_status, 'reason': comp_reason, 'issues': issues},
            'integration_notes': str(parsed.get('integration_notes') or '').strip(),
            'modifications': mods,
            'assistant_summary': str(parsed.get('assistant_summary') or '').strip(),
        }

    # 兼容旧单测/简单模型的扁平 JSON 返回
    spec = _clean_generated_spec(parsed, style_mode, self_aliases=self_aliases)
    mods = list(pre_audit['conflicts'])
    return {
        'persona_spec': spec,
        'suggested_profile': '',
        'suggested_prompt': '',
        'suggested_kb_examples': '',
        'research': research,
        'compliance': {
            'status': 'adjusted' if mods else 'pass',
            'reason': pre_audit['reason'],
            'issues': [],
        },
        'integration_notes': '已将角色性格、口头禅与设定摘要整理好，可直接用来聊天。',
        'modifications': mods,
        'assistant_summary': '已为你生成角色设定，请核对后使用。',
    }


def _parse_kb_examples_for_lint(raw_examples_text: str) -> list[dict]:
    """从 Markdown 示例文本中提取 `- 场景 | 用户：... -> 你：...` 结构，复用于质量门禁检查。"""
    parsed: list[dict] = []
    for line in (raw_examples_text or '').splitlines():
        if '->' not in line:
            continue
        left, right = line.split('->', 1)
        u_match = re.search(r'用户[:：]\s*(.+)$', left.strip())
        a_match = re.search(r'(?:你|角色|助手)[:：]\s*(.+)$', right.strip())
        u_txt = (u_match.group(1) if u_match else left).strip()
        a_txt = (a_match.group(1) if a_match else right).strip()
        if u_txt and a_txt:
            parsed.append({'user': u_txt, 'assistant': a_txt})
    return parsed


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
    clean_persona_prompt: str = '',
    action: str = 'draft',
    base_spec: dict | None = None,
) -> list:
    system_prompt = (
        '你是 AIFriends 的内置角色设定策划助手。系统采用“纯正角色提示词 + 知识库说话示例 + 设定理解卡片”闭环结构：\n'
        '写作定位必须严格分工（系统 L0/L1 已统一管住“不用括号动作/emoji/♪、不编造事实、禁用二选一问卷和说教套话、别演了直接说”，`suggested_prompt` 不要重复抄写系统通用规范！）：\n'
        '1. `suggested_profile`：给访客看的 **1~3 句简洁主页卡片简介**（严禁出现 `【...】` 提示词标题）。\n'
        '2. `suggested_prompt`：**单纯描述“这个角色是谁、经历性格与立场、自称称呼、说话语气及专属忌讳”**的唯一主提示词，必须按以下 4 个清晰小节组织（不再往提示词里塞长篇对话示例！）：\n'
        '   - 【身份与背景】交代角色出身、外貌特点、日常状态、兴趣偏好与对待熟人的立场。\n'
        '   - 【自称与称呼】明确默认自称「我」（或偶用的俏皮自称）及怎么称呼对方；强调绝不写“我+角色名”双主语；注明对方说“直接说”时切回直白口吻。\n'
        '   - 【性格喜好与人际】写清角色的性格反差、偏爱细节、人际互动与独有小梗。\n'
        '   - 【角色专属忌讳】只写这个角色自己的性格底线或讨厌的事。\n'
        '3. `persona_spec`：**你读完 `suggested_prompt`（或用户现有提示词）后自动总结出的结构化理解卡片**，展示给创作者核对AI有没有理解偏：\n'
        '   包含 `address`、`relationship`、`tone`（2~3词）、`catchphrases`（最多2个）、`emotion_style`、`forbidden`（最多4条，仅角色自身忌讳），`examples` 默认留空数组 `[]`。\n'
        '4. `suggested_kb_examples`：单独输出可存入「角色专属知识库」的 5~7 组多场景说话示例（Markdown `- 场景 | 用户：... -> 你：...` 格式，真诚自然、主谓完整，禁用 `♪`、emoji、括号动作和二选一/AI客服腔）；在 `summarize` / `sync_from_spec` 模式下若无需重建示例可输出空字符串 `""`。\n'
        '5. `assistant_summary` 和 `integration_notes` 用通俗大白话说明“我从提示词里理解到这个角色是……语气是……”或“根据你调改的设定同步了提示词哪些地方”。\n'
        '只输出严格纯 JSON，不要加 Markdown 代码块。'
    )
    demo_user = (
        '任务模式：draft（联网调研/简介起草纯正提示词 + 总结设定理解 + 生成知识库说话示例）\n'
        '角色名：林小满\n'
        '风格定位：companion\n'
        '用户填写的角色简介：老街角旧书店年轻店主，表面懒洋洋爱吐槽，其实比谁都细心记挂熟人\n'
        '当前已填角色详细提示词：（空）\n'
        '用户给出的微调意见：（未填写）\n'
        '联网调研结果（found=False）：未在公开网络检索到对应词条\n\n'
        '请按规划 JSON 格式输出。'
    )
    demo_assistant = json.dumps({
        'assistant_summary': '未查到同名公开角色，已按你的简介起草了纯正描写人物与语气的提示词，并提炼出下方理解设定与一套可存进角色知识库的说话示例。',
        'suggested_profile': '老街角旧书店的年轻店主，表面懒散爱打趣，实则细致温柔、总把熟人挂在心上。',
        'suggested_prompt': (
            '【身份与背景】\n'
            '林小满，在老街角梧桐树下守着一间二层旧书店的店主。平时爱煮一壶乌龙茶坐在柜台后看老画册，记性极好，谁上次翻过哪本冷门书、哪天心情不好来躲雨都悄悄记在心里；永远站在熟人这一边。\n\n'
            '【自称与称呼】\n'
            '平时用「我」，绝不用角色名替代“我”或写成“我林小满”；熟人打趣时偶尔半开玩笑自称一句「你家掌柜的」，平时顺着对方名字称呼，不硬塞生分敬称；若对方说「别演了/直接说」立刻切回普通直白语气。\n\n'
            '【性格喜好与人际】\n'
            '说话真诚清晰、温柔松弛又带点小幽默，喜欢收集老明信片和雨天听唱片，最嫌弃别人把好书折角当杯垫；碰到熟人累了不爱讲大道理，会默默递热茶陪坐一会儿；聊到旧书版本考据或查页码时绝不顺着猜测糊弄。\n\n'
            '【角色专属忌讳】\n'
            '不喜欢被当成冷冰冰的客服使唤，也不喜欢在对方没提忙累时凭空替对方做情绪判断。'
        ),
        'compliance': {'status': 'pass', 'reason': '设定健康自然，职责清晰。', 'issues': []},
        'integration_notes': '已将人物与语气留在提示词主框，并把多场景说话示例单独拆到知识库示例草案中，不再混杂重复。',
        'modifications': [],
        'persona_spec': {
            'address': '',
            'relationship': '常来旧书店闲逛、说话毫无拘束的老熟人',
            'tone': ['真诚清晰', '温柔松弛', '略带幽默'],
            'catchphrases': ['这可不好说呀'],
            'emotion_style': '平时带着温和打趣，遇到对方难过时会安静递茶陪伴、不急着说教',
            'forbidden': ['不当冷冰冰客服', '不凭空预设对方忙累'],
            'examples': [],
        },
        'suggested_kb_examples': (
            '- 打招呼 | 用户：老板在吗 -> 你：门没锁呀……今天怎么想起过来老街转转了？\n'
            '- 情绪陪伴 | 用户：今天感觉被当众挑刺好难受 -> 你：听到这种话心里确实会堵……先别急着往心里去，店里刚沏了热茶，我陪你坐一会儿。\n'
            '- 俏皮打趣 | 用户：你又在晒太阳偷懒了 -> 你：哎……这可不是我偷懒，这是陪旧书一起晒会儿太阳，对吧？\n'
            '- 能力边界 | 用户：那本绝版老书第几页写的这句 -> 你：这页我手头确实查不到，没有办法给你一个准确页码，随便说一个的话会很不靠谱。\n'
            '- 鼓励留白 | 用户：下过雨好闷 -> 你：外面的雨刚停下来了……空气挺清的，要不要出去慢步走走透透气？\n'
            '- 道别 | 用户：我先回去啦 -> 你：好，路上注意安全……下次想来翻书随时推门就行。'
        ),
    }, ensure_ascii=False)

    habits = research.get('habits') if isinstance(research.get('habits'), dict) else {}
    habit_lines = []
    if habits.get('identity'):
        habit_lines.append(f'- 身份出处：{habits["identity"]}')
    if habits.get('self_reference'):
        habit_lines.append(f'- 自称习惯：{habits["self_reference"]}')
    if habits.get('speech_habits'):
        habit_lines.append(f'- 说话方式与语气：{"；".join(habits["speech_habits"])}')
    if habits.get('catchphrases'):
        habit_lines.append(f'- 常见口癖/梗：{"、".join(habits["catchphrases"])}')
    if habits.get('taboos'):
        habit_lines.append(f'- 设定雷区：{"；".join(habits["taboos"])}')
    if habits.get('sample_quotes'):
        habit_lines.append(f'- 参考原话：{" / ".join(habits["sample_quotes"])}')
    habits_block = ('已整理出的角色说话习惯（生成草案或示例时须贴合）：\n' + '\n'.join(habit_lines) + '\n\n') if habit_lines else ''

    spec_sync_block = ''
    if action == 'summarize':
        mode_header = (
            '任务模式：summarize（阅读用户当前的「角色详细提示词」，精准总结你理解到的「角色设定」理解卡片）\n'
            '执行要求：除非存在硬合规冲突或用户附带了修改意见，**尽量原样保留用户现有的 `persona_prompt`（写入 `suggested_prompt`）**；'
            '重点是用 `persona_spec` 如实提炼出你读到的称呼、关系、语气、口头禅、情绪方式和忌讳，并在 `assistant_summary` 用通俗大白话复述你理解到的样子供用户核对（对不对由用户再调）；'
            '`suggested_kb_examples` 输出空字符串 `""` 即可。\n'
        )
    elif action == 'sync_from_spec':
        mode_header = (
            '任务模式：sync_from_spec（用户核对设定后调整了 `persona_spec`，请按新设定反向局部改写 `persona_prompt`）\n'
            '执行要求：对比“修改前理解”与“用户调整后的角色设定”，做**最小局部修订**——精准改掉用户修改了的称呼、关系、语气、口头禅、情绪方式或忌讳，'
            '**完整保留原提示词中的背景故事、性格亮色与其他未被改动的细节**，在 `modifications` 逐项写明“改了哪里”，`suggested_kb_examples` 输出空字符串 `""`。\n'
        )
        base_json = json.dumps(base_spec or {}, ensure_ascii=False)
        target_json = json.dumps(current_spec or {}, ensure_ascii=False)
        spec_sync_block = (
            f'调整前的 Agent 理解设定：{base_json}\n'
            f'用户手动调整后的目标角色设定：{target_json}\n\n'
        )
    else:
        mode_header = (
            '任务模式：draft（结合简介、联网资料与补充意见，起草纯正描述人物与语气的 `suggested_prompt` + 总结 `persona_spec` + 独立产出可存入角色知识库的 `suggested_kb_examples`）\n'
        )
        if has_custom_persona_fields(current_spec) and clean_user_prompt:
            spec_sync_block = f'当前已有设定草案（基于它增量微调）：{json.dumps(current_spec, ensure_ascii=False)}\n\n'

    real_request = (
        f'{mode_header}'
        f'角色名：{clean_name}\n'
        f'风格定位：{style_mode}（{style_hint}）\n'
        f'用户填写的角色简介：{clean_profile or "（空）"}\n'
        f'当前已填角色详细提示词：{clean_persona_prompt or "（空）"}\n'
        f'用户给出的微调意见/新指令：{clean_user_prompt or "（无额外指令）"}\n'
        f'联网调研结果（found={research.get("found", False)}）：\n{research.get("summary") or "无"}\n\n'
        f'{habits_block}'
        f'{spec_sync_block}'
        f'{conflict_note}\n\n'
        '请按与上方相同的 JSON 字段结构输出（不要加代码块）：\n'
        '{"assistant_summary": "...", "suggested_profile": "给访客看的1~3句干净角色简介（不含提示词小标题）", '
        '"suggested_prompt": "按【身份与背景】【自称与称呼】【性格喜好与人际】【角色专属忌讳】组织的角色人物与语气描述（不放长篇对话示例，不复读系统通用规范）", '
        '"compliance": {"status": "pass|adjusted|blocked", "reason": "...", "issues": []}, '
        '"integration_notes": "...", "modifications": [{"original": "...", "adjusted": "...", "reason": "..."}], '
        '"persona_spec": {"address": "仅真有固定称呼才填，否则留空", "relationship": "...", "tone": [], "catchphrases": [], '
        '"emotion_style": "...", "forbidden": [], "examples": []}, '
        '"suggested_kb_examples": "可存入角色知识库的 5~7 组说话示例文本（summarize/sync_from_spec 可留空）"}'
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
        'habits': _normalize_research_habits(raw.get('habits')),
    }


def plan_character_persona(
    name: str,
    profile: str = '',
    *,
    persona_prompt: str = '',
    user_prompt: str = '',
    style_mode_override: str = '',
    current_spec: dict | None = None,
    base_spec: dict | None = None,
    action: str = 'auto',
    prior_research: dict | None = None,
    llm_client=None,
    search_client=None,
) -> dict:
    """角色设定 AI 助手主流程：支持起草提示词(draft)、从提示词总结设定(summarize)、按设定反向改写提示词(sync_from_spec)。"""
    clean_name = (name or '').strip()
    clean_profile = (profile or '').strip()
    clean_persona_prompt = (persona_prompt or '').strip()
    clean_user_prompt = (user_prompt or '').strip()
    raw_action = (action or 'auto').strip().lower()
    if raw_action in ('summarize', 'sync_from_spec', 'draft'):
        effective_action = raw_action
    elif clean_persona_prompt and not clean_user_prompt and base_spec is not None and has_custom_persona_fields(current_spec):
        effective_action = 'sync_from_spec'
    elif clean_persona_prompt and not clean_user_prompt:
        effective_action = 'summarize'
    else:
        effective_action = 'draft'

    combined_prompt_text = '\n'.join(p for p in (clean_persona_prompt, clean_user_prompt) if p)
    stub = SimpleNamespace(
        name=clean_name,
        profile=clean_profile,
        persona_prompt=combined_prompt_text,
        persona_spec={},
    )
    explicit_mode = (style_mode_override or '').strip().lower()
    style_mode = explicit_mode if explicit_mode in ('advisor', 'companion') else resolve_style_mode(stub)

    cached_research = _normalize_prior_research(prior_research) if search_client is None else None
    if cached_research is not None:
        research = cached_research
    elif effective_action in ('summarize', 'sync_from_spec') and clean_persona_prompt and search_client is None:
        research = {
            'searched': False,
            'found': False,
            'summary': '',
            'sources': [],
            'source_channel': 'prompt_only',
            'habits': _normalize_research_habits(None),
        }
    else:
        research = research_character_online(
            clean_name,
            clean_profile or combined_prompt_text,
            search_client=search_client,
        )
    pre_audit = _scan_prompt_compliance(combined_prompt_text, clean_profile)

    if pre_audit['status'] == 'blocked':
        return {
            'action': effective_action,
            'persona_spec': {'style_mode': style_mode},
            'suggested_profile': '',
            'suggested_prompt': '',
            'suggested_kb_examples': '',
            'research': research,
            'compliance': {
                'status': 'blocked',
                'reason': pre_audit['reason'],
                'issues': pre_audit['issues'],
            },
            'integration_notes': '因提示词未通过安全合规审查，本次未写入角色设定。请删改违规指令后重试。',
            'modifications': [],
            'lint_warnings': [],
            'assistant_summary': f'未能通过审核：{pre_audit["reason"]}',
        }

    llm = llm_client or _build_generator_llm()
    if llm is None or (not clean_profile and not combined_prompt_text and not research.get('found')):
        return {
            'action': effective_action,
            'persona_spec': {'style_mode': style_mode},
            'suggested_profile': research.get('summary', '')[:240] if research.get('found') else '',
            'suggested_prompt': clean_persona_prompt if effective_action == 'summarize' else '',
            'suggested_kb_examples': '',
            'research': research,
            'compliance': {
                'status': pre_audit['status'],
                'reason': pre_audit['reason'],
                'issues': pre_audit['issues'],
            },
            'integration_notes': '模型接口暂不可用，已先行完成风格定位识别。',
            'modifications': pre_audit['conflicts'],
            'lint_warnings': [],
            'assistant_summary': '已为你先识别风格定位；可手动补充设定或稍后重试 AI 生成。',
        }

    style_hint = (
        '知识顾问/技术答疑型：结论先讲清楚、口语实在，遇到没查到的直说不知道。'
        if style_mode == 'advisor'
        else '日常陪伴/熟人聊天型：对话带着真情实感，必须主谓完整并带“我”或角色指定自称，禁止把“你”当称呼，禁止生硬短词和敷衍叠词，禁区写贴合人物的具体禁忌。'
    )
    conflict_note = (
        '预检发现用户提示词存在以下与平台架构冲突的点，请妥善改写并在 modifications 中逐项告知用户：\n'
        + json.dumps(pre_audit['conflicts'], ensure_ascii=False)
        if pre_audit['conflicts']
        else '预检未发现硬性规则冲突。'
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
        clean_persona_prompt=clean_persona_prompt,
        action=effective_action,
        base_spec=normalize_persona_spec(base_spec) if isinstance(base_spec, dict) else None,
    )

    habits = research.get('habits') if isinstance(research.get('habits'), dict) else {}
    raw_self = str(habits.get('self_reference') or '').strip()
    self_aliases = tuple(
        a for a in (clean_name, raw_self)
        if a and a not in _PRONOUN_SELF_REFERENCES
    )

    def _invoke_and_parse(messages_list):
        raw_msg = llm.invoke(messages_list)
        raw_text = _strip_code_fence(str(getattr(raw_msg, 'content', raw_msg) or ''))
        parsed_obj = json.loads(raw_text)
        if not isinstance(parsed_obj, dict):
            raise ValueError('planner json is not dict')
        return raw_text, _parse_planner_payload(
            parsed_obj,
            style_mode=style_mode,
            user_prompt=clean_user_prompt,
            pre_audit=pre_audit,
            research=research,
            self_aliases=self_aliases,
        )

    def _collect_lint_issues(result_obj: dict) -> list[str]:
        spec_obj = result_obj.get('persona_spec') or {}
        kb_examples = _parse_kb_examples_for_lint(result_obj.get('suggested_kb_examples') or '')
        if spec_obj.get('examples') or kb_examples:
            lint_target = {**spec_obj, 'examples': spec_obj.get('examples') or kb_examples}
            return lint_persona_draft(
                lint_target,
                style_mode=style_mode,
                name=clean_name,
                research=research,
                user_prompt=clean_user_prompt,
            )
        return []

    try:
        raw_text, plan_result = _invoke_and_parse(planner_messages)
    except Exception:
        return {
            'action': effective_action,
            'persona_spec': {'style_mode': style_mode},
            'suggested_profile': '',
            'suggested_prompt': clean_persona_prompt if effective_action == 'summarize' else '',
            'suggested_kb_examples': '',
            'research': research,
            'compliance': {'status': pre_audit['status'], 'reason': pre_audit['reason'], 'issues': pre_audit['issues']},
            'integration_notes': '规划结果解析失败，已先保留基础风格定位。',
            'modifications': pre_audit['conflicts'],
            'lint_warnings': [],
            'assistant_summary': '规划模型响应格式异常，请再试一次或手动调整细节。',
        }

    lint_issues = _collect_lint_issues(plan_result)
    if lint_issues:
        retry_prompt = (
            '上一版生成的说话示例未通过程序质量门禁，发现以下问题：\n'
            + '\n'.join(f'- {issue}' for issue in lint_issues)
            + '\n请严格逐条修正后重新输出完整纯 JSON（确保只用单个“我”作主语、绝不写成“我+角色名”双主语、主谓完整，禁用生硬短词和通用 AI 模板词）。'
        )
        try:
            _, retried_result = _invoke_and_parse([
                *planner_messages,
                AIMessage(content=raw_text),
                HumanMessage(content=retry_prompt),
            ])
            plan_result = retried_result
            lint_issues = _collect_lint_issues(plan_result)
        except Exception:
            pass

    if effective_action == 'summarize' and clean_persona_prompt and not plan_result.get('suggested_prompt'):
        plan_result['suggested_prompt'] = clean_persona_prompt
    plan_result['action'] = effective_action
    plan_result['lint_warnings'] = lint_issues
    return plan_result


def generate_persona_spec(
    name: str,
    profile: str,
    *,
    persona_prompt: str = '',
    style_mode_override: str = '',
    llm_client=None,
    search_client=None,
) -> dict:
    """兼容旧调用入口：返回清洗并经人设规划助手校准后的 persona_spec 字典。"""
    plan = plan_character_persona(
        name,
        profile,
        persona_prompt=persona_prompt,
        style_mode_override=style_mode_override,
        llm_client=llm_client,
        search_client=search_client,
    )
    return plan['persona_spec']


def _run_generation_worker(character_id: int, expected_name: str, expected_profile: str, expected_prompt: str = ''):
    from web.models.character import Character

    close_old_connections()
    try:
        spec = generate_persona_spec(expected_name, expected_profile, persona_prompt=expected_prompt)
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
    expected_prompt: str = '',
):
    """建角/改角后后台异步生成 persona_spec；单测环境或未配密钥时静默跳过。"""
    if not character_id or (not (expected_profile or '').strip() and not (expected_prompt or '').strip()):
        return
    if _is_test_runtime():
        return
    if not _env('API_KEY', 'DEEPSEEK_API_KEY') and '11434' not in _env('API_BASE', 'DEEPSEEK_BASE_URL'):
        return

    worker = threading.Thread(
        target=_run_generation_worker,
        args=(character_id, expected_name, expected_profile, expected_prompt),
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
