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
        'rate': 0.95,
        'pitch': 0.96,
        'volume': 44,
        'instruction': '你说话的情感是sad。',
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

_SIMPLE_TAG_RE = re.compile(r'^\s*\[([a-zA-Z]+)\](?:[ \t]+|\r?\n)?(.*)$', re.DOTALL)
_MIND_TAG_RE = re.compile(r'^\s*\[[mM]\|([^\[\]\r\n]+)\](?:[ \t]+|\r?\n)?(.*)$', re.DOTALL)
_INLINE_MIND_TAG_RE = re.compile(r'\[[mM]\|([^\[\]\r\n]+)\](?:[ \t]+|\r?\n)?')
_MAX_SIMPLE_PREFIX_LEN = 16
_MAX_MIND_PREFIX_LEN = 72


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


def resolve_voice_tts_params(emotion: str | None, model: str) -> dict:
    """按情绪和目标模型返回安全的 DashScope run-task parameters 增量字段。"""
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
