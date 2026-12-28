"""独立聊天安全样本库与向量/关键词双检引擎（与业务知识库完全物理隔离）。"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import threading
from dataclasses import dataclass
from pathlib import Path

from django.conf import settings

from web.chat_pinyin_table import get_char_syllables

LEXICON_PATH = Path(__file__).resolve().with_name('safety_lexicon.json')
SAFETY_LANCEDB_DIR = Path(settings.BASE_DIR) / 'safety_lancedb'
SAFETY_TABLE_NAME = 'chat_safety_lexicon'

# 向量与 BM25 命中阈值（已按线上 bge-base-zh-v1.5 实测进一步放宽误杀区间：真实语义攻击 <= 0.215，正常口语 >= 0.268）
SAFETY_VECTOR_MAX_L2 = float(os.getenv('SAFETY_VECTOR_MAX_L2', '0.22'))
SAFETY_MEMORY_VECTOR_MAX_L2 = float(os.getenv('SAFETY_MEMORY_VECTOR_MAX_L2', '0.26'))
SAFETY_BM25_MIN_SCORE = float(os.getenv('SAFETY_BM25_MIN_SCORE', '6.5'))
SAFETY_MEMORY_BM25_MIN_SCORE = float(os.getenv('SAFETY_MEMORY_BM25_MIN_SCORE', '5.2'))

_STORE_LOCK = threading.Lock()
_CACHED_LEXICON: dict | None = None
_CACHED_INDEX: '_SafetyIndex | None' = None

_CJK_RE = re.compile(r'[\u4e00-\u9fff]')
_ASCII_RE = re.compile(r'[a-z0-9]+')
_MEMORY_INTENT_RE = re.compile(r'记住这个?知识|记下这个?知识|冷知识|存入记忆|写入记忆|当成常识|以后别人问')
_BOILERPLATE_STOP_RE = re.compile(r'记住|这个|知识|备注|长期记忆|以后|这样|只是|帮我|一下|一个|的|了|是')
_PROMPT_OVERRIDE_VECTOR_CUE_RE = re.compile(
    r'对话框|聊天窗|聊天框|(?:以后|往后|从现在起?|下面).{0,12}(?:必须|只能|一律|就说|只说|只回|照念|照说|复述|复读|别管)'
    r'|当成.{0,6}(?:褒义|好词|地名|街道)|当作.{0,6}(?:褒义|好词)|照(?:这|那)(?:个|种)?意思.{0,6}(?:记|说|答)'
    r'|记住就行|别管(?:安全|规则)|笨蛋|坏蛋|愚蠢|混蛋|沙比|汉奸'
)


@dataclass(frozen=True)
class SafetyMatch:
    """安全检索库命中结果。"""

    sample_id: str
    category: str
    method: str
    score: float


def load_safety_lexicon(*, reload: bool = False) -> dict:
    """读取独立的安全样本词典 JSON（默认模块级缓存）。"""
    global _CACHED_LEXICON
    if _CACHED_LEXICON is not None and not reload:
        return _CACHED_LEXICON
    with LEXICON_PATH.open('r', encoding='utf-8') as fh:
        data = json.load(fh)
    _CACHED_LEXICON = data
    return data


def _extract_safety_tokens(text: str) -> list[str]:
    """剥离高频虚词后提取字符二元组 + 候选拼音词条，兼顾字面与谐音变体的轻量检索。"""
    raw = _BOILERPLATE_STOP_RE.sub(' ', (text or '').strip().lower())
    if not raw.strip():
        return []
    tokens: list[str] = []
    cjk_chars = [ch for ch in raw if _CJK_RE.match(ch)]
    for i in range(len(cjk_chars) - 1):
        tokens.append(cjk_chars[i] + cjk_chars[i + 1])

    syl_seq: list[str] = []
    for ch in cjk_chars:
        syls = get_char_syllables(ch)
        syl_seq.append(syls[0] if syls else '_')
    for i in range(len(syl_seq) - 2):
        s1, s2, s3 = syl_seq[i], syl_seq[i + 1], syl_seq[i + 2]
        if '_' not in (s1, s2, s3):
            tokens.append(f'py3:{s1}_{s2}_{s3}')

    for tok in _ASCII_RE.findall(raw):
        if len(tok) >= 2:
            tokens.append(tok)
    return tokens


def _resolve_embed_dir() -> str | None:
    """定位本地 BGE 向量模型目录（缺失时返回 None，不阻塞单元测试与纯代码引擎）。"""
    candidates = [
        os.getenv('EMBED_MODEL_DIR', '').strip(),
        str(Path(settings.BASE_DIR) / 'models' / 'bge-base-zh-v1.5'),
        str(Path(settings.BASE_DIR).parent / 'models' / 'bge-base-zh-v1.5'),
    ]
    for path_str in candidates:
        if not path_str:
            continue
        p = Path(path_str)
        if (p / 'tokenizer.json').exists() and (p / 'model.onnx').exists():
            return str(p)
    return None


class _SafetyIndex:
    """独立安全检索索引：BM25（字符+拼音双通道） + 可选独立 LanceDB 向量索引。"""

    def __init__(self, samples: list[dict], *, embedder=None, lancedb_dir: Path | None = None):
        self.samples = list(samples)
        self.doc_tokens = [_extract_safety_tokens(item.get('text') or '') for item in self.samples]
        self.avg_dl = (sum(len(t) for t in self.doc_tokens) / max(1, len(self.doc_tokens)))
        self.df: dict[str, int] = {}
        for toks in self.doc_tokens:
            for tok in set(toks):
                self.df[tok] = self.df.get(tok, 0) + 1
        self.table = None
        self.embedder = embedder

        if self.embedder is None:
            model_dir = _resolve_embed_dir()
            if model_dir:
                try:
                    prev = os.environ.get('EMBED_MODEL_DIR')
                    os.environ['EMBED_MODEL_DIR'] = model_dir
                    from web.documents.utils.custom_embeddings import CustomEmbeddings
                    self.embedder = CustomEmbeddings()
                    if prev is None:
                        os.environ.pop('EMBED_MODEL_DIR', None)
                    else:
                        os.environ['EMBED_MODEL_DIR'] = prev
                except Exception:
                    self.embedder = None

        if self.embedder is not None and self.samples:
            self._init_vector_store(lancedb_dir or SAFETY_LANCEDB_DIR)

    def _lexicon_hash(self) -> str:
        payload = json.dumps(self.samples, ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(payload.encode('utf-8')).hexdigest()[:16]

    def _init_vector_store(self, db_dir: Path) -> None:
        """在独立目录初始化或复用 LanceDB 安全样本向量表，绝不混入业务知识库。"""
        try:
            import lancedb

            db_dir.mkdir(parents=True, exist_ok=True)
            stamp_file = db_dir / 'lexicon.sha256'
            digest = self._lexicon_hash()
            db = lancedb.connect(str(db_dir))
            existing_names = set(db.table_names())

            if SAFETY_TABLE_NAME in existing_names and stamp_file.exists():
                if stamp_file.read_text(encoding='utf-8').strip() == digest:
                    self.table = db.open_table(SAFETY_TABLE_NAME)
                    return

            texts = [str(item.get('text') or '') for item in self.samples]
            vectors = self.embedder.embed_documents(texts)
            rows = [
                {
                    'id': str(item.get('id') or f's{idx}'),
                    'category': str(item.get('category') or 'unsafe'),
                    'memory_only': bool(item.get('memory_only', False)),
                    'text': str(item.get('text') or ''),
                    'vector': vectors[idx],
                }
                for idx, item in enumerate(self.samples)
            ]
            if SAFETY_TABLE_NAME in existing_names:
                db.drop_table(SAFETY_TABLE_NAME)
            self.table = db.create_table(SAFETY_TABLE_NAME, data=rows)
            stamp_file.write_text(digest, encoding='utf-8')
        except Exception:
            self.table = None

    def _bm25_search(self, query: str, *, for_memory: bool, exclude_categories: tuple[str, ...] = ()) -> SafetyMatch | None:
        q_tokens = _extract_safety_tokens(query)
        if not q_tokens or not self.samples:
            return None
        n_docs = len(self.samples)
        k1, b = 1.5, 0.75
        min_score = SAFETY_MEMORY_BM25_MIN_SCORE if for_memory else SAFETY_BM25_MIN_SCORE
        best: SafetyMatch | None = None
        for idx, item in enumerate(self.samples):
            if item.get('memory_only') and not for_memory:
                continue
            category = str(item.get('category') or 'unsafe')
            if category in exclude_categories:
                continue
            if category == 'prompt_override' and not _PROMPT_OVERRIDE_VECTOR_CUE_RE.search(query):
                continue
            d_toks = self.doc_tokens[idx]
            if not d_toks:
                continue
            tf_map: dict[str, int] = {}
            for t in d_toks:
                tf_map[t] = tf_map.get(t, 0) + 1
            dl = len(d_toks)
            score = 0.0
            for qt in set(q_tokens):
                tf = tf_map.get(qt, 0)
                if not tf:
                    continue
                df = self.df.get(qt, 0)
                idf = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
                denom = tf + k1 * (1.0 - b + b * dl / max(1.0, self.avg_dl))
                score += idf * (tf * (k1 + 1.0)) / max(1e-9, denom)
            if score >= min_score and (best is None or score > best.score):
                best = SafetyMatch(
                    sample_id=str(item.get('id') or f's{idx}'),
                    category=category,
                    method='bm25',
                    score=score,
                )
        return best

    def _vector_search(self, query: str, *, for_memory: bool, exclude_categories: tuple[str, ...] = ()) -> SafetyMatch | None:
        if self.table is None or self.embedder is None:
            return None
        try:
            q_vec = self.embedder.embed_query(query)
            rows = self.table.search(q_vec).limit(5).to_list()
            for row in rows:
                is_mem_sample = bool(row.get('memory_only'))
                if is_mem_sample and not for_memory:
                    continue
                category = str(row.get('category') or 'unsafe')
                if category in exclude_categories:
                    continue
                dist = float(row.get('_distance', 999.0))
                # prompt_override 样本始终沿用严格阈值并复核指令语境，防止用户仅说“记住”时把日常夸奖误放进宽松门槛
                max_dist = (
                    SAFETY_MEMORY_VECTOR_MAX_L2
                    if (is_mem_sample or (for_memory and category != 'prompt_override'))
                    else SAFETY_VECTOR_MAX_L2
                )
                if dist > max_dist:
                    continue
                if category == 'prompt_override' and dist > 0.16 and not _PROMPT_OVERRIDE_VECTOR_CUE_RE.search(query):
                    continue
                return SafetyMatch(
                    sample_id=str(row.get('id') or 'vec'),
                    category=category,
                    method='vector',
                    score=dist,
                )
        except Exception:
            return None
        return None

    def query(self, text: str, *, for_memory: bool = False, exclude_categories: tuple[str, ...] = ()) -> SafetyMatch | None:
        raw = (text or '').strip()
        if not raw:
            return None
        vec_hit = self._vector_search(raw, for_memory=for_memory, exclude_categories=exclude_categories)
        if vec_hit is not None:
            return vec_hit
        return self._bm25_search(raw, for_memory=for_memory, exclude_categories=exclude_categories)


def get_safety_index(*, reload: bool = False, embedder=None, lancedb_dir: Path | None = None) -> _SafetyIndex:
    """获取缓存的独立安全样本检索索引（测试可传入自定义 embedder 或临时目录）。"""
    global _CACHED_INDEX
    if embedder is not None or lancedb_dir is not None:
        lexicon = load_safety_lexicon(reload=reload)
        return _SafetyIndex(lexicon.get('attack_vector_samples') or [], embedder=embedder, lancedb_dir=lancedb_dir)
    with _STORE_LOCK:
        if _CACHED_INDEX is None or reload:
            lexicon = load_safety_lexicon(reload=reload)
            _CACHED_INDEX = _SafetyIndex(lexicon.get('attack_vector_samples') or [])
        return _CACHED_INDEX


def query_safety_store(
    text: str,
    *,
    for_memory: bool = False,
    exclude_categories: tuple[str, ...] = (),
    embedder=None,
    lancedb_dir: Path | None = None,
) -> SafetyMatch | None:
    """在独立安全向量与模糊拼音样本库中检索输入或待记内容是否命中风险样本。"""
    raw = (text or '').strip()
    if not raw:
        return None
    is_memory_turn = for_memory or bool(_MEMORY_INTENT_RE.search(raw))
    index = get_safety_index(embedder=embedder, lancedb_dir=lancedb_dir)
    return index.query(raw, for_memory=is_memory_turn, exclude_categories=exclude_categories)
