"""通用日常闲聊情景体系、极速小模型情景判别（含连接池/缓存/并发预判）与入库期自动打标。"""
from __future__ import annotations

from collections import OrderedDict
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import json
import logging
import os
import re
import sys
import threading
import time

import httpx
import numpy as np

from web.redis_client import get_redis_client, get_redis_error_types, redis_key

logger = logging.getLogger(__name__)

# 9 个通用互动情景桶 + 0（专属设定回忆/普通杂谈/直白任务）
SCENARIO_SPECS: tuple[tuple[str, str, str, str], ...] = (
    ('1', 'greeting_reunion', '日常问候与重逢', '打招呼、早晚安问好、久别重逢、问候近况（最近在干嘛/好久没聊）'),
    ('2', 'happy_sharing', '开心分享与浪漫日常', '高兴、快乐、喜悦、兴奋、分享日常小确幸、好心情与喜欢的小事物'),
    ('3', 'praise_affection', '被夸奖与亲近心动', '夸奖外貌性格或能力、表达喜欢/信任/依赖、有你在真好'),
    ('4', 'playful_banter', '俏皮玩笑与轻松护短', '逗趣调侃、玩笑互怼、吃醋试探、俏皮边界接梗'),
    ('5', 'comfort_support', '低落烦恼与鼓励安慰', '难过、伤心、烦闷、焦虑、疲惫崩溃、自我怀疑、考前紧张、求鼓励祝福'),
    ('6', 'missing_companionship', '想念撒娇与长久陪伴', '想念对方、好久没见有点想你、黏人撒娇、深夜睡不着求陪、怕孤单分开、问会一直陪着吗'),
    ('7', 'repair_apology', '道歉赔礼与冷战和好', '对不起、认错赔礼、来晚了、哄别生气、不想冷战、和好'),
    ('8', 'invite_activity', '邀约互动与一起休息', '约一起做某事、逛街看星星、讲故事、累了找地方一起休息'),
    ('9', 'farewell_promise', '道别晚安与未来约定', '去睡啦、晚安告别、明天见、如果我离开了还会记得吗、重逢约定'),
    ('0', 'general_lore', '专属回忆与普通杂谈', '谈及角色自身背景故乡/往日身份/熟人回忆、具体信息询问、切回直白模式或非上述社交情景'),
)

CODE_TO_SCENARIO: dict[str, str] = {code: sid for code, sid, _, _ in SCENARIO_SPECS}
VALID_SCENARIO_IDS: frozenset[str] = frozenset(sid for _, sid, _, _ in SCENARIO_SPECS)

_CLASSIFIER_SYSTEM_PROMPT = (
    '你是角色扮演日常对话的情景路由器。判断用户当前这句话属于哪一类核心互动情景，只输出单个数字(0-9)，禁止任何解释：\n'
    '1 日常问候与重逢：打招呼、早安/晚安问好、久别重逢、问最近在干嘛/好久没聊\n'
    '2 开心分享与浪漫日常：高兴、快乐、喜悦、兴奋、分享日常小确幸、好心情、喜欢的事物或花草风景\n'
    '3 被夸奖与亲近心动：夸奖可爱/温柔/厉害、表达喜欢你/信任你/依赖你、有你在真好\n'
    '4 俏皮玩笑与轻松护短：逗趣调侃、玩笑互怼、吃醋试探、问还有什么本事\n'
    '5 低落烦恼与鼓励安慰：难过、伤心、烦闷、疲惫焦虑、迷茫、觉得自己不够好、面试紧张、求鼓励祝福\n'
    '6 想念撒娇与长久陪伴：想你、好久没见有点想你、黏人撒娇、深夜睡不着孤单求陪、问会一直陪着我吗/分开了还在身边吗\n'
    '7 道歉赔礼与冷战和好：对不起、认错、来晚了、别生气、不想冷战、和好\n'
    '8 邀约互动与一起休息：约一起看星星/出门/讲故事、累了找地方一起休息\n'
    '9 道别晚安与未来约定：准备去睡啦、晚安道别、明天见、如果我离开了/走远了还会记得吗、长远告别与重逢约定\n'
    '0 角色设定回忆与普通事务杂谈：问角色自身的过往经历/故乡/昔日形象与熟人回忆，或询问天气/时间/报错/让切直白模式等具体客观事务（注意：只要提到角色过去某个形态/往事或天气报错，即使带有一点感情也选0）'
)

_SCENARIO_SECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ('repair_apology', re.compile(r'道歉|和好|冷战|认错|赔礼')),
    ('praise_affection', re.compile(r'被夸|夸奖|被喜欢|亲近|心动|官夸')),
    ('playful_banter', re.compile(r'俏皮|玩笑|互怼|护短|官俏|吃醋|逗趣')),
    ('comfort_support', re.compile(r'鼓励|祝福|烦恼|低落|情绪安慰|官励')),
    ('missing_companionship', re.compile(r'想念|撒娇|陪伴|关心')),
    ('invite_activity', re.compile(r'邀约|一起休息|一起做')),
    ('farewell_promise', re.compile(r'道别|晚安|告别|约定重逢')),
    ('greeting_reunion', re.compile(r'问候|初次见面|重逢|打招呼|早安')),
    ('happy_sharing', re.compile(r'爱好|浪漫|分享|开心|快乐|喜悦|兴高采烈')),
    ('general_lore', re.compile(r'故乡|设定|人物档案|诚实边界|神谕|迷迷|黄金裔|关于自己')),
)

_STRONG_QUERY_SCENARIO_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ('repair_apology', re.compile(r'对不起|抱歉|别生气|原谅|和好|冷战|是我的错|来晚了')),
    ('missing_companionship', re.compile(r'想你|想我|一直陪着|陪在我身边|不会分开|别离开|睡不着|好孤单|留下来陪')),
    ('farewell_promise', re.compile(r'先去睡|晚安|明天见|再见啦|我要睡了|我离开了|还会记得我')),
    ('greeting_reunion', re.compile(r'^(?:你好|您好|嗨|哈喽|早安|早上好|午安|在吗|在不在)|好久没聊|你在干嘛|好久不见(?!.*想)')),
    ('praise_affection', re.compile(r'好可爱|越看越喜欢|越来越喜欢|有你在真好|很依赖你|你好温柔|你很特别|夸你')),
    ('invite_activity', re.compile(r'要不要一起|一起去|看星星|找个地方.*休息|给我讲个故事')),
    ('comfort_support', re.compile(r'扛不住|烦心事|没有意义|不够好|比不过别人|好迷茫|想放弃|有点紧张|没底|做不好|心情不好|难受|焦虑|压力好大')),
    ('happy_sharing', re.compile(r'心情.*变好|好开心|真高兴|好快乐|好喜悦|太棒了|买了一束|粉色的小花|好漂亮啊')),
    ('playful_banter', re.compile(r'小算盘|坏主意|厉害本事|偷懒|吃醋|又在哄我|脸红了吧|学我说话')),
)

_VOICE_SECTION_DIRECT_MAP: dict[str, str] = {
    '问候': 'greeting_reunion',
    '初次见面': 'greeting_reunion',
    '道别': 'farewell_promise',
    '烦恼': 'comfort_support',
    '回途•返回同行': 'missing_companionship',
}

_DIALOGUE_PAIR_BLOCK_RE = re.compile(
    r'(?:^|\n)(?=-?\s*(?:用户(?:说)?\s*[:：]|###\s+))',
    re.MULTILINE,
)

_CACHE_LOCK = threading.Lock()
_SCENARIO_CACHE: OrderedDict[tuple[str, str], tuple[str, float]] = OrderedDict()
_SCENARIO_CACHE_MAX = 512
_SCENARIO_CACHE_TTL_S = 3600.0

_CLIENT_LOCK = threading.Lock()
_HTTP_CLIENT: httpx.Client | None = None
_EXECUTOR = ThreadPoolExecutor(max_workers=4, thread_name_prefix='scenario-clf')

_INFLIGHT_LOCK = threading.Lock()
_INFLIGHT_FUTURES: dict[str, Future] = {}

_PROTO_LOCK = threading.Lock()
_PROTO_CACHE: dict[int, tuple[tuple[str, np.ndarray], ...]] = {}


@dataclass(frozen=True)
class ScenarioPrediction:
    scenario_id: str
    source: str  # 'cache' | 'llm' | 'fallback'
    latency_ms: float = 0.0


def _is_test_runtime() -> bool:
    return 'test' in sys.argv or bool(os.getenv('PYTEST_CURRENT_TEST'))


def _get_http_client() -> httpx.Client:
    global _HTTP_CLIENT
    with _CLIENT_LOCK:
        if _HTTP_CLIENT is None:
            _HTTP_CLIENT = httpx.Client(
                timeout=httpx.Timeout(1.2, connect=0.6),
                limits=httpx.Limits(max_keepalive_connections=8, max_connections=16, keepalive_expiry=60.0),
            )
        return _HTTP_CLIENT


def clear_scenario_caches() -> None:
    """清空情景分类结果缓存与异步任务表（测试或热重建时调用）。"""
    with _CACHE_LOCK:
        _SCENARIO_CACHE.clear()
    with _INFLIGHT_LOCK:
        _INFLIGHT_FUTURES.clear()
    with _PROTO_LOCK:
        _PROTO_CACHE.clear()


def _normalize_query(text: str) -> str:
    return re.sub(r'\s+', ' ', str(text or '').strip())


def _scenario_redis_key(key: tuple[str, str]) -> str:
    raw = json.dumps([key[0], key[1]], ensure_ascii=False).encode('utf-8')
    digest = hashlib.sha256(raw).hexdigest()[:32]
    return redis_key(f'scenario:v1:{digest}')


def _cache_get_l1(key: tuple[str, str]) -> str | None:
    now_ts = time.monotonic()
    with _CACHE_LOCK:
        hit = _SCENARIO_CACHE.get(key)
        if hit is None:
            return None
        sid, expires_at = hit
        if expires_at < now_ts:
            _SCENARIO_CACHE.pop(key, None)
            return None
        _SCENARIO_CACHE.move_to_end(key)
        return sid


def _cache_put_l1(key: tuple[str, str], scenario_id: str) -> None:
    expires_at = time.monotonic() + _SCENARIO_CACHE_TTL_S
    with _CACHE_LOCK:
        _SCENARIO_CACHE[key] = (scenario_id, expires_at)
        _SCENARIO_CACHE.move_to_end(key)
        while len(_SCENARIO_CACHE) > _SCENARIO_CACHE_MAX:
            _SCENARIO_CACHE.popitem(last=False)


def _cache_get(key: tuple[str, str]) -> str | None:
    sid = _cache_get_l1(key)
    if sid is not None:
        return sid
    client = get_redis_client()
    if client is None:
        return None
    try:
        raw = client.get(_scenario_redis_key(key))
    except get_redis_error_types() as exc:
        logger.warning('Redis 情景缓存读取异常: %s', exc)
        return None
    if raw is None:
        return None
    remote_sid = (raw.decode('utf-8', errors='replace') if isinstance(raw, bytes) else str(raw)).strip()
    if remote_sid not in VALID_SCENARIO_IDS:
        return None
    _cache_put_l1(key, remote_sid)
    return remote_sid


def _cache_put(key: tuple[str, str], scenario_id: str) -> None:
    if scenario_id not in VALID_SCENARIO_IDS:
        return
    _cache_put_l1(key, scenario_id)
    client = get_redis_client()
    if client is None:
        return
    try:
        client.setex(_scenario_redis_key(key), max(60, int(_SCENARIO_CACHE_TTL_S)), scenario_id)
    except get_redis_error_types() as exc:
        logger.warning('Redis 情景缓存写入异常: %s', exc)


def _rule_scenario_match(text: str) -> str | None:
    clean = _normalize_query(text)
    if not clean:
        return None
    for sid, pattern in _STRONG_QUERY_SCENARIO_PATTERNS:
        if pattern.search(clean):
            return sid
    return None


def _get_proto_vectors(embedder) -> tuple[tuple[str, np.ndarray], ...] | None:
    if embedder is None or not hasattr(embedder, 'embed_query'):
        return None
    emb_id = id(embedder)
    with _PROTO_LOCK:
        cached = _PROTO_CACHE.get(emb_id)
        if cached is not None:
            return cached
    entries: list[tuple[str, np.ndarray]] = []
    for _code, sid, name, desc in SCENARIO_SPECS:
        if sid == 'general_lore':
            continue
        try:
            vec = np.asarray(embedder.embed_query(f'{name}：{desc}'), dtype=np.float32)
        except Exception:
            return None
        norm = float(np.linalg.norm(vec))
        if norm > 1e-8:
            entries.append((sid, vec / norm))
    if not entries:
        return None
    packed = tuple(entries)
    with _PROTO_LOCK:
        _PROTO_CACHE[emb_id] = packed
    return packed


def infer_query_scenario_fallback(
    query: str,
    *,
    query_vec: list[float] | np.ndarray | None = None,
    embedder=None,
) -> str:
    """无外网小模型可用或超时时的 0ms 本地情景降级判别。"""
    ruled = _rule_scenario_match(query)
    if ruled is not None:
        return ruled
    if query_vec is not None and embedder is not None:
        protos = _get_proto_vectors(embedder)
        if protos:
            q_arr = np.asarray(query_vec, dtype=np.float32)
            q_norm = float(np.linalg.norm(q_arr))
            if q_norm > 1e-8:
                q_unit = q_arr / q_norm
                scored = sorted(
                    ((float(np.dot(q_unit, p_vec)), sid) for sid, p_vec in protos),
                    reverse=True,
                )
                if len(scored) >= 2 and scored[0][0] >= 0.48 and (scored[0][0] - scored[1][0]) >= 0.02:
                    return scored[0][1]
    return 'general_lore'


def _classifier_endpoint_config() -> tuple[str, str, str, dict] | None:
    """优先使用百炼 qwen-flash（无思考直出极快）；未配百炼时回落当前非本地对话模型（禁思考）。"""
    dash_key = (os.getenv('DASHSCOPE_API_KEY') or '').strip()
    if dash_key:
        model = (os.getenv('SCENARIO_CLASSIFIER_MODEL') or 'qwen-flash').strip()
        base = (os.getenv('DASHSCOPE_COMPAT_BASE_URL') or 'https://dashscope.aliyuncs.com/compatible-mode/v1').rstrip('/')
        return (f'{base}/chat/completions', dash_key, model, {'enable_thinking': False})

    chat_base = (os.getenv('API_BASE') or os.getenv('DEEPSEEK_BASE_URL') or '').strip().rstrip('/')
    chat_key = (os.getenv('API_KEY') or os.getenv('DEEPSEEK_API_KEY') or '').strip()
    if not (chat_base and chat_key) or '11434' in chat_base:
        return None
    model = (os.getenv('SCENARIO_CLASSIFIER_MODEL') or os.getenv('CHAT_MODEL') or os.getenv('DEEPSEEK_MODEL') or 'deepseek-chat').strip()
    extra = {'thinking': {'type': 'disabled'}} if 'deepseek' in chat_base or model.startswith('deepseek') else {}
    return (f'{chat_base}/chat/completions', chat_key, model, extra)


def _parse_classifier_code(raw_text: str) -> str | None:
    text = (raw_text or '').strip()
    if not text:
        return None
    m = re.search(r'[0-9]', text)
    if m:
        return CODE_TO_SCENARIO.get(m.group(0))
    for sid in VALID_SCENARIO_IDS:
        if sid in text:
            return sid
    return None


def classify_chat_scenario(
    query: str,
    *,
    prev_assistant_text: str = '',
    allow_llm: bool | None = None,
    timeout_s: float | None = None,
    query_vec: list[float] | np.ndarray | None = None,
    embedder=None,
) -> ScenarioPrediction:
    """用极速小模型判别当前对话所属通用情景；命中缓存 0ms，失败或超时立即无感回退本地兜底。"""
    norm_q = _normalize_query(query)
    if not norm_q:
        return ScenarioPrediction('general_lore', 'fallback', 0.0)
    prev_hint = _normalize_query(prev_assistant_text)[-60:]
    cache_key = (norm_q, prev_hint)

    cached = _cache_get(cache_key)
    if cached is not None:
        return ScenarioPrediction(cached, 'cache', 0.0)

    use_llm = (not _is_test_runtime()) if allow_llm is None else bool(allow_llm)
    cfg = _classifier_endpoint_config() if use_llm else None
    if cfg is None:
        sid = infer_query_scenario_fallback(norm_q, query_vec=query_vec, embedder=embedder)
        return ScenarioPrediction(sid, 'fallback', 0.0)

    url, api_key, model, extra = cfg
    user_payload = f'上轮助手：{prev_hint}\n本轮用户：{norm_q}' if prev_hint else norm_q
    req_timeout = timeout_s if timeout_s is not None else float(os.getenv('SCENARIO_CLASSIFY_TIMEOUT_S') or '0.9')
    t0 = time.perf_counter()
    try:
        resp = _get_http_client().post(
            url,
            headers={'Authorization': f'Bearer {api_key}'},
            json={
                'model': model,
                'messages': [
                    {'role': 'system', 'content': _CLASSIFIER_SYSTEM_PROMPT},
                    {'role': 'user', 'content': user_payload},
                ],
                'temperature': 0.0,
                'max_tokens': 2,
                **extra,
            },
            timeout=req_timeout,
        )
        dt_ms = (time.perf_counter() - t0) * 1000.0
        if resp.status_code == 200:
            content = ((resp.json().get('choices') or [{}])[0].get('message') or {}).get('content', '')
            parsed = _parse_classifier_code(content)
            if parsed is not None:
                _cache_put(cache_key, parsed)
                return ScenarioPrediction(parsed, 'llm', round(dt_ms, 2))
    except Exception:
        pass

    dt_ms = (time.perf_counter() - t0) * 1000.0
    sid = infer_query_scenario_fallback(norm_q, query_vec=query_vec, embedder=embedder)
    return ScenarioPrediction(sid, 'fallback', round(dt_ms, 2))


def submit_scenario_classification(
    turn_id: str,
    query: str,
    *,
    prev_assistant_text: str = '',
    allow_llm: bool | None = None,
) -> Future | None:
    """在主链路构造提示词与计算向量之前并发起飞情景分类，将网络耗时与准备阶段重叠。"""
    tid = str(turn_id or '').strip()
    norm_q = _normalize_query(query)
    if not (tid and norm_q):
        return None
    prev_hint = _normalize_query(prev_assistant_text)[-60:]
    if _cache_get((norm_q, prev_hint)) is not None:
        return None
    use_llm = (not _is_test_runtime()) if allow_llm is None else bool(allow_llm)
    if not use_llm or _classifier_endpoint_config() is None:
        return None
    with _INFLIGHT_LOCK:
        if len(_INFLIGHT_FUTURES) > 128:
            done_keys = [k for k, f in _INFLIGHT_FUTURES.items() if f.done()]
            for k in done_keys:
                _INFLIGHT_FUTURES.pop(k, None)
        fut = _EXECUTOR.submit(
            classify_chat_scenario,
            norm_q,
            prev_assistant_text=prev_hint,
            allow_llm=True,
        )
        _INFLIGHT_FUTURES[tid] = fut
        return fut


def consume_scenario_classification(
    turn_id: str | None,
    query: str,
    *,
    prev_assistant_text: str = '',
    allow_llm: bool | None = None,
    timeout_s: float = 0.85,
    query_vec: list[float] | np.ndarray | None = None,
    embedder=None,
) -> ScenarioPrediction:
    """回收并发提前起飞的分类结果；若尚未预提交则即时同步调用或回退。"""
    tid = str(turn_id or '').strip()
    if tid:
        with _INFLIGHT_LOCK:
            fut = _INFLIGHT_FUTURES.pop(tid, None)
        if fut is not None:
            try:
                return fut.result(timeout=timeout_s)
            except Exception:
                sid = infer_query_scenario_fallback(query, query_vec=query_vec, embedder=embedder)
                return ScenarioPrediction(sid, 'fallback', 0.0)
    return classify_chat_scenario(
        query,
        prev_assistant_text=prev_assistant_text,
        allow_llm=allow_llm,
        timeout_s=timeout_s,
        query_vec=query_vec,
        embedder=embedder,
    )


def infer_chunk_scenario(source: str, section: str, content: str) -> str:
    """入库/冷启动时给风格切片自动标注标准 scenario_id（零额外模型调用、跨角色通用）。"""
    sec = (section or '').strip()
    src = (source or '').strip()
    body = (content or '').strip()

    # 1. 强句级直判（兼容“同一大节内混有睡眠陪伴、切回直白等特例示例”）
    if re.search(r'别演了|直接(?:帮我|说)|这段报错|算算明天.*下雨|几点钟准时', body):
        return 'general_lore'
    if re.search(r'睡不着.*好安静|我就在这儿轻轻陪你待一会儿', body):
        return 'missing_companionship'

    # 2. 官方语音常见单字小节映射
    if sec in _VOICE_SECTION_DIRECT_MAP:
        return _VOICE_SECTION_DIRECT_MAP[sec]
    if sec.startswith(('爱好•', '闲谈•', '记忆与愿景')):
        return 'happy_sharing' if sec.startswith(('爱好•', '闲谈•')) else 'general_lore'
    if sec.startswith(('关于自己', '关于「')):
        return 'general_lore'

    # 3. 显式场景小节名（对 v3 / 新上传示例文档几乎 100% 命中）
    for sid, pat in _SCENARIO_SECTION_PATTERNS:
        if pat.search(sec):
            return sid

    # 4. 非显式小节名的任意用户角色示例文档，基于“用户说”提问语义兜底归类
    user_line = ''
    m_user = re.search(r'用户(?:说)?\s*[:：]\s*[「“]?([^\n」”]+)', body)
    if m_user:
        user_line = m_user.group(1).strip()
    if user_line:
        matched = _rule_scenario_match(user_line)
        if matched is not None:
            return matched

    # 对确实带“示例/对话”来源但未识别出特定场景的切片统一标记为通用，不混入情绪桶
    if re.search(r'示例|对话|口吻|语录', f'{src}\n{sec}'):
        return 'general_lore'
    return ''


def split_dialogue_examples_if_needed(text: str, section: str = '') -> list[str]:
    """当一个小节内打包了多组 `- 用户说：` 对话示例时，自动拆分为单条示例独立切片并保留小节头。"""
    raw = (text or '').strip()
    if not raw:
        return []
    pair_starts = [m.start() for m in re.finditer(r'(?:^|\n)-\s*用户(?:说)?\s*[:：]', raw)]
    if len(pair_starts) < 2:
        return [raw]

    # 保留首条示例前的小节标题（如 ## 初次见面与重逢问候）
    prefix = raw[:pair_starts[0]].strip()
    header_lines = [ln for ln in prefix.splitlines() if ln.strip().startswith('#')]
    header = '\n'.join(header_lines).strip()
    if not header and section and section != '（无小节）':
        header = f'## {section}'

    chunks: list[str] = []
    for idx, start in enumerate(pair_starts):
        end = pair_starts[idx + 1] if idx + 1 < len(pair_starts) else len(raw)
        segment = raw[start:end].strip()
        if not segment:
            continue
        chunks.append(f'{header}\n{segment}'.strip() if header else segment)
    return chunks or [raw]
