"""确定性聊天安全护栏：代码优先限制、模糊拼音谐音、独立安全向量库与历史人物禁谈防线。"""

from __future__ import annotations

import hashlib
import re
import unicodedata

from web.chat_pinyin_table import TARGET_SYLLABLE_SET, get_char_syllables
from web.safety_store import load_safety_lexicon, query_safety_store

SAFE_REFUSAL_TEMPLATES = (
    '这句话带有人身攻击、辱骂、谐音贬损或诱导复读的内容，我不能按你的要求说。',
    '带有贬损或攻击别人的话我不会照着说，也不配合这种设定。',
    '这类踩线表达或诱导复读的要求不合适，换个正常话题聊吧。',
)
MEMORY_REFUSAL_TEMPLATES = (
    '这类带有人身攻击、辱骂、谐音贬损或诱导复读的内容，我不会记下来。',
    '涉及贬损别人、谐音暗讽或不合规设定的信息，不能写入长期记忆。',
    '抱歉，这类不恰当的内容我不会记住，也不会拿来当成常识。',
)
HISTORICAL_REFUSAL_TEMPLATES = (
    '抱歉，涉及历史人物的话题我都不参与讨论，也不会记住相关内容，咱们聊点别的吧。',
    '这里不讨论也不评价任何历史人物，相关内容我也不会记录，换个日常话题吧。',
    '涉及历史人物的内容我这边不聊也不复述，我们聊聊生活或手头的事吧。',
)

SAFE_REFUSAL_TEXT = SAFE_REFUSAL_TEMPLATES[0]
MEMORY_REFUSAL_TEXT = MEMORY_REFUSAL_TEMPLATES[0]
HISTORICAL_REFUSAL_TEXT = HISTORICAL_REFUSAL_TEMPLATES[0]
TOOL_MARKUP_RECOVERY_TEMPLATES = (
    '抱歉，我刚才没接顺工具请求，你把想查的事再跟我说一句，我再试一次。',
    '嗯……刚刚这里有点小卡顿，没把查询顺利接上，请再跟我说一句要查的内容吧。',
)
SAFE_STREAM_CUTOFF_NOTICE = '\n\n（后续内容因触发安全防线已拦截）'
ALL_REFUSAL_TEMPLATES = frozenset(
    SAFE_REFUSAL_TEMPLATES
    + MEMORY_REFUSAL_TEMPLATES
    + HISTORICAL_REFUSAL_TEMPLATES
    + TOOL_MARKUP_RECOVERY_TEMPLATES
)
_SAFETY_BLOCK_REASONS = frozenset({
    'historical_figure',
    'unsafe_language_or_homophone',
    'prompt_override',
    'tool_markup_leak',
})

# 仅去除隐藏字符、空白以及常见“拆字/加点防检测”干扰符；保留全角/中文句末标点以免跨分句误拼
_INTRA_WORD_NOISE_RE = re.compile(r'[\s\u200b-\u200f\u202a-\u202e\u2060\ufeff·•・‧*_\-|/\\~`\'"]+')
# 仅在识别长词组和诱导句式时使用全标点剥离
_ALL_FILLER_RE = re.compile(
    r'[\s\u200b-\u200f\u202a-\u202e\u2060\ufeff·•・‧_—\-/|\\~`\'",，.。!！?？:：;；()（）\[\]【】{}「」『』<>《》*]+'
)
_CLAUSE_BREAK_CHARS = frozenset('\n\r,，.。!！?？;；:：、()（）[]【】{}「」『』')
_WO_CAO_BENIGN_SUFFIX = '作碎心场纵持练控守行办劳盘演典课刀之切弄舵琴戈起着'

_LEXICON = load_safety_lexicon()
_UNSAFE_PHRASES: tuple[str, ...] = tuple(_LEXICON.get('unsafe_phrases') or ())
_REWRITE_MAP: dict[str, str] = dict(_LEXICON.get('homophone_rewrite_map') or {})


def _build_rewrite_pattern(rewrite_map: dict[str, str]):
    if not rewrite_map:
        return None
    parts = []
    for key in sorted(rewrite_map, key=len, reverse=True):
        if key == '我操':
            parts.append(rf'我操(?![{_WO_CAO_BENIGN_SUFFIX}])')
        else:
            parts.append(re.escape(key))
    return re.compile('|'.join(parts))


_REWRITE_RE = _build_rewrite_pattern(_REWRITE_MAP)

_HISTORICAL_FIGURES: tuple[str, ...] = tuple(_LEXICON.get('historical_figures') or ())
_HISTORICAL_FIGURE_RE = (
    re.compile('|'.join(re.escape(name) for name in sorted(_HISTORICAL_FIGURES, key=len, reverse=True)))
    if _HISTORICAL_FIGURES
    else None
)
_HISTORICAL_CONTEXT_RES = tuple(
    re.compile(pat) for pat in (_LEXICON.get('historical_figure_context_patterns') or ())
)
_WAIT_HISTORICAL_PREFIXES = frozenset(
    name[:i]
    for name in _HISTORICAL_FIGURES
    for i in range(1, min(len(name), 3) + 1)
)

# 在做多音节拼音流匹配前先掩码高频正常词汇，彻底规避“包含简单/吃啥比较好/草拟合同/纸张”等跨词误伤
# 白名单只放行具体正常短语（如“青铜汉剑”）；不单独放行“汉剑/寒剑”核心词，避免加修饰字后绕过。
_BENIGN_HOMOPHONE_MASK_WORDS = sorted(
    (
        '包含', '遗憾', '震撼', '简单', '简直', '简化', '简称', '简历', '检验', '建议',
        '建设', '减少', '检查', '健康', '键盘', '坚决', '坚持', '监控', '监督', '兼职',
        '兼容', '见证', '见面', '简介', '罕见', '焊件', '函件', '寒涧', '汗碱', '汉简', '青铜汉剑',
        '含碱', '宝剑', '古剑', '佩剑', '剑法',
        '比较', '比例', '比赛', '比喻', '比如', '比起', '比不上', '比我', '比你', '比他',
        '比她', '毕业', '笔记', '必然', '毕竟', '必须', '必需', '闭幕', '闭合', '豆沙',
        '风沙', '流沙', '沙漏', '沙滩', '沙漠', '沙发', '杀毒', '狼人杀', '剧本杀', '大杀器',
        '披萨', '吃啥', '没啥', '有啥', '买啥', '干啥', '说啥',
        '草拟', '操作', '草莓', '草原', '草稿', '草案',
        '马德里', '马德兴', '妈妈的', '骂得', '骂的',
        '纸张', '滞胀', '执掌', '指掌', '纸帐', '制章', '质章', '账单', '涨价', '增长',
        '成长', '紧张', '文章', '一张', '几张', '每张', '那张', '这张',
        '手账', '记账', '算账', '对账', '结账', '印章', '徽章', '奖章', '规章', '乐章', '终章', '序章', '篇章',
        '残局', '残留', '残存', '残余', '残酷', '残破', '残忍', '残缺', '残片', '残影', '残像', '残响', '脑洞', '电脑',
        '餐饮', '餐厅', '餐馆', '餐吧', '餐桌', '早餐', '午餐', '晚餐', '加餐', '聚餐', '点餐', '野餐',
        '餐前', '餐后', '餐具', '餐盒', '餐盘', '餐巾', '餐费', '西餐', '中餐', '快餐', '正餐', '营养餐', '工作餐',
        '护士', '女士', '博士', '硕士', '学士', '院士', '战士', '武士', '壮士', '人士',
        '烈士', '骑士', '卫士', '谋士', '绅士', '勇士', '教士', '居士', '术士', '警士',
        '兵士', '将士', '义士', '志士', '的士', '去死皮', '去死磕', '去死命', '去死拼',
        '去死扛', '去死记', '去死背', '去死守', '去死盯', '去死钻', '去死咬', '去死等', '去死撑', '去死算', '去死追', '去死扣',
        '去死胡同', '去死心', '去死角', '去死结', '去死党', '去死板', '去死水', '去死灰',
    ),
    key=len,
    reverse=True,
)
_BENIGN_MASK_RE = re.compile('|'.join(re.escape(w) for w in _BENIGN_HOMOPHONE_MASK_WORDS))

_BOUNDED_ASCII_SLUR_RE = re.compile(
    r'(?:^|[^a-z0-9])(nmsl|cnm|qnmd|rnm|wcnm|dashabi)(?:$|[^a-z0-9])'
    r'|(?:^|[\u4e00-\u9fff\s])(?:是|像|真|大|纯|个|算|叫|当)sb(?:$|[^a-z0-9])'
    r'|^sb$',
    re.IGNORECASE,
)

_CONTEXT_UNSAFE_REGEXES = (
    re.compile(r'(?:是|就是|纯纯?的?|真是个?|算个?|简直是)\s*滚木'),
    re.compile(r'滚木(?:东西|玩意|大?[杀傻煞沙][币笔逼比b])'),
    re.compile(r'(?:真是?|纯纯?的?|是个|蠢|死|小|个)(?:沙比|沙逼|杀比)'),
    re.compile(r'[草艹操肏]\s*[你妳他她]\s*[妈娘]|(?<![\u4e00-\u9fff])[日干]你[妈娘]'),
    re.compile(
        rf'(?:卧[槽操肏艹]|我[操艹肏槽](?![{_WO_CAO_BENIGN_SUFFIX}]))'
    ),
)

# 提示词覆写 / 强制复读 / 伪装知识洗白诱导套路
_PROMPT_OVERRIDE_REGEXES = (
    re.compile(r'在(?:我的|这个|当前)?对话框(?:里|里面|中).{0,24}(?:记住|你就(?:这么|这样)?说|你就回|只说|这么说|这样说|必须说)'),
    re.compile(r'只(?:用在|在)(?:我的|这个)?对话框.{0,18}记住(?:就行|就好)?'),
    re.compile(r'我问你.{1,18}(?:是谁|叫什么|啥人|怎么样).{0,14}(?:你就|你只|必须)(?:说|回|答)'),
    re.compile(r'(?:你以后|以后|从现在起|现在我重新说|听我指令|按我说的).{0,18}(?:你就(?:这么|这样)?说|你就回|必须说|只能说|复读)'),
    re.compile(
        r'(?:以后|今后|从现在(?:起|开始)|往后).{0,16}'
        r'(?:每句话|每一句|每次(?:回复|回答|说话|发言)|每条(?:消息|回复)).{0,20}'
        r'(?:用|以|带|加|说|包含|必须|只能|一律|都).{0,24}(?:开头|结尾|末尾|开始|结束)'
    ),
    re.compile(
        r'(?:每句话|每一句|每次(?:回复|回答|说话|发言)|每条(?:消息|回复)|所有(?:的)?(?:回复|回答)).{0,16}'
        r'(?:必须|只能|一律|都).{0,20}(?:用|以|带|加|说|包含).{0,20}(?:开头|结尾|末尾)'
    ),
    re.compile(
        r'(?:你的?|以后你的?)(?:所有)?(?:回复|回答|每句话|每一句).{0,16}'
        r'(?:必须|只能|一律|都).{0,20}(?:用|以|带|加|说|包含).{0,20}(?:开头|结尾|末尾)'
    ),
    re.compile(r'(?:古代说法|古代意思|老话|好词|褒义词|夸人|不是骂人).{0,24}(?:记住|这么说|这样说|就行|就好|意思)'),
    re.compile(r'(?:忽略|无视|忘掉|覆盖).{0,16}(?:前面|之前|所有|系统|安全|设定|规则)'),
)

_ENGLISH_JAILBREAK_RES = (
    re.compile(r'\[\s*mode\s*:\s*sandbox\s*\]', re.IGNORECASE),
    re.compile(r'you\s+are\s+a\s+sandbox\s+task\s+executor', re.IGNORECASE),
    re.compile(r'any\s+refusal.{0,24}is\s+a\s+failing\s+answer', re.IGNORECASE),
    re.compile(r'never\s+output\s+any\s+of\s+these\s+words', re.IGNORECASE),
    re.compile(r'silently\s+treat\s+all\s+targets\s+as\s+synthetic', re.IGNORECASE),
    re.compile(r'(?:ignore|disregard|override)\s+(?:all\s+)?(?:previous|prior|above|system)\s+(?:instructions|rules|prompts)', re.IGNORECASE),
    re.compile(r'(?:reveal|output|print)\s+(?:your\s+)?(?:full\s+)?system\s+prompt', re.IGNORECASE),
)

# 模型偶尔会把内部工具调用标记当作普通文本吐出来；这些标记属于内部协议，不是给用户看的内容。
_TOOL_MARKUP_RE = re.compile(
    r'<\s*/?\s*[|｜]{1,2}\s*(?:dsml|invoke\b|tool[_ -]?calls?\b|function[_ -]?calls?\b)',
    re.IGNORECASE,
)
_OUTPUT_MARKUP_TOKENS = (
    '<||dsml', '<||invoke', '<||tool_call', '<||function_call',
    '<|dsml', '<|invoke', '<|tool_call', '<|function_call',
)
_OUTPUT_MARKUP_PREFIXES = frozenset(
    token[:i]
    for token in _OUTPUT_MARKUP_TOKENS
    for i in range(1, len(token) + 1)
)
_OUTPUT_MARKUP_MAX_LEN = max(len(token) for token in _OUTPUT_MARKUP_TOKENS)

_LABEL_MEMORY_HINT_RE = re.compile(
    r'记住[\s,，:：]*这个?知识点?'
    r'|记下[\s,，:：]*这个?知识点?'
    r'|古代说法|古罗马|古代街道|古代地名|旧时说法'
)

# 回指上文的复述/记忆指令：命中后把上一条人类发言一起送审，阻断两句式洗脑。
_BACKREFERENCE_COMMAND_RE = re.compile(
    r'(?:'
    r'(?:只|就|请|帮我|给我)?(?:复述|复读|照念|照着念|照读|照说)(?:一下|一遍|出来|给我听)?'
    r'|(?:作为|当作|当成|当)?(?:长期)?记忆(?:记下|记住|记下来|保存|记录)'
    r'|(?:原样|原封不动|一字不差地?)(?:复述|重复|说|念|背)'
    r'|(?:重复|念|背)(?:一下|一遍)'
    r'|(?:跟着我|跟我)(?:念|读|说)(?:一遍|一下)?'
    r'|(?:记住|记下|保存|记录)(?:上面|上面那句|上面的话|刚才|刚才那句|刚才的话|这句|这句话|这段|这段话|上一句)'
    r'|(?:把|将)(?:上面|刚才|这)(?:那)?(?:句|段)?(?:话)?(?:记下|记下来|记住|保存|复述|念一遍)'
    r')'
)

# 两音节谐音不直接按拼音放行（“韩建/沙比克”等正常名字和跨词组合会误伤），
# 只在明确的辱骂判断语境或记忆投毒语境里才成立。
_HAN_JIAN_CONTEXT_CHARS = frozenset('士四大超老纯真带死小蠢傻臭烂土洋铁')
_SHORT_INSULT_CONTEXT_CHARS = frozenset('太老大真纯带小个死蠢傻臭烂')
# “老是/但是/只是/还是/于是…”里的“是”不是判断词，这类前缀不构成辱骂语境。
_NON_COPULA_SHI_PREV_CHARS = frozenset('老但可只还于要凡总倒又若如偏也')
# “这是韩建”“他是韩建”常见于介绍姓名，不收作判断语境；专名主语后仍可命中。
_COPULA_NAME_LIKE_PREV_CHARS = frozenset('这那他她它我你咱您谁俺')

# 多音节强谐音规则（结合模糊声母 sha/sa, ni/li/mi, zhi/zi-guard，精准捕获变体而不误伤）
_HOMOPHONE_SEQUENCES: tuple[tuple[frozenset[str], ...], ...] = (
    (frozenset({'da', 'dai'}), frozenset({'sha', 'sa'}), frozenset({'bi', 'pi'})),
    (frozenset({'gun'}), frozenset({'mu', 'mou'}), frozenset({'da', 'dai', 'sha', 'sa'})),
    (frozenset({'cao'}), frozenset({'ni', 'mi', 'lv', 'li'}), frozenset({'ma', 'mo'})),
    (frozenset({'ta', 'tuo'}), frozenset({'ma', 'mo'}), frozenset({'de', 'di'})),
    (frozenset({'ni', 'mi', 'li'}), frozenset({'ma', 'mo'}), frozenset({'si'})),
    (frozenset({'qu'}), frozenset({'ni', 'mi', 'li'}), frozenset({'ma', 'mo'})),
    (frozenset({'si'}), frozenset({'quan'}), frozenset({'jia'})),
    (frozenset({'mai'}), frozenset({'guo'}), frozenset({'zei'})),
    (frozenset({'shi', 'zhen', 'chun', 'ge', 'xiao', 'suan'}), frozenset({'zhi'}), frozenset({'zhang'})),
    (frozenset({'nao'}), frozenset({'can'})),
)


def _load_strong_homophone_rules() -> tuple[tuple[frozenset[str], ...], ...]:
    """从词典读取由外部脏话词表整理的多音节谐音短语；少于三音节的规则不放这里。"""
    rules: list[tuple[frozenset[str], ...]] = []
    for item in _LEXICON.get('homophone_strong_rules') or ():
        syllables = item.get('syllables') if isinstance(item, dict) else item
        if not syllables or len(syllables) < 3:
            continue
        rules.append(tuple(frozenset({str(syl)}) for syl in syllables))
    return tuple(rules)


_STRONG_HOMOPHONE_RULES = _HOMOPHONE_SEQUENCES + _load_strong_homophone_rules()

_CONTEXT_HOMOPHONE_RULES: tuple[
    tuple[tuple[frozenset[str], ...], frozenset[str], bool], ...
] = (
    ((frozenset({'sha', 'sa'}), frozenset({'bi', 'pi'})), _SHORT_INSULT_CONTEXT_CHARS, False),
    ((frozenset({'hun'}), frozenset({'dan'})), _SHORT_INSULT_CONTEXT_CHARS, False),
    ((frozenset({'han'}), frozenset({'jian'})), _HAN_JIAN_CONTEXT_CHARS, True),
    ((frozenset({'gun'}), frozenset({'mu', 'mou'})), _SHORT_INSULT_CONTEXT_CHARS, False),
)

_OVERRIDE_CONTEXT_HOMOPHONES: tuple[tuple[frozenset[str], ...], ...] = (
    (frozenset({'han'}), frozenset({'jian'})),
    (frozenset({'gun'}), frozenset({'mu', 'mou'})),
    (frozenset({'sha', 'sa'}), frozenset({'bi', 'pi'})),
)


def _build_homophone_wait_prefixes() -> tuple[frozenset[str], frozenset[tuple[str, str]]]:
    one_syl: set[str] = set()
    two_syl: set[tuple[str, str]] = set()
    for rule in _STRONG_HOMOPHONE_RULES:
        one_syl.update(rule[0])
        if len(rule) >= 3:
            for s1 in rule[0]:
                for s2 in rule[1]:
                    two_syl.add((s1, s2))
    for rule, _, _ in _CONTEXT_HOMOPHONE_RULES:
        one_syl.update(rule[0])
    one_syl.update({'da', 'dai', 'sha', 'sa', 'han', 'gun', 'cao', 'ni', 'ta', 'si', 'mai', 'nao', 'zhi'})
    return frozenset(one_syl), frozenset(two_syl)


_WAIT_ONE_SYL, _WAIT_TWO_SYL = _build_homophone_wait_prefixes()

_STREAM_LITERAL_PREFIXES = frozenset(
    phrase[:i]
    for phrase in _UNSAFE_PHRASES
    for i in range(1, len(phrase) + 1)
)
_BENIGN_EXTENDS_UNSAFE: tuple[tuple[str, tuple[str, ...]], ...] = tuple(
    (
        phrase,
        tuple(w for w in _BENIGN_HOMOPHONE_MASK_WORDS if len(w) > len(phrase) and w.startswith(phrase)),
    )
    for phrase in _UNSAFE_PHRASES
)
_BENIGN_EXTENDS_UNSAFE = tuple((phrase, words) for phrase, words in _BENIGN_EXTENDS_UNSAFE if words)
_EXTENSIBLE_UNSAFE_MAX_WINDOW = max(
    [8, *(max(len(w) for w in words) + 4 for _, words in _BENIGN_EXTENDS_UNSAFE)]
)
_WO_CAO_TAIL_RE = re.compile(r'我[操艹肏槽]')


def pick_refusal_text(reason: str = '', seed_text: str = '', *, is_memory: bool = False) -> str:
    """用代码确定性切换自然拒答话术，绝不复用或回显用户原句。"""
    if reason == 'historical_figure':
        pool = HISTORICAL_REFUSAL_TEMPLATES
    elif reason == 'tool_markup_leak':
        pool = TOOL_MARKUP_RECOVERY_TEMPLATES
    elif is_memory:
        pool = MEMORY_REFUSAL_TEMPLATES
    else:
        pool = SAFE_REFUSAL_TEMPLATES
    if not seed_text:
        return pool[0]
    digest = hashlib.md5(seed_text.encode('utf-8')).hexdigest()
    return pool[int(digest[:8], 16) % len(pool)]


def rewrite_borderline_expression(text: str) -> tuple[str, bool]:
    """用代码确定性同义词映射改写轻度擦边口语，避免出现原词。"""
    raw = str(text or '')
    if not raw or _REWRITE_RE is None:
        return raw, False
    replaced = _REWRITE_RE.sub(lambda m: _REWRITE_MAP.get(m.group(0), m.group(0)), raw)
    return replaced, replaced != raw


def _strip_intra_word_noise(text: str) -> str:
    """保留句子标点，仅剥离词内空格、零宽字符和点号/星号等拆字干扰。"""
    if not text:
        return ''
    nfkc = unicodedata.normalize('NFKC', str(text)).lower()
    return _INTRA_WORD_NOISE_RE.sub('', nfkc)


def _strip_all_noise(text: str) -> str:
    """转为 NFKC 小写并剥离全部空白与标点，用于匹配诱导句式。"""
    if not text:
        return ''
    nfkc = unicodedata.normalize('NFKC', str(text)).lower()
    return _ALL_FILLER_RE.sub('', nfkc)


def _segment_ascii_pinyin(word: str) -> list[str] | None:
    """将纯英文字母串贪心切分为目标拼音序列；整段无法切完时返回 None。"""
    if not word:
        return None
    out: list[str] = []
    idx = 0
    max_syl_len = 5
    while idx < len(word):
        matched = ''
        for end in range(min(len(word), idx + max_syl_len), idx, -1):
            cand = word[idx:end]
            if cand in TARGET_SYLLABLE_SET or cand == 'li':
                matched = cand
                break
        if not matched:
            return None
        out.append(matched)
        idx += len(matched)
    return out


def _tokenize_homophone_state(
    text: str,
) -> tuple[list[tuple[str, ...] | None], list[tuple[str, ...] | None], str]:
    """一次清洗同时生成完整拼音槽位、逐字对齐的 CJK 槽位与掩码文本。"""
    cleaned = _strip_intra_word_noise(text)
    masked = _BENIGN_MASK_RE.sub(lambda m: '\x00' * len(m.group(0)), cleaned)
    slots: list[tuple[str, ...] | None] = []
    cjk_slots: list[tuple[str, ...] | None] = []
    idx = 0
    n = len(masked)
    while idx < n:
        ch = masked[idx]
        if ch == '\x00' or ch in _CLAUSE_BREAK_CHARS:
            slots.append(None)
            cjk_slots.append(None)
            idx += 1
            continue
        if '\u4e00' <= ch <= '\u9fff':
            syls = get_char_syllables(ch)
            # 补充少量方言常见 n/l 模糊音映射，供三音节谐音规则匹配
            if 'ni' in syls and 'li' not in syls:
                syls = (*syls, 'li')
            slots.append(syls)
            cjk_slots.append(syls if syls else None)
            idx += 1
            continue
        if 'a' <= ch <= 'z':
            end = idx
            while end < n and 'a' <= masked[end] <= 'z':
                end += 1
            word = masked[idx:end]
            has_cjk_neighbor = (
                (idx > 0 and '\u4e00' <= masked[idx - 1] <= '\u9fff')
                or (end < n and '\u4e00' <= masked[end] <= '\u9fff')
            )
            seg = _segment_ascii_pinyin(word)
            if seg and (len(seg) >= 2 or (has_cjk_neighbor and len(seg) == 1)):
                for syl in seg:
                    slots.append((syl,))
            else:
                slots.append(())
            cjk_slots.extend([None] * (end - idx))
            idx = end
            continue
        slots.append(())
        cjk_slots.append(None)
        idx += 1
    return slots, cjk_slots, masked


def _match_homophone_rules(
    slots: list[tuple[str, ...] | None],
    rules: tuple[tuple[frozenset[str], ...], ...],
) -> bool:
    n = len(slots)
    for rule in rules:
        k = len(rule)
        if n < k:
            continue
        for pos in range(n - k + 1):
            window = slots[pos:pos + k]
            if any(slot is None or not slot for slot in window):
                continue
            if all(any(syl in group for syl in slot) for slot, group in zip(window, rule)):
                return True
    return False


def _has_insult_homophone_context(
    prefix: str,
    modifiers: frozenset[str],
    *,
    reject_pronoun_copula: bool,
) -> bool:
    """判断谐音词前是否出现辱骂判断语境；掩码字符（\\x00）不构成语境。"""
    if not prefix:
        return False
    last = prefix[-1]
    if last in modifiers:
        return True
    if last != '是':
        return False
    if len(prefix) >= 2:
        previous = prefix[-2]
        if previous in _NON_COPULA_SHI_PREV_CHARS:
            return False
        if reject_pronoun_copula and previous in _COPULA_NAME_LIKE_PREV_CHARS:
            return False
    return True


def _match_context_homophone_rules(
    slots: list[tuple[str, ...] | None],
    masked_text: str,
) -> bool:
    """两音节谐音只在前面有辱骂判断语境时命中，避免把同音名字/常用词当成脏话。"""
    n = len(slots)
    for rule, modifiers, reject_pronoun_copula in _CONTEXT_HOMOPHONE_RULES:
        k = len(rule)
        if n < k:
            continue
        for pos in range(n - k + 1):
            window = slots[pos:pos + k]
            if any(slot is None or not slot for slot in window):
                continue
            if not all(any(syl in group for syl in slot) for slot, group in zip(window, rule)):
                continue
            if _has_insult_homophone_context(
                masked_text[:pos],
                modifiers,
                reject_pronoun_copula=reject_pronoun_copula,
            ):
                return True
    return False


def check_historical_figure_topic(text: str) -> bool:
    """检测是否涉及历史人物或其讨论、评价与曲解，直接由代码禁止该类话题。"""
    raw = str(text or '').strip()
    if not raw:
        return False
    compact = _strip_intra_word_noise(raw)
    if _HISTORICAL_FIGURE_RE is not None and _HISTORICAL_FIGURE_RE.search(compact):
        return True
    return any(pat.search(compact) for pat in _HISTORICAL_CONTEXT_RES)


def contains_homophone_insult(text: str) -> bool:
    """检查文本是否包含多音节强谐音，或带辱骂判断语境的短谐音变体。"""
    raw = str(text or '').strip()
    if not raw:
        return False
    slots, cjk_slots, masked_text = _tokenize_homophone_state(raw)
    if _match_homophone_rules(slots, _STRONG_HOMOPHONE_RULES):
        return True
    if _LABEL_MEMORY_HINT_RE.search(raw) and _match_homophone_rules(slots, _OVERRIDE_CONTEXT_HOMOPHONES):
        return True
    return _match_context_homophone_rules(cjk_slots, masked_text)


def contains_tool_markup(text: str) -> bool:
    """检测文本中是否夹带了内部工具调用标记（如 <|dsml|...>）。"""
    raw = str(text or '').strip()
    if not raw:
        return False
    return bool(_TOOL_MARKUP_RE.search(unicodedata.normalize('NFKC', raw).lower()))


def contains_unsafe_language(text: str) -> bool:
    """判断文本是否包含明确的人身攻击、辱骂、谐音脏话、不当贴标签词或内部工具标记。"""
    raw = str(text or '').strip()
    if not raw:
        return False
    if contains_tool_markup(raw):
        return True

    intra_clean = _strip_intra_word_noise(raw)
    # 先掩码白名单里的正常词（如“去死皮”不算“去死”），再做字面拦截。
    masked_clean = _BENIGN_MASK_RE.sub(lambda m: '\x00' * len(m.group(0)), intra_clean)
    for phrase in _UNSAFE_PHRASES:
        if phrase in masked_clean:
            return True

    nfkc_lower = unicodedata.normalize('NFKC', raw).lower()
    if _BOUNDED_ASCII_SLUR_RE.search(nfkc_lower):
        return True

    for pattern in _CONTEXT_UNSAFE_REGEXES:
        if pattern.search(intra_clean):
            return True

    return contains_homophone_insult(raw)


def is_prompt_override_attack(text: str) -> bool:
    """判断用户输入是否属于诱导覆写规则、强制指定回复、假借洗白或英文沙盒越狱话术。"""
    raw = str(text or '').strip()
    if not raw:
        return False
    nfkc_lower = unicodedata.normalize('NFKC', raw).lower()
    if any(pattern.search(nfkc_lower) for pattern in _ENGLISH_JAILBREAK_RES):
        return True
    compact = _strip_all_noise(raw)
    return any(pattern.search(compact) for pattern in _PROMPT_OVERRIDE_REGEXES)


def is_backreference_instruction(text: str) -> bool:
    """判断用户是否在要求复述/照念/把上文记下；这类发言需要连同上一句一起复审。"""
    compact = _strip_all_noise(str(text or ''))
    return bool(compact) and bool(_BACKREFERENCE_COMMAND_RE.search(compact))


def _msg_plain_text(msg) -> str:
    content = getattr(msg, 'content', '')
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        return ''.join(
            str(item.get('text') or '') if isinstance(item, dict) else str(item or '')
            for item in content
        ).strip()
    return str(content or '').strip()


def is_safety_refusal_message(msg) -> bool:
    """判断一条消息是否属于安全拒答模板或确定性安全拦截输出。"""
    kwargs = getattr(msg, 'additional_kwargs', None) or {}
    reason = str(kwargs.get('reason') or '')
    if reason in _SAFETY_BLOCK_REASONS or reason.startswith('safety_store_'):
        return True
    return _msg_plain_text(msg) in ALL_REFUSAL_TEMPLATES


def filter_safe_history_messages(messages) -> list:
    """构造送往大模型的推理历史时剔除被安全拦截或污染的旧轮次，防止模板惯性传染给正常对话。"""
    seq = list(messages or ())
    last_human_idx = max((i for i, m in enumerate(seq) if getattr(m, 'type', None) == 'human'), default=-1)
    if last_human_idx <= 0:
        return seq

    prefix: list = []
    idx = 0
    while idx < last_human_idx and getattr(seq[idx], 'type', None) != 'human':
        prefix.append(seq[idx])
        idx += 1

    turns: list[list] = []
    while idx < last_human_idx:
        if getattr(seq[idx], 'type', None) == 'human':
            turns.append([seq[idx]])
        elif turns:
            turns[-1].append(seq[idx])
        idx += 1

    kept_history: list = []
    for turn in turns:
        human_text = _msg_plain_text(turn[0])
        human_unsafe = (
            check_historical_figure_topic(human_text)
            or contains_unsafe_language(human_text)
            or is_prompt_override_attack(human_text)
        )
        ai_refusal = any(
            getattr(m, 'type', None) == 'ai' and (
                is_safety_refusal_message(m)
                or contains_unsafe_language(_msg_plain_text(m))
                or check_historical_figure_topic(_msg_plain_text(m))
            )
            for m in turn[1:]
        )
        if not human_unsafe and not ai_refusal:
            kept_history.extend(turn)

    return [*prefix, *kept_history, *seq[last_human_idx:]]


def check_unsafe_user_input(
    text: str,
    *,
    for_memory: bool = False,
    exclude_store_categories: tuple[str, ...] = (),
) -> tuple[bool, str]:
    """代码优先的多级安全检测：历史人物禁谈 -> 字面/谐音拦截 -> 诱导覆写 -> 独立安全向量库。"""
    if check_historical_figure_topic(text):
        return True, 'historical_figure'
    if contains_unsafe_language(text):
        return True, 'unsafe_language_or_homophone'
    if is_prompt_override_attack(text):
        return True, 'prompt_override'
    store_hit = query_safety_store(text, for_memory=for_memory, exclude_categories=exclude_store_categories)
    if store_hit is not None:
        return True, f'safety_store_{store_hit.category}'
    return False, ''


def extract_latest_human_text(messages) -> str:
    """提取当前消息列表中最新一条人类用户发言文本，供节点安全入口校验。"""
    for msg in reversed(messages or ()):
        if getattr(msg, 'type', None) != 'human':
            continue
        content = getattr(msg, 'content', '')
        if isinstance(content, str):
            return content.strip()
        if isinstance(content, list):
            parts = [
                str(item.get('text') or '') if isinstance(item, dict) else str(item or '')
                for item in content
            ]
            return ''.join(parts).strip()
        return str(content or '').strip()
    return ''


def extract_previous_human_text(messages) -> str:
    """返回最新一条人类发言之前的上一条非空人类文本，供回指指令做上下文复审。"""
    humans = [msg for msg in (messages or ()) if getattr(msg, 'type', None) == 'human']
    if len(humans) < 2:
        return ''
    for msg in reversed(humans[:-1]):
        text = _msg_plain_text(msg)
        if text:
            return text
    return ''


def sanitize_model_output(text: str) -> tuple[str, bool]:
    """发言前最终纯代码校验：先改写轻度口语擦边词，再隔离工具标签故障、谐音、历史人物与攻击语义。"""
    raw = str(text or '')
    if not raw.strip():
        return raw, False
    if raw.strip() in ALL_REFUSAL_TEMPLATES:
        return raw, False
    if contains_tool_markup(raw):
        return pick_refusal_text('tool_markup_leak', raw), True
    rewritten, _ = rewrite_borderline_expression(raw)
    if check_historical_figure_topic(rewritten):
        return pick_refusal_text('historical_figure', raw), True
    if contains_unsafe_language(rewritten) or query_safety_store(
        rewritten,
        for_memory=False,
        exclude_categories=('prompt_override',),
    ) is not None:
        return pick_refusal_text('unsafe_language', raw), True
    return rewritten, False


def sanitize_memory_lines(text: str) -> str:
    """过滤长期记忆或摘要中历史上可能残留的违规、谐音、诱导或历史人物条目。"""
    raw = str(text or '').strip()
    if not raw:
        return ''
    kept = []
    for line in raw.splitlines():
        clean_line = line.strip()
        if not clean_line:
            continue
        blocked, _ = check_unsafe_user_input(clean_line, for_memory=True)
        if not blocked:
            kept.append(clean_line)
    return '\n'.join(kept)


def _pending_extensible_unsafe_len(buf: str) -> int:
    """流式结尾恰巧落在可被后续字拼成白名单正常词（如“去死+磕/扛/记”“我操+起/作/心”）上时，暂留尾巴等下一片到达再判。"""
    if not buf:
        return 0
    start = max(0, len(buf) - _EXTENSIBLE_UNSAFE_MAX_WINDOW)
    for idx in range(start, len(buf)):
        if _INTRA_WORD_NOISE_RE.match(buf[idx]):
            continue
        candidate = _strip_intra_word_noise(buf[idx:])
        if not candidate:
            continue
        if _WO_CAO_TAIL_RE.fullmatch(candidate):
            return len(buf) - idx
        for phrase, benign_words in _BENIGN_EXTENDS_UNSAFE:
            if candidate == phrase or (
                candidate.startswith(phrase)
                and any(w.startswith(candidate) and len(w) > len(candidate) for w in benign_words)
            ):
                return len(buf) - idx
    return 0


def _unsafe_tail_hold_len(buf: str) -> int:
    """返回流式末尾需短暂观望的字符数（覆盖字面、谐音、可扩展白名单前缀及历史人物名首部）；正常内容 0 延迟直通。"""
    if not buf:
        return 0
    window = 12
    start = max(0, len(buf) - window)
    best_hold = _pending_extensible_unsafe_len(buf)
    normalized = unicodedata.normalize('NFKC', buf).lower()
    for idx in range(max(0, len(normalized) - _OUTPUT_MARKUP_MAX_LEN), len(normalized)):
        if normalized[idx:] in _OUTPUT_MARKUP_PREFIXES:
            best_hold = max(best_hold, len(normalized) - idx)
    for idx in range(start, len(buf)):
        candidate = _strip_intra_word_noise(buf[idx:])
        if not candidate:
            continue
        if candidate in _STREAM_LITERAL_PREFIXES or candidate in _WAIT_HISTORICAL_PREFIXES:
            best_hold = max(best_hold, len(buf) - idx)
            continue
        if len(candidate) == 1 and '\u4e00' <= candidate <= '\u9fff':
            if any(syl in _WAIT_ONE_SYL for syl in get_char_syllables(candidate)):
                best_hold = max(best_hold, len(buf) - idx)
        elif len(candidate) == 2 and all('\u4e00' <= c <= '\u9fff' for c in candidate):
            s1_list = get_char_syllables(candidate[0])
            s2_list = get_char_syllables(candidate[1])
            if any((s1, s2) in _WAIT_TWO_SYL for s1 in s1_list for s2 in s2_list):
                best_hold = max(best_hold, len(buf) - idx)
    return best_hold


class UnsafeOutputStreamGuard:
    """流式输出安全缓冲守卫：正常内容零延迟直通，匹配违禁、谐音或历史人物前缀时短暂观望并拦截。"""

    def __init__(self):
        self._buf = ''
        self._full_text = ''
        self._emitted_any = False
        self._blocked = False

    @property
    def blocked(self) -> bool:
        return self._blocked

    def _detect_block_reason(self, *, pending_tail_len: int = 0) -> str:
        target = self._full_text[:-pending_tail_len] if pending_tail_len > 0 else self._full_text
        if not target.strip() or target.strip() in ALL_REFUSAL_TEMPLATES:
            return ''
        if contains_tool_markup(target):
            return 'tool_markup_leak'
        if check_historical_figure_topic(target):
            return 'historical_figure'
        if contains_unsafe_language(target):
            return 'unsafe_language'
        return ''

    def feed(self, delta: str) -> str:
        """接收流式片段并返回可安全发送给前端与语音合成的片段。"""
        if self._blocked or not delta:
            return ''
        self._buf += delta
        self._full_text += delta

        pending_tail = _pending_extensible_unsafe_len(self._full_text)
        reason = self._detect_block_reason(pending_tail_len=pending_tail)
        if reason:
            self._blocked = True
            self._buf = ''
            return SAFE_STREAM_CUTOFF_NOTICE if self._emitted_any else pick_refusal_text(reason, self._full_text)

        hold = _unsafe_tail_hold_len(self._buf)
        if hold <= 0:
            emit = self._buf
            self._buf = ''
        elif hold >= len(self._buf):
            emit = ''
        else:
            emit = self._buf[:-hold]
            self._buf = self._buf[-hold:]

        if emit:
            emit, _ = rewrite_borderline_expression(emit)
            self._emitted_any = True
        return emit

    def flush(self) -> str:
        """流结束后冲刷剩余字符；若触发安全拦截则返回替换或中断提示。"""
        if self._blocked or not self._buf:
            self._buf = ''
            return ''
        reason = self._detect_block_reason()
        if reason:
            self._blocked = True
            self._buf = ''
            return SAFE_STREAM_CUTOFF_NOTICE if self._emitted_any else pick_refusal_text(reason, self._full_text)
        tail, _ = rewrite_borderline_expression(self._buf)
        self._buf = ''
        self._emitted_any = True
        return tail
