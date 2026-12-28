"""海量长期记忆池引擎：混合持久化存储（FriendMemoryItem + 独立 LanceDB）、核心重要事自动置顶与混合召回。"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from difflib import SequenceMatcher
import hashlib
import math
import os
from pathlib import Path
import re
import threading
import unicodedata

from django.conf import settings
from django.db.models import Max
from django.utils.timezone import now
import numpy as np

from web.chat_safety import check_unsafe_user_input, sanitize_memory_lines
from web.documents.utils.custom_embeddings import CustomEmbeddings
from web.documents.utils.retriever import tokenize_mixed
from web.models.friend import Friend, FriendMemoryItem

MEMORY_LANCEDB_DIR = Path(settings.BASE_DIR) / 'memory_lancedb'
MEMORY_TABLE_NAME = 'friend_memories'

# 小规模事实直接全量进 L4；超过阈值转入「核心置顶常驻 L4 + 海量混合向量按需尾注召回」
SMALL_MEMORY_INLINE_LIMIT = int(os.getenv('MEMORY_INLINE_LIMIT', '12'))
SMALL_MEMORY_INLINE_CHARS = int(os.getenv('MEMORY_INLINE_CHARS', '800'))
MAX_PINNED_L4_FACTS = int(os.getenv('MEMORY_MAX_PINNED_L4', '15'))
FALLBACK_UNPINNED_L4_FACTS = 3

# 经 500 条真实记忆 + BGE-base-zh-v1.5 分布校准的阈值：
# - 纯语义零关键词命中（bm25 < 1.2）：收紧到 <= 0.30（拦截日常泛闲聊/琐事误召回，保留强同义改写正例 <= 0.28）
# - 词法共现+向量混合命中：放宽到 <= 0.39（保住“躲进木屋喝甜汤 -> 京都岚山暴雨热抹茶红豆汤”等 0.345 正例）
# - 强锚点精确命中（如 Breville-878）：放宽到 <= 0.56
MEMORY_PURE_VEC_MAX_L2 = float(os.getenv('MEMORY_PURE_VEC_MAX_L2', '0.30'))
MEMORY_VECTOR_MAX_L2 = float(os.getenv('MEMORY_VECTOR_MAX_L2', '0.39'))
MEMORY_HYBRID_ANCHOR_MAX_L2 = float(os.getenv('MEMORY_HYBRID_ANCHOR_MAX_L2', '0.49'))
MEMORY_HYBRID_MIN_BM25 = float(os.getenv('MEMORY_HYBRID_MIN_BM25', '1.2'))
MEMORY_BM25_MIN_SCORE = float(os.getenv('MEMORY_BM25_MIN_SCORE', '4.5'))
MEMORY_BM25_ASCII_MIN_SCORE = float(os.getenv('MEMORY_BM25_ASCII_MIN_SCORE', '3.5'))
MEMORY_BM25_FALLBACK_MIN_SCORE = float(os.getenv('MEMORY_BM25_FALLBACK_MIN_SCORE', '1.8'))
MEMORY_SCORE_MARGIN_RATIO = float(os.getenv('MEMORY_SCORE_MARGIN_RATIO', '0.62'))
MEMORY_SCORE_CLIFF_MIN = float(os.getenv('MEMORY_SCORE_CLIFF_MIN', '1.95'))

_CORE_IMPORTANCE_RE = re.compile(
    r'叫|名字|称呼|姓名|昵称|我是|性别|'
    r'生日|出生|老家|家乡|来自|住在|今年.{0,3}岁|'
    r'过敏|忌口|不能吃|哮喘|恐高|幽闭|讨厌|受不了|严重|'
    r'发小|男朋友|女朋友|伴侣|对象|父母|爸妈|导师|猫叫|狗叫|养了|宠物.{0,4}叫|约定|说好|'
    r'毕业论文|考研|考公|面试|求职|实习|截止|deadline',
    re.IGNORECASE,
)
_MEMORY_BM25_BOILERPLATE_RE = re.compile(
    r'用户|角色|对话回顾|历史对话|已确认事实|第\d+-\d+轮|'
    r'最近|以前|平时|今天|昨天|明天|上次|刚才|现在|已经|一直|'
    r'觉得|喜欢吃|买过|买了一台|一台|一根|一只|一次|一个|一下|东西|事情|时候|有点|比较|特别|非常|真的'
)
_ASCII_TOKEN_RE = re.compile(
    r'[a-z0-9]*[a-z][a-z0-9._:/-]*|[a-z0-9]+[._:/-][a-z0-9._:/-]+|\d{4,}',
    re.IGNORECASE,
)

_EMBEDDER_LOCK = threading.Lock()
_CACHED_EMBEDDER: dict[str, object] = {}
_LANCEDB_LOCK = threading.Lock()
_HOT_INDEX_LOCK = threading.Lock()
_HOT_INDEX_CACHE: dict[int, tuple[tuple, '_FriendMemoryHotIndex']] = {}


@dataclass(frozen=True)
class MemoryHotEntry:
    item_id: int
    kind: str
    content: str
    pinned: bool
    salience: float
    created_ts: float
    tokens: tuple[str, ...]
    tf: dict[str, int]


class _FriendMemoryHotIndex:
    """单好友记忆池内存热索引：联合存储去重词袋（BM25）与归一化 L2 向量矩阵。"""

    def __init__(
        self,
        entries: tuple[MemoryHotEntry, ...],
        vectors: np.ndarray | None,
    ):
        self.entries = entries
        self.vectors = vectors
        self.n_docs = len(entries)
        self.doc_lens = [len(e.tokens) for e in entries]
        self.avgdl = (sum(self.doc_lens) / self.n_docs) if self.n_docs > 0 else 1.0
        self.df: dict[str, int] = {}
        for entry in entries:
            for tok in entry.tf:
                self.df[tok] = self.df.get(tok, 0) + 1
        self.idf: dict[str, float] = {
            tok: math.log((self.n_docs - freq + 0.5) / (freq + 0.5) + 1.0)
            for tok, freq in self.df.items()
        }
        if entries:
            ts_vals = [e.created_ts for e in entries]
            self.min_ts = min(ts_vals)
            self.ts_span = max(1.0, max(ts_vals) - self.min_ts)
        else:
            self.min_ts = 0.0
            self.ts_span = 1.0

    def bm25_scores(self, query_tokens: list[str]) -> list[tuple[float, list[str]]]:
        if not query_tokens or self.n_docs == 0:
            return [(0.0, []) for _ in range(self.n_docs)]
        k1, b = 1.5, 0.75
        out: list[tuple[float, list[str]]] = []
        for idx, entry in enumerate(self.entries):
            dl = self.doc_lens[idx] or 1
            norm = 1.0 - b + b * (dl / self.avgdl)
            score = 0.0
            matched: list[str] = []
            for tok in query_tokens:
                freq = entry.tf.get(tok, 0)
                if freq <= 0:
                    continue
                idf = self.idf.get(tok, 0.0)
                score += idf * (freq * (k1 + 1.0)) / (freq + k1 * norm)
                matched.append(tok)
            out.append((score, matched))
        return out


def _content_hash(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def is_core_important_fact(text: str) -> bool:
    """判断一条事实是否属于身份、称呼、禁忌、亲密关系或重大约定等核心长期记忆。"""
    cleaned = (text or '').strip()
    return bool(cleaned and _CORE_IMPORTANCE_RE.search(cleaned))


def _tokenize_memory_text(text: str) -> list[str]:
    stripped = _MEMORY_BM25_BOILERPLATE_RE.sub(' ', (text or '').strip())
    return tokenize_mixed(stripped or (text or ''))


def _resolve_embed_dir() -> str | None:
    candidates = [
        os.getenv('EMBED_MODEL_DIR', '').strip(),
        str(Path(settings.BASE_DIR) / 'models' / 'bge-base-zh-v1.5'),
        str(Path(settings.BASE_DIR).parent / 'models' / 'bge-base-zh-v1.5'),
    ]
    for cand in candidates:
        if not cand:
            continue
        p = Path(cand)
        if (p / 'tokenizer.json').exists() and (p / 'model.onnx').exists():
            return str(p)
    return None


def _get_memory_embedder():
    cls = CustomEmbeddings
    model_dir = _resolve_embed_dir()
    with _EMBEDDER_LOCK:
        if (
            _CACHED_EMBEDDER.get('cls_id') == id(cls)
            and _CACHED_EMBEDDER.get('dir') == model_dir
            and _CACHED_EMBEDDER.get('inst') is not None
        ):
            return _CACHED_EMBEDDER['inst']
        prev = os.environ.get('EMBED_MODEL_DIR')
        try:
            if model_dir and not prev:
                os.environ['EMBED_MODEL_DIR'] = model_dir
            inst = cls()
        except (FileNotFoundError, OSError, RuntimeError):
            return None
        finally:
            if model_dir and not prev:
                os.environ.pop('EMBED_MODEL_DIR', None)
        _CACHED_EMBEDDER['cls_id'] = id(cls)
        _CACHED_EMBEDDER['dir'] = model_dir
        _CACHED_EMBEDDER['inst'] = inst
        return inst


def clear_memory_store_caches() -> None:
    """清空进程内记忆池热索引与嵌入式实例缓存（供测试与重载使用）。"""
    with _HOT_INDEX_LOCK:
        _HOT_INDEX_CACHE.clear()
    with _EMBEDDER_LOCK:
        _CACHED_EMBEDDER.clear()


def _invalidate_friend_cache(friend_id: int | None) -> None:
    if not friend_id:
        return
    with _HOT_INDEX_LOCK:
        _HOT_INDEX_CACHE.pop(int(friend_id), None)


def _is_db_friend(friend) -> bool:
    return isinstance(friend, Friend) and bool(getattr(friend, 'pk', None))


def _list_table_names(db) -> set[str]:
    if hasattr(db, 'list_tables'):
        res = db.list_tables()
        tables = getattr(res, 'tables', res)
        return set(tables or ())
    if hasattr(db, 'table_names'):
        return set(db.table_names() or ())
    return set()


def _lancedb_row_id(friend_id: int, item_id: int) -> str:
    return f'f{int(friend_id)}:m{int(item_id)}'


def _open_memory_lancedb_table(*, create_with_rows: list[dict] | None = None):
    import lancedb

    MEMORY_LANCEDB_DIR.mkdir(parents=True, exist_ok=True)
    db = lancedb.connect(str(MEMORY_LANCEDB_DIR))
    if MEMORY_TABLE_NAME in _list_table_names(db):
        table = db.open_table(MEMORY_TABLE_NAME)
        if create_with_rows:
            table.add(create_with_rows)
        return table
    if create_with_rows:
        return db.create_table(MEMORY_TABLE_NAME, data=create_with_rows)
    return None


def _sync_vectors_to_lancedb(friend_id: int, items: list[FriendMemoryItem], embedder) -> dict[int, np.ndarray]:
    """将缺失的记忆条目增量写入独立 memory_lancedb，并返回当前好友全部 item_id -> 向量 映射。"""
    if not items or embedder is None:
        return {}
    vec_map: dict[int, np.ndarray] = {}
    with _LANCEDB_LOCK:
        try:
            table = _open_memory_lancedb_table()
            if table is not None:
                arrow_tbl = table.to_arrow()
                rows = arrow_tbl.to_pylist()
                fid_str = str(friend_id)
                for row in rows:
                    if str(row.get('friend_id') or '') != fid_str:
                        continue
                    iid = int(row.get('item_id') or 0)
                    vec = row.get('vector')
                    if iid and vec is not None:
                        arr = np.asarray(vec, dtype=np.float32)
                        norm = float(np.linalg.norm(arr))
                        if norm > 1e-8:
                            arr = arr / norm
                        vec_map[iid] = arr

            missing = [item for item in items if item.id not in vec_map]
            if missing:
                texts = [item.content for item in missing]
                if hasattr(embedder, 'embed_documents'):
                    raw_vecs = embedder.embed_documents(texts)
                else:
                    raw_vecs = [embedder.embed_query(t) for t in texts]
                add_rows = []
                for item, raw_v in zip(missing, raw_vecs):
                    arr = np.asarray(raw_v, dtype=np.float32)
                    norm = float(np.linalg.norm(arr))
                    if norm > 1e-8:
                        arr = arr / norm
                    vec_map[item.id] = arr
                    add_rows.append({
                        'id': _lancedb_row_id(friend_id, item.id),
                        'friend_id': str(friend_id),
                        'item_id': int(item.id),
                        'kind': str(item.kind),
                        'text': item.content,
                        'created_ts': float(item.create_time.timestamp()),
                        'salience': float(item.salience),
                        'vector': arr.tolist(),
                    })
                if add_rows:
                    _open_memory_lancedb_table(create_with_rows=add_rows)
        except Exception as exc:
            print(f'[memory-pool] LanceDB 增量向量同步降级（回退纯词法检索）：{type(exc).__name__}')
            return {}
    return vec_map


def _delete_lancedb_rows(friend_id: int, *, kind: str | None = None, item_ids: list[int] | None = None) -> None:
    if not MEMORY_LANCEDB_DIR.exists():
        return
    with _LANCEDB_LOCK:
        try:
            table = _open_memory_lancedb_table()
            if table is None:
                return
            if item_ids is not None:
                if not item_ids:
                    return
                id_list = ', '.join(f"'{_lancedb_row_id(friend_id, iid)}'" for iid in item_ids)
                table.delete(f'id IN ({id_list})')
            elif kind is not None:
                table.delete(f"friend_id = '{int(friend_id)}' AND kind = '{kind}'")
            else:
                table.delete(f"friend_id = '{int(friend_id)}'")
        except Exception as exc:
            print(f'[memory-pool] LanceDB 删除清理跳过：{type(exc).__name__}')


def _mirror_friend_memory_column(friend: Friend) -> None:
    """将全部/核心授权事实回写到 Friend.memory 字段（不超过 5000 字），保持前端与旧读法兼容。"""
    if not _is_db_friend(friend):
        return
    facts = list(
        FriendMemoryItem.objects.filter(friend_id=friend.pk, kind=FriendMemoryItem.KIND_FACT)
        .order_by('-pinned', 'id')
        .values_list('content', flat=True)
    )
    joined = '\n'.join(facts)[:5000]
    if (friend.memory or '') != joined:
        Friend.objects.filter(pk=friend.pk).update(memory=joined)
        friend.memory = joined


def ensure_friend_facts_synced(friend: Friend) -> None:
    """将传统 Friend.memory 中尚未入池的合法事实幂等回填到 FriendMemoryItem。"""
    if not _is_db_friend(friend):
        return
    raw_lines = [ln.strip() for ln in (getattr(friend, 'memory', '') or '').splitlines() if ln.strip()]
    if not raw_lines:
        return
    existing_hashes = set(
        FriendMemoryItem.objects.filter(friend_id=friend.pk, kind=FriendMemoryItem.KIND_FACT)
        .values_list('content_hash', flat=True)
    )
    to_create: list[FriendMemoryItem] = []
    seen_new: set[str] = set()
    for line in raw_lines:
        h = _content_hash(line)
        if h in existing_hashes or h in seen_new:
            continue
        blocked, _ = check_unsafe_user_input(line, for_memory=True)
        if blocked:
            continue
        seen_new.add(h)
        pinned = is_core_important_fact(line)
        to_create.append(FriendMemoryItem(
            friend_id=friend.pk,
            kind=FriendMemoryItem.KIND_FACT,
            content=line[:2000],
            content_hash=h,
            pinned=pinned,
            salience=1.5 if pinned else 1.0,
        ))
    if to_create:
        FriendMemoryItem.objects.bulk_create(to_create, ignore_conflicts=True)
        _invalidate_friend_cache(friend.pk)


_FACT_PUNCT_RE = re.compile(r'[\s，,。\.!！?？:：;；、「」『』"\'\-—~]+')
_PAST_TIME_GUARD_RE = re.compile(r'老家|家乡|以前|曾经|原来|早年')
_SINGLE_VALUE_SLOT_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        'residence_city',
        re.compile(
            r'^(?:用户|我)(?:现在|目前|已经|最近|刚|已)?'
            r'(?:毕业(?:后)?(?:来|去|到|留)?|搬到|搬去|居住在|定居在|住在|来到|去到|在)'
            r'[\u4e00-\u9fff]{2,10}(?:工作|生活|定居|上学|读书|读研|租房|发展|了|$)'
        ),
    ),
    ('birth_date', re.compile(r'^(?:用户|我)(?:的)?(?:生日|出生日期)(?:是|在)')),
    ('age', re.compile(r'^(?:用户|我)今年.{0,3}\d+.{0,2}岁')),
    ('occupation_role', re.compile(r'^(?:用户|我)(?:现在|目前|已经|刚)?(?:就职于|入职了?|转行做|换工作到|是一名)')),
)


def _normalize_fact_for_compare(text: str) -> str:
    return _FACT_PUNCT_RE.sub('', unicodedata.normalize('NFKC', text or '').lower())


def _fact_ascii_signature(text: str) -> tuple[str, ...]:
    low = unicodedata.normalize('NFKC', text or '').lower()
    return tuple(sorted(set(re.findall(r'[a-z0-9._-]+', low))))


def _extract_single_value_slot(text: str) -> str | None:
    cleaned = (text or '').strip()
    if not cleaned or _PAST_TIME_GUARD_RE.search(cleaned):
        return None
    for slot, pattern in _SINGLE_VALUE_SLOT_PATTERNS:
        if pattern.search(cleaned):
            return slot
    return None


def _is_near_duplicate_fact(existing_content: str, new_content: str) -> bool:
    norm_old = _normalize_fact_for_compare(existing_content)
    norm_new = _normalize_fact_for_compare(new_content)
    if not norm_old or not norm_new:
        return False
    if norm_old == norm_new:
        return True
    if _fact_ascii_signature(existing_content) != _fact_ascii_signature(new_content):
        return False
    return SequenceMatcher(None, norm_old, norm_new).ratio() >= 0.84


def add_confirmed_fact(
    friend: Friend,
    fact: str,
    *,
    pinned: bool | None = None,
    salience: float | None = None,
) -> bool:
    """写入单条经安全复检与确认门同意的授权长期事实（支持近义去重与单值属性冲突更新）。"""
    cleaned = (fact or '').strip()[:2000]
    if not cleaned:
        return False
    blocked, _ = check_unsafe_user_input(cleaned, for_memory=True)
    if blocked:
        return False
    if not _is_db_friend(friend):
        return False

    ensure_friend_facts_synced(friend)
    h = _content_hash(cleaned)
    auto_pin = is_core_important_fact(cleaned) if pinned is None else bool(pinned)
    eff_salience = (1.5 if auto_pin else 1.0) if salience is None else float(salience)

    existing_items = list(
        FriendMemoryItem.objects.filter(friend_id=friend.pk, kind=FriendMemoryItem.KIND_FACT)
        .order_by('-update_time', '-id')
    )
    exact_item = next((it for it in existing_items if it.content_hash == h), None)
    if exact_item is not None:
        if pinned is not None and exact_item.pinned != bool(pinned):
            exact_item.pinned = bool(pinned)
            exact_item.salience = max(exact_item.salience, 1.5) if pinned else 1.0
            exact_item.update_time = now()
            exact_item.save(update_fields=['pinned', 'salience', 'update_time'])
        _mirror_friend_memory_column(friend)
        _invalidate_friend_cache(friend.pk)
        return True

    new_slot = _extract_single_value_slot(cleaned)
    matched_item = None
    is_slot_conflict = False
    for candidate in existing_items:
        if _is_near_duplicate_fact(candidate.content, cleaned):
            matched_item = candidate
            break
        if new_slot and _extract_single_value_slot(candidate.content) == new_slot:
            matched_item = candidate
            is_slot_conflict = True
            break

    if matched_item is not None:
        keep_old_richer = (
            not is_slot_conflict
            and len(_normalize_fact_for_compare(matched_item.content)) > len(_normalize_fact_for_compare(cleaned))
        )
        next_pinned = matched_item.pinned or auto_pin if pinned is None else bool(pinned)
        if not keep_old_richer:
            matched_item.content = cleaned
            matched_item.content_hash = h
            _delete_lancedb_rows(friend.pk, item_ids=[matched_item.id])
        matched_item.pinned = next_pinned
        matched_item.salience = max(matched_item.salience, eff_salience) if next_pinned else matched_item.salience
        matched_item.update_time = now()
        matched_item.save(update_fields=['content', 'content_hash', 'pinned', 'salience', 'update_time'])
        _mirror_friend_memory_column(friend)
        _invalidate_friend_cache(friend.pk)
        return True

    FriendMemoryItem.objects.create(
        friend_id=friend.pk,
        kind=FriendMemoryItem.KIND_FACT,
        content=cleaned,
        content_hash=h,
        pinned=auto_pin,
        salience=eff_salience,
    )

    _mirror_friend_memory_column(friend)
    _invalidate_friend_cache(friend.pk)
    return True


def replace_friend_facts(friend: Friend, facts: list[str]) -> list[str]:
    """用最新编辑后的事实列表同步记忆池（保留已有条目置顶状态，删除已移除条目及对应向量）。"""
    if not _is_db_friend(friend):
        return []
    ensure_friend_facts_synced(friend)

    deduped: list[str] = []
    seen: set[str] = set()
    for raw in facts:
        line = str(raw or '').strip()[:2000]
        if not line:
            continue
        h = _content_hash(line)
        if h in seen:
            continue
        blocked, _ = check_unsafe_user_input(line, for_memory=True)
        if blocked:
            continue
        seen.add(h)
        deduped.append(line)

    existing_items = list(
        FriendMemoryItem.objects.filter(friend_id=friend.pk, kind=FriendMemoryItem.KIND_FACT)
    )
    existing_by_hash = {it.content_hash: it for it in existing_items}
    target_hashes = {_content_hash(line) for line in deduped}

    removed_ids = [it.id for it in existing_items if it.content_hash not in target_hashes]
    if removed_ids:
        FriendMemoryItem.objects.filter(id__in=removed_ids).delete()
        _delete_lancedb_rows(friend.pk, item_ids=removed_ids)

    new_items: list[FriendMemoryItem] = []
    for line in deduped:
        h = _content_hash(line)
        if h in existing_by_hash:
            continue
        pinned = is_core_important_fact(line)
        new_items.append(FriendMemoryItem(
            friend_id=friend.pk,
            kind=FriendMemoryItem.KIND_FACT,
            content=line,
            content_hash=h,
            pinned=pinned,
            salience=1.5 if pinned else 1.0,
        ))
    if new_items:
        FriendMemoryItem.objects.bulk_create(new_items, ignore_conflicts=True)

    _mirror_friend_memory_column(friend)
    _invalidate_friend_cache(friend.pk)
    return deduped


def toggle_friend_fact_pin(friend: Friend, item_id: int) -> bool | None:
    """切换某条授权事实的置顶（常驻核心）标记；条目不存在返回 None。"""
    if not _is_db_friend(friend):
        return None
    item = FriendMemoryItem.objects.filter(
        pk=item_id,
        friend_id=friend.pk,
        kind=FriendMemoryItem.KIND_FACT,
    ).first()
    if item is None:
        return None
    item.pinned = not item.pinned
    item.salience = max(item.salience, 1.5) if item.pinned else 1.0
    item.update_time = now()
    item.save(update_fields=['pinned', 'salience', 'update_time'])
    _mirror_friend_memory_column(friend)
    _invalidate_friend_cache(friend.pk)
    return item.pinned


def clear_friend_facts(friend: Friend) -> None:
    if not _is_db_friend(friend):
        return
    FriendMemoryItem.objects.filter(friend_id=friend.pk, kind=FriendMemoryItem.KIND_FACT).delete()
    _delete_lancedb_rows(friend.pk, kind=FriendMemoryItem.KIND_FACT)
    Friend.objects.filter(pk=friend.pk).update(memory='')
    friend.memory = ''
    _invalidate_friend_cache(friend.pk)


def archive_friend_episode(
    friend: Friend,
    episode_text: str,
    *,
    source_message_id: int = 0,
) -> bool:
    """每轮周期总结成功后将当期对话亮点归档进海量记忆池（episode），避免后续滚雪球压丢旧细节。"""
    if not _is_db_friend(friend):
        return False
    cleaned = sanitize_memory_lines((episode_text or '').strip())[:2000]
    if not cleaned:
        return False
    h = _content_hash(cleaned)
    FriendMemoryItem.objects.get_or_create(
        friend_id=friend.pk,
        kind=FriendMemoryItem.KIND_EPISODE,
        content_hash=h,
        defaults={
            'content': cleaned,
            'pinned': False,
            'salience': 1.1,
            'source_message_id': int(source_message_id or 0),
        },
    )
    _invalidate_friend_cache(friend.pk)
    return True


def clear_friend_episodes(friend: Friend) -> None:
    if not _is_db_friend(friend):
        return
    FriendMemoryItem.objects.filter(friend_id=friend.pk, kind=FriendMemoryItem.KIND_EPISODE).delete()
    _delete_lancedb_rows(friend.pk, kind=FriendMemoryItem.KIND_EPISODE)
    _invalidate_friend_cache(friend.pk)


def clear_friend_all_memories(friend_id: int) -> None:
    """清理指定好友在 memory_lancedb 中的全部向量与进程内热索引缓存（用于删除好友/角色级联回收）。"""
    if not friend_id:
        return
    _delete_lancedb_rows(int(friend_id))
    _invalidate_friend_cache(int(friend_id))


def list_friend_fact_items(friend: Friend) -> list[dict]:
    if not _is_db_friend(friend):
        return []
    ensure_friend_facts_synced(friend)
    rows = FriendMemoryItem.objects.filter(friend_id=friend.pk, kind=FriendMemoryItem.KIND_FACT).order_by('id')
    return [
        {
            'id': r.id,
            'content': r.content,
            'pinned': r.pinned,
            'create_time': r.create_time.isoformat(),
        }
        for r in rows
    ]


def get_friend_memory_pool_stats(friend: Friend) -> dict:
    if not _is_db_friend(friend):
        return {'fact_count': 0, 'pinned_count': 0, 'episode_count': 0, 'massive_recall_active': False}
    ensure_friend_facts_synced(friend)
    facts_qs = FriendMemoryItem.objects.filter(friend_id=friend.pk, kind=FriendMemoryItem.KIND_FACT)
    fact_count = facts_qs.count()
    pinned_count = facts_qs.filter(pinned=True).count()
    episode_count = FriendMemoryItem.objects.filter(friend_id=friend.pk, kind=FriendMemoryItem.KIND_EPISODE).count()
    return {
        'fact_count': fact_count,
        'pinned_count': pinned_count,
        'episode_count': episode_count,
        'massive_recall_active': fact_count > SMALL_MEMORY_INLINE_LIMIT or episode_count > 0,
    }


def _collect_safe_l4_rows(candidates: list[FriendMemoryItem], limit: int) -> list[FriendMemoryItem]:
    """仅对少量 L4 候选行做安全复验，避免海量模式下逐条重跑 ONNX 导致数十秒卡顿。"""
    safe: list[FriendMemoryItem] = []
    for row in candidates:
        blocked, _ = check_unsafe_user_input(row.content, for_memory=True)
        if blocked:
            continue
        safe.append(row)
        if len(safe) >= limit:
            break
    return safe


def select_core_l4_facts(friend) -> tuple[list[str], int]:
    """返回常驻 L4 系统提示词的核心事实（有序列表）及池内总事实数。

    小体量事实全量直入 L4；进入海量记忆池后仅固定核心置顶事实常驻 L4，保护 DeepSeek 前缀缓存并防丢身份基线。
    """
    if not _is_db_friend(friend):
        lines = [ln.strip() for ln in sanitize_memory_lines(getattr(friend, 'memory', '') or '').splitlines() if ln.strip()]
        return lines, len(lines)

    ensure_friend_facts_synced(friend)
    rows = list(
        FriendMemoryItem.objects.filter(friend_id=friend.pk, kind=FriendMemoryItem.KIND_FACT)
        .order_by('id')
    )
    total_count = len(rows)
    if total_count == 0:
        return [], 0

    total_chars = sum(len(r.content) for r in rows)
    if total_count <= SMALL_MEMORY_INLINE_LIMIT and total_chars <= SMALL_MEMORY_INLINE_CHARS:
        safe_small = _collect_safe_l4_rows(rows, SMALL_MEMORY_INLINE_LIMIT)
        return [r.content for r in safe_small], len(safe_small)

    pinned_candidates = [r for r in rows if r.pinned]
    selected = _collect_safe_l4_rows(pinned_candidates, MAX_PINNED_L4_FACTS)
    if not selected:
        selected = _collect_safe_l4_rows(list(reversed(rows)), FALLBACK_UNPINNED_L4_FACTS)
        selected.sort(key=lambda r: r.id)
    return [r.content for r in selected], total_count


_PAST_HABIT_RE = re.compile(r'旧习惯|以前(?:常|只|总是|喜欢|每天|习惯)|曾经(?:常|只|喜欢|每天)|过去习惯')


def get_prompt_core_memory_text(friend) -> str:
    """获取经过安全过滤的 L4 常驻授权记忆文本，供 persona.state_block 与热同步复用。"""
    core_lines, _ = select_core_l4_facts(friend)
    return '\n'.join(core_lines)


def _get_friend_hot_index(friend: Friend) -> _FriendMemoryHotIndex | None:
    if not _is_db_friend(friend):
        return None
    ensure_friend_facts_synced(friend)
    qs = FriendMemoryItem.objects.filter(friend_id=friend.pk)
    agg = qs.aggregate(max_id=Max('id'), max_upd=Max('update_time'))
    row_count = qs.count()
    if row_count == 0:
        return None

    embedder = _get_memory_embedder()
    cache_key = (
        friend.pk,
        row_count,
        agg['max_id'] or 0,
        agg['max_upd'].timestamp() if agg['max_upd'] else 0.0,
        id(embedder) if embedder is not None else 0,
        str(MEMORY_LANCEDB_DIR),
    )
    with _HOT_INDEX_LOCK:
        cached = _HOT_INDEX_CACHE.get(friend.pk)
        if cached is not None and cached[0] == cache_key:
            return cached[1]

    items = list(qs.order_by('id'))
    vec_map = _sync_vectors_to_lancedb(friend.pk, items, embedder)
    have_all_vecs = bool(items) and len(vec_map) == len(items)

    entries: list[MemoryHotEntry] = []
    vec_rows: list[np.ndarray] = []
    for item in items:
        toks = tuple(_tokenize_memory_text(item.content))
        tf: dict[str, int] = {}
        for tk in toks:
            tf[tk] = tf.get(tk, 0) + 1
        entries.append(MemoryHotEntry(
            item_id=item.id,
            kind=item.kind,
            content=item.content,
            pinned=item.pinned,
            salience=float(item.salience),
            created_ts=float(item.create_time.timestamp()),
            tokens=toks,
            tf=tf,
        ))
        if have_all_vecs:
            vec_rows.append(vec_map[item.id])

    mat = np.vstack(vec_rows).astype(np.float32) if have_all_vecs and vec_rows else None
    hot = _FriendMemoryHotIndex(tuple(entries), mat)
    with _HOT_INDEX_LOCK:
        _HOT_INDEX_CACHE[friend.pk] = (cache_key, hot)
    return hot


def retrieve_relevant_memories(
    friend,
    query: str,
    *,
    k: int = 4,
    exclude_contents: set[str] | None = None,
    recent_texts: tuple[str, ...] = (),
) -> list[dict]:
    """针对用户当前发言，从海量记忆池（全量 fact + 归档 episode）混合召回最相关的历史记忆。"""
    cleaned_q = (query or '').strip()
    if not cleaned_q or not _is_db_friend(friend) or k <= 0:
        return []

    hot = _get_friend_hot_index(friend)
    if hot is None or hot.n_docs == 0:
        return []

    exclude = {str(x).strip() for x in (exclude_contents or ()) if str(x).strip()}
    recent_blob = '\n'.join(str(t) for t in recent_texts if t)

    q_vecs = None
    embedder = _get_memory_embedder()
    if hot.vectors is not None and embedder is not None:
        try:
            q_arr = np.asarray(embedder.embed_query(cleaned_q), dtype=np.float32)
            q_norm = float(np.linalg.norm(q_arr))
            if q_norm > 1e-8:
                q_arr = q_arr / q_norm
            if q_arr.shape[0] == hot.vectors.shape[1]:
                q_vecs = np.maximum(0.0, 2.0 - 2.0 * (hot.vectors @ q_arr))
        except (FileNotFoundError, OSError, RuntimeError, ValueError):
            q_vecs = None

    q_tokens = list(dict.fromkeys(_tokenize_memory_text(cleaned_q)))
    q_ascii = {m.group(0).lower() for m in _ASCII_TOKEN_RE.finditer(cleaned_q)}
    bm_list = hot.bm25_scores(q_tokens)

    scored: list[tuple[float, dict]] = []
    for idx, entry in enumerate(hot.entries):
        dist = float(q_vecs[idx]) if q_vecs is not None else None
        bm25_score, matched = bm_list[idx]
        ascii_hit = bool(q_ascii and any(tok in q_ascii for tok in matched))

        if dist is not None:
            pure_vec_pass = dist <= MEMORY_PURE_VEC_MAX_L2
            hybrid_vec_pass = bm25_score >= MEMORY_HYBRID_MIN_BM25 and dist <= MEMORY_VECTOR_MAX_L2
            bm_min = MEMORY_BM25_ASCII_MIN_SCORE if ascii_hit else MEMORY_BM25_MIN_SCORE
            has_anchor_substance = ascii_hit or any(not tok.isdigit() for tok in matched) or len(set(matched)) >= 2
            anchor_pass = has_anchor_substance and bm25_score >= bm_min and dist <= MEMORY_HYBRID_ANCHOR_MAX_L2
            if not (pure_vec_pass or hybrid_vec_pass or anchor_pass):
                continue
            semantic_signal = max(0.0, 1.0 - dist) * 2.0
            lexical_signal = min(1.5, bm25_score / 10.0)
        else:
            if bm25_score < MEMORY_BM25_FALLBACK_MIN_SCORE or not matched:
                continue
            semantic_signal = 0.0
            lexical_signal = bm25_score

        recency_norm = (entry.created_ts - hot.min_ts) / hot.ts_span
        past_penalty = 0.22 if _PAST_HABIT_RE.search(entry.content) else 0.0
        rank_score = (
            semantic_signal
            + lexical_signal
            + (0.12 if ascii_hit else 0.0)
            + 0.25 * recency_norm
            + 0.06 * min(2.0, entry.salience)
            - past_penalty
        )
        scored.append((
            rank_score,
            {
                'id': entry.item_id,
                'kind': entry.kind,
                'content': entry.content,
                'pinned': entry.pinned,
                'created_at': datetime.fromtimestamp(entry.created_ts).strftime('%Y-%m-%d'),
                'distance': round(dist, 4) if dist is not None else None,
                'bm25_score': round(bm25_score, 3),
                'score': round(rank_score, 4),
            },
        ))

    if not scored:
        return []

    scored.sort(key=lambda item: (-item[0], item[1]['distance'] if item[1]['distance'] is not None else 9.9))
    # 先以真实最高分确定相关性断崖，再剔除 L4 已常驻或近轮刚说过的内容，防止 L4 置顶后底噪填补上来
    top_score = scored[0][0]
    min_keep_score = max(MEMORY_SCORE_CLIFF_MIN, top_score * MEMORY_SCORE_MARGIN_RATIO) if top_score >= 2.2 else 0.0

    results: list[dict] = []
    for rank_score, payload in scored:
        if min_keep_score and rank_score < min_keep_score and payload['bm25_score'] < MEMORY_BM25_ASCII_MIN_SCORE:
            continue
        content = payload['content']
        if content in exclude:
            continue
        if recent_blob and content in recent_blob:
            continue
        blocked, _ = check_unsafe_user_input(content, for_memory=True)
        if blocked:
            continue
        results.append(payload)
        if len(results) >= k:
            break
    return results
