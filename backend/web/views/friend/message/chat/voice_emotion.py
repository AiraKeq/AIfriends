"""动态语音情绪、隐式心智标签解析与 CosyVoice 参数映射。"""
import re

VALID_EMOTIONS = ('neutral', 'angry', 'sad', 'happy')

EMOTION_ALIASES = {
    'neutral': 'neutral',
    'gentle': 'neutral',
    'calm': 'neutral',
    'angry': 'angry',
    'sad': 'sad',
    'happy': 'happy',
}

# CosyVoice 合成参数档位：同一套复刻音色下通过 instruction + rate + pitch + volume 拉开情绪区分度。
# 注意：instruction 自由描述仅在 cosyvoice-v3.5-* 系列启用，避免旧版系统音色报参数异常。
EMOTION_PROFILES = {
    'neutral': {
        'rate': 1.0,
        'pitch': 1.0,
        'volume': 50,
        'instruction': '',
    },
    'angry': {
        'rate': 1.06,
        'pitch': 0.94,
        'volume': 66,
        'instruction': '请用冰冷、严厉、极具压迫感和威慑力的语气训斥对方，咬字重而干脆，不要温柔。',
    },
    'sad': {
        'rate': 0.94,
        'pitch': 0.97,
        'volume': 46,
        'instruction': '请用轻柔、心疼、温暖安慰的语气说话，语速舒缓。',
    },
    'happy': {
        'rate': 1.06,
        'pitch': 1.02,
        'volume': 55,
        'instruction': '用轻快、开心、富有笑意和活力的语气说话。',
    },
}

VOICE_EMOTION_PROMPT_INSTRUCTION = (
    '【语音情绪标签】请在回复的最开头先输出且仅输出一个情绪标签，用于驱动语音语气，不要加任何解释，也不要在正文中重复：\n'
    '[neutral]（平静/温和/日常）\n'
    '[angry]（生气/训斥/冷漠发火）\n'
    '[sad]（伤心/低落/委屈）\n'
    '[happy]（开心/兴奋/轻快）\n'
    '标签后紧接给用户的自然口语正文，正文禁止出现方括号标签。'
)

# Proto D 修正版统一协议：用纯方括号紧凑心智标签同时承载情绪（供语音与情绪延续）和直觉反应，杜绝孤立 `>` 符号泄漏。
MIND_MONOLOGUE_PROMPT_INSTRUCTION = (
    '【极简隐式心智协议】当直接开口回复用户（非调用工具）时，必须在整段回复的最开头输出一行隐藏标签：\n'
    '[m|情绪分类|心情词|张力0到9|直觉反应]\n'
    '其中“情绪分类”只能填 neutral、angry、sad、happy 之一；“心情词”2到4字；“张力”0到9整数；“直觉反应”不超过8字。\n'
    '例如：[m|angry|窝火|5|这也太气人了吧] 昨天赶稿到两点……\n'
    '注意：如果需要调用任何工具，正文和标签都不要输出，直接发起工具调用；只有不调工具、直接给用户回话时才带这行标签，正文里严禁出现方括号、尖括号或心理描写。'
)

_SIMPLE_TAG_RE = re.compile(r'^\s*\[([a-zA-Z]+)\](?:[ \t]+|(?:\r?\n)+)?(.*)$', re.DOTALL)
_MIND_TAG_RE = re.compile(r'^\s*\[[mM]\|([^\[\]\r\n]+)\](?:[ \t]+|(?:\r?\n)+)?(.*)$', re.DOTALL)
_INLINE_MIND_TAG_RE = re.compile(r'\[[mM]\|([^\[\]\r\n]+)\](?:[ \t]+|(?:\r?\n)+)?')
_MAX_SIMPLE_PREFIX_LEN = 16
_MAX_MIND_PREFIX_LEN = 72

_OPENER_STIFF_RE = re.compile(
    r'^\s*(?:那挺好|挺好的|挺好|还行吧|还行|挺不错|不错的|那行|行行行|好好好|对对对|是是是|'
    r'总而言之|综上所述|值得一提的是|换句话说|具体而言|归根结底|很高兴为你|很高兴能为你|当然可以)[，,！!。.\s]+(.+)$',
    re.DOTALL,
)
_OPENER_CHOPPY_GREETING_RE = re.compile(r'^\s*你好你好([，,！!、\s]*)')
_OPENER_CHOPPY_DENIAL_RE = re.compile(r'^\s*没有没有([，,！!、\s]*)')
_OPENER_CS_SELF_RE = re.compile(r'^\s*我这边(?=[也先在刚去就正看给帮])')
_OPENER_PREFIX_CANDIDATES = (
    '那挺好', '挺好的', '挺好', '还行吧', '还行', '挺不错', '不错的', '那行',
    '行行行', '好好好', '对对对', '是是是', '你好你好', '没有没有', '我这边',
    '总而言之', '综上所述', '值得一提的是', '换句话说', '具体而言', '归根结底',
    '很高兴为你', '很高兴能为你', '当然可以',
)
_MAX_OPENER_GUARD_LEN = 20
_TRAILING_BINARY_CHOICE_RE = re.compile(
    r'([，,。\.！!？?…]+)\s*(?:你(?:现在|到底|其实|究竟)?(?:是不是|是|更(?:想|怕|担心|希望|倾向|喜欢))|是不是|是|更(?:想|怕))?[^，,。！？\n]{1,28}[，,、]\s*还是\s*[^。！？\n]{1,28}[？?]+\s*$'
)
_TRAILING_AI_BOILERPLATE_RE = re.compile(
    r'([，,。\.！!？?…]+)\s*(?:'
    r'(?:如果|若)(?:你|您)?还有(?:其他|任何|别的)?问题[^。！？\n]{0,14}(?:随时告诉我|随时问我|欢迎继续问我)|'
    r'还有什么(?:我)?可以帮(?:到)?(?:你|您)的?(?:吗|嘛)?|'
    r'有什么(?:需要)?(?:我)?帮(?:你|您)的?(?:吗|嘛)?|'
    r'希望能?(?:对你|对您)?(?:有所)?帮(?:助|到你)|'
    r'希望这能帮到你|'
    r'祝(?:你|您)(?:今天|生活)?愉快|'
    r'随时为(?:你|您)(?:服务|效劳)'
    r')[。！!？?\s]*$'
)
_BINARY_CLAUSE_TRIGGER_RE = re.compile(
    r'[，,。\.！!？?…]*\s*(?:你(?:现在|到底|究竟|其实)?(?:是不是|更(?:想|怕|担心|希望|倾向|喜欢)|是(?:因为|为了|想|怕))|是不是|还是|还有什么|(?:如果|若)(?:你|您)?还有|希望能?帮|希望这能帮到你|有什么(?:需要)?(?:我)?帮|祝(?:你|您)|随时为(?:你|您))'
)
_MAX_BINARY_TAIL_HOLD_LEN = 64
_ALIAS_SUFFIX_RE = re.compile(r'[\u4e00-\u9fff]{1,4}(?:娘|姬|酱|君|喵)')
_GENERIC_ALIAS_SKIP = {'姑娘', '大娘', '新娘', '老娘', '小娘', '红娘', '伴娘'}


def collect_character_aliases(character) -> tuple[str, ...]:
    """收集角色名及其衍生昵称（如大肥鱼/鲸鱼娘），用于拦截“我+角色名”双主语叠词。"""
    if character is None:
        return ()
    aliases: list[str] = []
    name = str(getattr(character, 'name', '') or '').strip()
    if len(name) >= 2:
        aliases.append(name)
    text_pool = [
        str(getattr(character, 'profile', '') or ''),
        str(getattr(character, 'persona_prompt', '') or ''),
    ]
    spec = getattr(character, 'persona_spec', None)
    if isinstance(spec, dict):
        text_pool.append(str(spec.get('relationship') or ''))
        text_pool.append(str(spec.get('emotion_style') or ''))
        text_pool.extend(str(item) for item in (spec.get('catchphrases') or []))
        for ex in (spec.get('examples') or []):
            if isinstance(ex, dict):
                text_pool.append(str(ex.get('assistant') or ''))
    for match in _ALIAS_SUFFIX_RE.findall(' '.join(text_pool)):
        if match not in aliases and match not in _GENERIC_ALIAS_SKIP:
            aliases.append(match)
    return tuple(sorted(aliases, key=len, reverse=True))


def strip_stacked_self_subject(text: str, self_aliases: tuple[str, ...] | list[str] = ()) -> str:
    """将分句开头的「我+角色名」双主语或直接用「角色名+自述动作」替换成单个“我”，保留“我叫XX/喊我XX”。"""
    if not text or not self_aliases:
        return text
    clean_aliases = sorted(
        {str(a).strip() for a in self_aliases if len(str(a).strip()) >= 2},
        key=len,
        reverse=True,
    )
    if not clean_aliases:
        return text
    escaped = '|'.join(re.escape(a) for a in clean_aliases)
    if '我' in text:
        stacked_pat = re.compile(rf'(^|[，,。\.！!？?、\s~～…])我\s*(?:{escaped})')
        text = stacked_pat.sub(r'\1我', text)
    third_person_pat = re.compile(
        rf'(^|[，,。\.！!？?、\s~～…])(?:{escaped})'
        r'(?=(?:刚|才刚|正|先|现在|刚才|已经|本来|打算|准备|还在|也在|也想|也刚|要去|想去|先去|睡醒|饿了|困了))'
    )
    return third_person_pat.sub(r'\1我', text)


def strip_trailing_binary_choice_question(text: str) -> str:
    """代码层兜底移除句尾违禁的“是/是不是……还是……”二选一审讯提问与常见 AI 客服收尾套话。"""
    raw = text or ''
    if not raw:
        return raw

    # 先清理常见 AI 客服收尾套话（如“还有什么我可以帮你的吗？”“希望这能帮到你”）
    m_ai = _TRAILING_AI_BOILERPLATE_RE.search(raw)
    if m_ai:
        prefix_ai = raw[:m_ai.start()].rstrip()
        sep_ai = m_ai.group(1).strip()
        if len(re.sub(r'[，,。\.！!？?、\s~～…]', '', prefix_ai)) >= 6:
            if sep_ai in ('。', '！', '!', '？', '?', '…'):
                raw = f'{prefix_ai}{"……" if sep_ai == "…" and not prefix_ai.endswith("…") else (sep_ai if sep_ai != "…" else "")}'
            else:
                raw = f'{prefix_ai.rstrip("，,、")}。'

    if '还是' not in raw or ('？' not in raw and '?' not in raw):
        return raw
    match = _TRAILING_BINARY_CHOICE_RE.search(raw)
    if not match:
        return raw
    prefix = raw[:match.start()].rstrip()
    sep = match.group(1).strip()
    meaningful_prefix = re.sub(r'[，,。\.！!？?、\s~～…]', '', prefix)
    if len(meaningful_prefix) < 6:
        return raw
    if sep in ('。', '！', '!', '？', '?', '…'):
        return f'{prefix}{"……" if sep == "…" and not prefix.endswith("…") else (sep if sep != "…" else "")}'
    if prefix.endswith(('。', '！', '!', '？', '?', '……')):
        return prefix
    if prefix.endswith((',', '，', '、')):
        prefix = prefix[:-1].rstrip()
    return f'{prefix}……'


def sanitize_reply_opener(text: str, *, self_aliases: tuple[str, ...] | list[str] = ()) -> str:
    """代码层清理回复句首生硬短词、敷衍叠词、“我这边”客服腔、“我+角色名”双主语及尾部二选一问句。"""
    cleaned = text or ''
    if not cleaned:
        return ''
    cleaned = _OPENER_CHOPPY_GREETING_RE.sub(r'你好呀\1', cleaned)
    cleaned = _OPENER_CHOPPY_DENIAL_RE.sub(r'没有啦\1', cleaned)
    m_stiff = _OPENER_STIFF_RE.match(cleaned)
    if m_stiff:
        rest = m_stiff.group(1).lstrip()
        if len(re.sub(r'[，,。\.！!？?、\s~～…]', '', rest)) >= 4:
            cleaned = rest
    cleaned = _OPENER_CS_SELF_RE.sub('我', cleaned)
    cleaned = strip_stacked_self_subject(cleaned, self_aliases)
    return strip_trailing_binary_choice_question(cleaned)


class ChatOpenerGuard:
    """流式首句与双主语门禁：正常文本零延迟透传，命中生硬前缀或分句“我+角色名”时微缓冲并自动清洗。"""

    def __init__(self, *, self_aliases: tuple[str, ...] | list[str] = ()):
        self._buf = ''
        self._resolved = False
        self._aliases = tuple(sorted(
            {str(a).strip() for a in self_aliases if len(str(a).strip()) >= 2},
            key=len,
            reverse=True,
        ))
        self._alias_max_len = max((len(a) for a in self._aliases), default=0)
        self._subj_buf = ''
        self._binary_buf = ''
        self._emitted_meaningful = 0
        self._last_emitted_sep = ''

    def _can_match_candidate(self, trimmed: str) -> bool:
        if any(cand.startswith(trimmed) for cand in _OPENER_PREFIX_CANDIDATES):
            return True
        for cand in _OPENER_PREFIX_CANDIDATES:
            if trimmed.startswith(cand) and len(trimmed) < _MAX_OPENER_GUARD_LEN:
                # 命中目标词后多看几个续句字符，确保剔除后仍有完整句子再放行
                tail = trimmed[len(cand):]
                meaningful_tail = re.sub(r'[，,。\.！!？?、\s~～…]', '', tail)
                if cand == '我这边' and len(tail) == 0:
                    return True
                if cand != '我这边' and len(meaningful_tail) < 4:
                    return True
        return False

    def _filter_stacked_subject_stream(self, chunk: str) -> str:
        if not self._aliases:
            return chunk
        if not self._subj_buf and '我' not in chunk and not any(a[0] in chunk for a in self._aliases):
            return chunk
        buf = self._subj_buf + chunk
        self._subj_buf = ''
        # 先把已完整出现的双主语或第三人称自述主语替换掉
        buf = strip_stacked_self_subject(buf, self._aliases)
        # 若末尾以可能构成“我+别名”或“别名+自述动作”的不完整前缀结尾，暂留尾巴等待下个 chunk
        hold_wo = re.search(r'(?:^|[，,。\.！!？?、\s~～…])(我[^\s，,。\.！!？?、~～…]{0,' + str(self._alias_max_len) + r'})$', buf)
        if hold_wo:
            suffix = hold_wo.group(1)
            after_wo = suffix[1:].lstrip()
            if after_wo == '' or any(a.startswith(after_wo) for a in self._aliases):
                self._subj_buf = suffix
                return buf[:-len(suffix)]
        hold_alias = re.search(r'(?:^|[，,。\.！!？?、\s~～…])([^\s，,。\.！!？?、~～…]{1,' + str(self._alias_max_len + 2) + r'})$', buf)
        if hold_alias:
            suffix = hold_alias.group(1)
            if any(a.startswith(suffix) or (suffix.startswith(a) and len(suffix) <= len(a) + 2) for a in self._aliases):
                self._subj_buf = suffix
                return buf[:-len(suffix)]
        return buf

    def _record_emitted(self, text: str) -> str:
        if text:
            self._emitted_meaningful += len(re.sub(r'[，,。\.！!？?、\s~～…]', '', text))
            self._last_emitted_sep = text[-1] if text[-1] in '，,。.！!？?…\n' else ''
        return text

    def _filter_binary_tail_stream(self, chunk: str, *, final: bool = False) -> str:
        """流式末尾局部观望：出现潜在二选一或 AI 客服收尾触发词时暂留尾部，普通内容零延迟直通。"""
        combined = f'{self._binary_buf}{chunk}'
        self._binary_buf = ''
        if not combined:
            return ''
        lead_punct = '' if re.match(r'^[，,。\.！!？?…\n]', combined) else self._last_emitted_sep
        marker = f'前文安全占位{lead_punct}'
        if final:
            if self._emitted_meaningful >= 6:
                probe = f'{marker}{combined}'
                cleaned = strip_trailing_binary_choice_question(probe)
                # 使用前置占位只为判断 combined 本身末尾是否命中二选一或 AI 套话并在前面已有正文的条件下截断
                if cleaned != probe:
                    out = cleaned[len('前文安全占位'):]
                    if lead_punct:
                        out = '' if len(out) <= len(lead_punct) else out[len(lead_punct):]
                    return self._record_emitted(out)
            return self._record_emitted(combined)

        trig = _BINARY_CLAUSE_TRIGGER_RE.search(combined)
        if trig:
            emit_head = combined[:trig.start()]
            head_meaningful = len(re.sub(r'[，,。\.！!？?、\s~～…]', '', emit_head))
            if self._emitted_meaningful + head_meaningful >= 6:
                candidate_tail = combined[trig.start():]
                body_tail = candidate_tail.lstrip('，,。.！!？?… \t\n')
                tail_lead = '' if (emit_head or re.match(r'^[，,。\.！!？?…\n]', candidate_tail)) else self._last_emitted_sep
                probe_tail = f'前文安全占位{tail_lead}{candidate_tail}'
                matches_trailing_guard = bool(
                    _TRAILING_BINARY_CHOICE_RE.search(probe_tail)
                    or _TRAILING_AI_BOILERPLATE_RE.search(probe_tail)
                )
                holds_as_completed_guard = matches_trailing_guard and not re.search(
                    r'[。！!\n]',
                    body_tail.rstrip('。！!？? \t\n'),
                )
                still_open_clause = (
                    not re.search(r'[。！!\n]', body_tail)
                    and '？' not in body_tail
                    and '?' not in body_tail
                )
                if len(candidate_tail) < _MAX_BINARY_TAIL_HOLD_LEN and (
                    holds_as_completed_guard or still_open_clause
                ):
                    self._binary_buf = candidate_tail
                    return self._record_emitted(emit_head)
        return self._record_emitted(combined)

    def feed(self, chunk: str) -> str:
        if not chunk:
            return ''
        if self._resolved:
            return self._filter_binary_tail_stream(self._filter_stacked_subject_stream(chunk))
        self._buf += chunk
        trimmed = self._buf.lstrip()
        if not trimmed and len(self._buf) <= 8:
            return ''
        if self._can_match_candidate(trimmed) and len(self._buf) < _MAX_OPENER_GUARD_LEN:
            return ''
        self._resolved = True
        out = sanitize_reply_opener(self._buf, self_aliases=self._aliases)
        self._buf = ''
        return self._filter_binary_tail_stream(self._filter_stacked_subject_stream(out)) if out else ''

    def flush(self) -> str:
        out = ''
        if not self._resolved and self._buf:
            self._resolved = True
            out = sanitize_reply_opener(self._buf, self_aliases=self._aliases)
            self._buf = ''
        else:
            tail = strip_stacked_self_subject(self._subj_buf, self._aliases) if self._subj_buf else ''
            self._subj_buf = ''
            out = self._filter_binary_tail_stream(tail, final=True)
        self._resolved = True
        return out


_EMOTION_HAPPY_CUE_RE = re.compile(r'哈哈|嘻|♪|真开心|太好了|真好啊|太棒|终于见面|雀跃|期待呀')
_EMOTION_SAD_CUE_RE = re.compile(r'堵得慌|沉甸甸|心里.*?酸|好难受|心疼|委屈|辛苦了|别难过|扛不住|泪|哭|叹气|压着')
_EMOTION_ANGRY_CUE_RE = re.compile(r'气死|过分|太离谱|恼火|岂有此理')


def infer_tts_emotion(text: str) -> str:
    """在纯 DSH 无前缀标签模式下，从首句自然口语里轻量化推断 TTS 语音情绪。"""
    sample = str(text or '')[:48]
    if not sample:
        return 'neutral'
    if _EMOTION_SAD_CUE_RE.search(sample):
        return 'sad'
    if _EMOTION_ANGRY_CUE_RE.search(sample):
        return 'angry'
    if _EMOTION_HAPPY_CUE_RE.search(sample):
        return 'happy'
    return 'neutral'


def normalize_emotion(raw: str | None, *, allow_auto: bool = False) -> str:
    value = (raw or '').strip().lower()
    if allow_auto and value in ('', 'auto'):
        return 'auto'
    return EMOTION_ALIASES.get(value, 'neutral')


def _parse_mind_payload(payload: str) -> tuple[str, dict]:
    parts = [p.strip() for p in payload.split('|')]
    raw_emotion = parts[0].lower() if parts else 'neutral'
    emotion = EMOTION_ALIASES.get(raw_emotion, 'neutral')
    mood = parts[1][:16] if len(parts) > 1 and parts[1] else '平稳'
    tension = 0
    if len(parts) > 2 and parts[2]:
        digits = ''.join(ch for ch in parts[2] if ch.isdigit())
        if digits:
            tension = max(0, min(9, int(digits[0])))
    stance = parts[3][:24] if len(parts) > 3 and parts[3] else ''
    return emotion, {'mood': mood, 'tension': tension, 'stance': stance}


_CLONED_VOICE_PREFIXES = (
    'cosyvoice-v3.5-plus-',
    'cosyvoice-v3.5-flash-',
    'cosyvoice-v3-plus-',
    'cosyvoice-v3-flash-',
    'cosyvoice-v2-',
)


def is_cloned_voice(voice_id: str | None) -> bool:
    """判断是否为阿里云声音复刻音色 ID；复刻音色叠加 instruction 或变调会破坏原声纹。"""
    vid = (voice_id or '').strip().lower()
    return bool(vid) and vid.startswith(_CLONED_VOICE_PREFIXES)


def resolve_voice_tts_params(emotion: str | None, model: str, *, voice_id: str = '') -> dict:
    """按情绪和目标模型返回安全的 DashScope run-task parameters 增量字段。"""
    # 声音复刻音色走零样本原声通道，避免 instruction/变调覆盖原角色音色特征
    if is_cloned_voice(voice_id):
        return {}
    key = normalize_emotion(emotion)
    if key == 'neutral':
        return {}
    profile = EMOTION_PROFILES[key]
    params = {
        'rate': profile['rate'],
        'pitch': profile['pitch'],
        'volume': profile['volume'],
    }
    if profile['instruction'] and (model or '').startswith('cosyvoice-v3.5'):
        params['instruction'] = profile['instruction']
    return params


class EmotionPrefixParser:
    """流式剥离回复开头的 `[emotion]` 或 `[m|emotion|mood|tension|stance]` 标签，不向前端或数据库泄漏标签文本。"""

    def __init__(self, forced_emotion: str = 'auto'):
        self._forced = normalize_emotion(forced_emotion, allow_auto=True)
        self._buf = ''
        self._mid_buf = ''
        self._trim_next_space = False
        self.resolved = False
        self.emotion = 'neutral' if self._forced == 'auto' else self._forced
        self.mind_state = None

    def _finish(self, parsed_emotion: str, text: str, *, trim_next_if_empty: bool = False, mind_state: dict | None = None) -> tuple[str | None, str]:
        self.resolved = True
        self.emotion = parsed_emotion if self._forced == 'auto' else self._forced
        if mind_state is not None:
            self.mind_state = mind_state
        self._trim_next_space = trim_next_if_empty and text == ''
        self._buf = ''
        if text and '[' in text:
            text = self._drain_mid_buffer(text)
        return self.emotion, text

    def _drain_mid_buffer(self, chunk: str) -> str:
        """在流已进入正文阶段后，继续剥离中途意外出现的 `[m|...]` 心智标签，同时保留正常方括号文本。"""
        if self._trim_next_space:
            self._trim_next_space = False
            if chunk[:1] in (' ', '\t', '\n', '\r'):
                chunk = chunk.lstrip(' \t\r\n') if chunk.startswith(('\r\n', '\n')) else chunk[1:]
        if not self._mid_buf and '[' not in chunk:
            return chunk

        self._mid_buf += chunk
        out: list[str] = []
        while self._mid_buf:
            idx = self._mid_buf.find('[')
            if idx == -1:
                out.append(self._mid_buf)
                self._mid_buf = ''
                break
            if idx > 0:
                out.append(self._mid_buf[:idx])
                self._mid_buf = self._mid_buf[idx:]

            close_idx = self._mid_buf.find(']')
            if close_idx != -1:
                m_mind = _INLINE_MIND_TAG_RE.match(self._mid_buf)
                if m_mind and close_idx <= _MAX_MIND_PREFIX_LEN:
                    emo, mind = _parse_mind_payload(m_mind.group(1))
                    if self._forced == 'auto':
                        self.emotion = emo
                    self.mind_state = mind
                    matched = m_mind.group(0)
                    self._mid_buf = self._mid_buf[m_mind.end():]
                    if not self._mid_buf and not matched.endswith((' ', '\t', '\n', '\r')):
                        self._trim_next_space = True
                    continue
                out.append(self._mid_buf[0])
                self._mid_buf = self._mid_buf[1:]
                continue

            inner = self._mid_buf[1:]
            can_be_mind = (
                (inner == '' or inner.lower() == 'm' or inner.lower().startswith('m|'))
                and len(self._mid_buf) <= _MAX_MIND_PREFIX_LEN
                and '\n' not in self._mid_buf
                and '\r' not in self._mid_buf
            )
            if can_be_mind:
                break
            out.append(self._mid_buf[0])
            self._mid_buf = self._mid_buf[1:]

        return ''.join(out)

    def _try_parse_complete(self, text: str) -> tuple[str, str, dict | None] | None:
        m_mind = _MIND_TAG_RE.match(text)
        if m_mind:
            emotion, mind = _parse_mind_payload(m_mind.group(1))
            return emotion, m_mind.group(2), mind
        m_simple = _SIMPLE_TAG_RE.match(text)
        if m_simple:
            raw_tag = m_simple.group(1).lower()
            if raw_tag in EMOTION_ALIASES:
                return EMOTION_ALIASES[raw_tag], m_simple.group(2), None
        return None

    def feed(self, chunk: str) -> tuple[str | None, str]:
        if not chunk:
            return None, ''
        if self.resolved:
            return None, self._drain_mid_buffer(chunk)

        self._buf += chunk
        stripped = self._buf.lstrip()
        if not stripped:
            if len(self._buf) > _MAX_SIMPLE_PREFIX_LEN:
                return self._finish('neutral', self._buf)
            return None, ''

        if not stripped.startswith('['):
            return self._finish('neutral', self._buf)

        close_idx = stripped.find(']')
        if close_idx != -1:
            parsed = self._try_parse_complete(self._buf)
            if parsed is not None:
                emo, rest, mind = parsed
                return self._finish(
                    emo,
                    rest,
                    trim_next_if_empty=not self._buf.endswith((' ', '\t', '\n', '\r')),
                    mind_state=mind,
                )
            return self._finish('neutral', self._buf)

        inner = stripped[1:]
        is_mind_prefix = (
            inner == ''
            or inner.lower() == 'm'
            or inner.lower().startswith('m|')
        )
        if is_mind_prefix:
            if len(stripped) > _MAX_MIND_PREFIX_LEN or '\n' in stripped or '\r' in stripped:
                return self._finish('neutral', self._buf)
            return None, ''

        if len(stripped) > _MAX_SIMPLE_PREFIX_LEN or not inner.isascii() or not inner.isalpha():
            return self._finish('neutral', self._buf)
        return None, ''

    def flush(self) -> tuple[str | None, str]:
        emo: str | None = None
        head = ''
        if not self.resolved:
            if not self._buf:
                self.resolved = True
            else:
                parsed = self._try_parse_complete(self._buf)
                if parsed is not None:
                    p_emo, rest, mind = parsed
                    emo, head = self._finish(p_emo, rest, mind_state=mind)
                else:
                    emo, head = self._finish('neutral', self._buf)
        tail = self._mid_buf
        self._mid_buf = ''
        if tail:
            tail = _INLINE_MIND_TAG_RE.sub('', tail)
        return emo, head + tail


def strip_mind_prefix(text: str, *, forced_emotion: str = 'auto') -> tuple[str, str, dict | None]:
    """对完整文本执行一次性标签剥离，供检查点入库与节点状态更新复用。"""
    parser = EmotionPrefixParser(forced_emotion=forced_emotion)
    _, clean = parser.feed(text or '')
    _, tail = parser.flush()
    return clean + tail, parser.emotion, parser.mind_state
