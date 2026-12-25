"""知识库混合检索模块：BM25 关键词检索 + BGE 向量检索 + RRF 倒数排名融合。"""
import math
import os
import re
import threading
from dataclasses import dataclass

import numpy as np
from langchain_core.documents import Document

TABLE_NAME = 'my_knowledge_base'

# L2 向量距离阈值（越小越相关；多文档扩展后经评测集校准：0.85 兼顾语义召回与无关拒答）
KB_DISTANCE_THRESHOLD = float(os.getenv('KB_DISTANCE_THRESHOLD', '0.85'))
# 仅靠 BM25 召回时的语义距离安全上限，防止完全无关话题因偶然重叠词误命中
KB_HYBRID_MAX_DISTANCE = float(os.getenv('KB_HYBRID_MAX_DISTANCE', '1.35'))
# 多词英文/数字技术标识（如 24000Hz PCM）精确命中时，适当放宽中文向量距离上限
KB_HYBRID_EXACT_ASCII_MAX_DISTANCE = float(os.getenv('KB_HYBRID_EXACT_ASCII_MAX_DISTANCE', '1.65'))
# BM25 最低置信分数与强命中分数
KB_BM25_MIN_SCORE = float(os.getenv('KB_BM25_MIN_SCORE', '2.8'))
KB_BM25_CJK_MIN_SCORE = float(os.getenv('KB_BM25_CJK_MIN_SCORE', '3.6'))
KB_BM25_STRONG_SCORE = float(os.getenv('KB_BM25_STRONG_SCORE', '4.5'))
# RRF（Reciprocal Rank Fusion）平滑常数与权重
KB_RRF_K = int(os.getenv('KB_RRF_K', '60'))
KB_VEC_WEIGHT = float(os.getenv('KB_VEC_WEIGHT', '1.0'))
KB_BM25_WEIGHT = float(os.getenv('KB_BM25_WEIGHT', '1.0'))

_ASCII_TOKEN_RE = re.compile(r'[a-z0-9][a-z0-9._:/-]*[a-z0-9]|[a-z0-9]+')
_CJK_RUN_RE = re.compile(r'[\u4e00-\u9fff]+')
_CJK_STOP_RE = re.compile(
    r'(?:请问|什么|怎么|怎样|如何|哪些|多少|为什么|是否|能否|可以|一下|帮我|告诉|'
    r'的|了|吗|呢|吧|啊|呀|哦|嘛|是|在|有|和|与|或|及|这|那|个|些)'
)
_ASCII_STOPWORDS = frozenset({'a', 'an', 'the', 'is', 'are', 'to', 'of', 'in', 'on', 'for', 'and', 'or'})

_INDEX_CACHE_LOCK = threading.Lock()
_INDEX_CACHE: dict[tuple, 'BM25Index'] = {}
_HOT_VECTOR_CACHE_LOCK = threading.Lock()
_HOT_VECTOR_CACHE: dict[tuple, 'HotVectorTable'] = {}
_HOT_VECTOR_MAX_ROWS = 8000
_STORE_CACHE_LOCK = threading.Lock()
_STORE_CACHE: dict[tuple, tuple] = {}


def tokenize_mixed(text: str) -> list[str]:
    """中英混合分词：保留英文/代码标识符及其子词，中文过滤虚词后切二元词（bigram）。"""
    if not text:
        return []
    lowered = text.lower()
    tokens: list[str] = []

    for match in _ASCII_TOKEN_RE.finditer(lowered):
        tok = match.group(0).strip('._:/-')
        if not tok or tok in _ASCII_STOPWORDS:
            continue
        tokens.append(tok)
        parts = [p for p in re.split(r'[._:/-]+', tok) if len(p) >= 2 and p not in _ASCII_STOPWORDS]
        if len(parts) > 1:
            tokens.extend(parts)

    cleaned_cjk = _CJK_STOP_RE.sub(' ', lowered)
    for run_match in _CJK_RUN_RE.finditer(cleaned_cjk):
        run = run_match.group(0)
        if len(run) == 1:
            tokens.append(run)
        else:
            for i in range(len(run) - 1):
                tokens.append(run[i:i + 2])

    return tokens


@dataclass(frozen=True)
class ChunkRecord:
    content: str
    source: str
    section: str
    character_id: str = 'global'
    doc_id: str = ''
    chunk_id: str = ''
    scenario_id: str = ''


class BM25Index:
    """轻量 Okapi BM25 索引（k1=1.5, b=0.75）。"""

    def __init__(self, records: list[ChunkRecord], k1: float = 1.5, b: float = 0.75):
        self.records = records
        self.k1 = k1
        self.b = b
        self.n_docs = len(records)
        self.doc_lens: list[int] = []
        self.doc_tfs: list[dict[str, int]] = []
        self.df: dict[str, int] = {}

        for rec in records:
            toks = tokenize_mixed(f'{rec.section}\n{rec.content}')
            self.doc_lens.append(len(toks))
            tf: dict[str, int] = {}
            for tok in toks:
                tf[tok] = tf.get(tok, 0) + 1
            self.doc_tfs.append(tf)
            for tok in tf:
                self.df[tok] = self.df.get(tok, 0) + 1

        self.avgdl = (sum(self.doc_lens) / self.n_docs) if self.n_docs > 0 else 1.0
        self.idf: dict[str, float] = {
            tok: math.log((self.n_docs - freq + 0.5) / (freq + 0.5) + 1.0)
            for tok, freq in self.df.items()
        }

    def search(self, query: str, k: int = 10) -> list[tuple[ChunkRecord, float, list[str]]]:
        if self.n_docs == 0:
            return []
        q_tokens = list(dict.fromkeys(tokenize_mixed(query)))
        if not q_tokens:
            return []

        scored: list[tuple[ChunkRecord, float, list[str]]] = []
        for idx, tf in enumerate(self.doc_tfs):
            dl = self.doc_lens[idx] or 1
            norm = 1.0 - self.b + self.b * (dl / self.avgdl)
            score = 0.0
            matched: list[str] = []
            for tok in q_tokens:
                freq = tf.get(tok, 0)
                if freq <= 0:
                    continue
                idf = self.idf.get(tok, 0.0)
                score += idf * (freq * (self.k1 + 1.0)) / (freq + self.k1 * norm)
                matched.append(tok)
            if score > 0.0:
                scored.append((self.records[idx], score, matched))

        scored.sort(key=lambda item: (-item[1], -len(item[2])))
        return scored[:k]


def _extract_records_from_table(table) -> list[ChunkRecord]:
    rows = []
    if hasattr(table, 'to_arrow'):
        try:
            arrow_tbl = table.to_arrow()
            cols = set(arrow_tbl.column_names)
            select_cols = [c for c in ('id', 'text', 'metadata') if c in cols]
            if select_cols:
                arrow_tbl = arrow_tbl.select(select_cols)
            rows = arrow_tbl.to_pylist()
        except Exception:
            rows = []
    if not rows and hasattr(table, 'search'):
        rows = table.search().limit(10000).to_list()

    records: list[ChunkRecord] = []
    for row in rows:
        content = (row.get('text') or '').strip()
        if not content:
            continue
        meta = row.get('metadata') or {}
        if not isinstance(meta, dict):
            meta = {}
        records.append(ChunkRecord(
            content=content,
            source=meta.get('source') or '（条目未标注来源）',
            section=meta.get('section') or '',
            character_id=str(meta.get('character_id') or 'global'),
            doc_id=str(meta.get('doc_id') or ''),
            chunk_id=str(meta.get('chunk_id') or row.get('id') or ''),
        ))
    return records


def get_bm25_index(
    db,
    table_name: str = TABLE_NAME,
    allowed_scopes: tuple[str, ...] | None = None,
    published_versions: dict[str, int] | None = None,
) -> BM25Index | None:
    """从 LanceDB 表构建并缓存 BM25 索引（支持按作用域隔离子索引）；无 open_table 时返回 None。"""
    if db is None or not hasattr(db, 'open_table'):
        return None
    try:
        table = db.open_table(table_name)
        if hasattr(table, 'checkout_latest'):
            table.checkout_latest()
        row_count = table.count_rows()
        version = getattr(table, 'version', None)
        if callable(version):
            version = version()
        scope_key = tuple(sorted(set(str(s) for s in allowed_scopes))) if allowed_scopes else ('__all__',)
        publication_key = tuple(sorted(published_versions.items())) if published_versions is not None else None
        cache_key = (str(getattr(db, 'uri', id(db))), table_name, row_count, version, scope_key, publication_key)
        with _INDEX_CACHE_LOCK:
            cached = _INDEX_CACHE.get(cache_key)
            if cached is not None:
                return cached
        records = _extract_records_from_table(table)
        if published_versions is not None:
            from web.documents.utils.publication import document_is_visible
            records = [r for r in records if document_is_visible(r.doc_id, published_versions)]
        if allowed_scopes is not None:
            allowed_set = set(scope_key)
            records = [r for r in records if r.character_id in allowed_set]
        index = BM25Index(records)
        with _INDEX_CACHE_LOCK:
            # 表更新或当前作用域旧版本清理
            stale_keys = [
                key for key in _INDEX_CACHE
                if key[:2] == cache_key[:2] and key[4] == scope_key and key != cache_key
            ]
            for stale in stale_keys:
                _INDEX_CACHE.pop(stale, None)
            _INDEX_CACHE[cache_key] = index
        return index
    except Exception:
        return None


def clear_bm25_cache():
    with _INDEX_CACHE_LOCK:
        _INDEX_CACHE.clear()


def get_cached_knowledge_stores(
    storage_dir,
    table_name: str,
    connect_fn,
    embeddings_cls,
    vector_store_cls,
):
    """线程安全地缓存 LanceDB 连接与向量库包装对象，并在测试 mock 替换依赖时自动区分缓存键。"""
    cache_key = (
        str(storage_dir),
        table_name,
        id(connect_fn),
        id(embeddings_cls),
        id(vector_store_cls),
    )
    with _STORE_CACHE_LOCK:
        cached = _STORE_CACHE.get(cache_key)
        if cached is not None:
            table = getattr(cached[1], '_table', None)
            if table is not None and hasattr(table, 'checkout_latest'):
                table.checkout_latest()
            return cached

    db = connect_fn(str(storage_dir))
    embeddings = embeddings_cls()
    vector_db = vector_store_cls(
        connection=db,
        embedding=embeddings,
        table_name=table_name,
    )
    with _STORE_CACHE_LOCK:
        _STORE_CACHE[cache_key] = (db, vector_db)
    return db, vector_db


def clear_retrieval_caches():
    clear_bm25_cache()
    with _HOT_VECTOR_CACHE_LOCK:
        _HOT_VECTOR_CACHE.clear()
    with _STORE_CACHE_LOCK:
        _STORE_CACHE.clear()


class HotVectorTable:
    """将中小规模 LanceDB 分片向量矩阵与元数据常驻内存，用精确平方 L2 点积替代每轮扫盘检索。"""

    def __init__(self, records: tuple[ChunkRecord, ...], vectors: np.ndarray):
        self.records = records
        self.vectors = vectors
        self.norms_sq = np.sum(vectors * vectors, axis=1) if len(records) and vectors.ndim == 2 else np.empty((0,), dtype=np.float32)

    def search(
        self,
        query_vec,
        fetch_k: int,
        scopes_set: set[str] | None,
        published_versions=None,
    ) -> list[tuple[Document, float]]:
        if not self.records or self.vectors.size == 0:
            return []
        from web.documents.utils.publication import document_is_visible
        idxs = [
            i for i, rec in enumerate(self.records)
            if (not scopes_set or rec.character_id in scopes_set)
            and document_is_visible(rec.doc_id, published_versions)
        ]
        if not idxs:
            return []
        q = np.asarray(query_vec, dtype=np.float32)
        if self.vectors.shape[1] != q.shape[0]:
            return []
        idx_arr = np.asarray(idxs, dtype=np.int64)
        sub_vecs = self.vectors[idx_arr]
        sub_norms = self.norms_sq[idx_arr]
        q_norm_sq = float(np.dot(q, q))
        dists = np.maximum(0.0, sub_norms + q_norm_sq - 2.0 * (sub_vecs @ q))
        top_n = min(max(1, fetch_k), len(idxs))
        if len(idxs) > top_n:
            part = np.argpartition(dists, top_n - 1)[:top_n]
            order = part[np.argsort(dists[part])]
        else:
            order = np.argsort(dists)
        out: list[tuple[Document, float]] = []
        for pos in order:
            rec = self.records[int(idx_arr[pos])]
            out.append((
                Document(
                    page_content=rec.content,
                    metadata={
                        'source': rec.source,
                        'section': rec.section,
                        'character_id': rec.character_id,
                        'doc_id': rec.doc_id,
                        'chunk_id': rec.chunk_id,
                        'scenario_id': rec.scenario_id,
                    },
                ),
                float(dists[pos]),
            ))
        return out


def _get_hot_vector_table(vector_db) -> HotVectorTable | None:
    """获取或构建当前 LanceDB 表对应的内存热索引（表行超限或 mock 对象时自动回退 None）。"""
    from web.documents.utils.scenarios import infer_chunk_scenario

    table = getattr(vector_db, '_table', None)
    if table is None and hasattr(vector_db, 'get_table'):
        try:
            table = vector_db.get_table()
        except Exception:
            table = None
    if table is None or not hasattr(table, 'to_arrow') or not hasattr(table, 'count_rows'):
        return None
    try:
        if hasattr(table, 'checkout_latest'):
            table.checkout_latest()
        row_count = table.count_rows()
        if not isinstance(row_count, int) or row_count > _HOT_VECTOR_MAX_ROWS:
            return None
        version = getattr(table, 'version', None)
        if callable(version):
            version = version()
        conn = getattr(vector_db, '_connection', None)
        tbl_name = str(getattr(vector_db, '_table_name', '') or TABLE_NAME)
        uri = str(getattr(conn, 'uri', '') or id(table))
        cache_key = (uri, tbl_name, row_count, version)
        with _HOT_VECTOR_CACHE_LOCK:
            cached = _HOT_VECTOR_CACHE.get(cache_key)
            if cached is not None:
                return cached
        arrow_tbl = table.to_arrow()
        cols = set(arrow_tbl.column_names)
        if 'vector' not in cols:
            return None
        select_cols = [c for c in ('id', 'text', 'metadata', 'vector') if c in cols]
        rows = arrow_tbl.select(select_cols).to_pylist()
        records: list[ChunkRecord] = []
        vecs: list = []
        for row in rows:
            content = (row.get('text') or '').strip()
            vec = row.get('vector')
            if not content or vec is None:
                continue
            meta = row.get('metadata') or {}
            if not isinstance(meta, dict):
                meta = {}
            src = meta.get('source') or '（条目未标注来源）'
            sec = meta.get('section') or ''
            records.append(ChunkRecord(
                content=content,
                source=src,
                section=sec,
                character_id=str(meta.get('character_id') or 'global'),
                doc_id=str(meta.get('doc_id') or ''),
                chunk_id=str(meta.get('chunk_id') or row.get('id') or ''),
                scenario_id=str(meta.get('scenario_id') or '') or infer_chunk_scenario(src, sec, content),
            ))
            vecs.append(vec)
        vec_mat = np.asarray(vecs, dtype=np.float32) if vecs else np.empty((0, 0), dtype=np.float32)
        hot = HotVectorTable(tuple(records), vec_mat)
        with _HOT_VECTOR_CACHE_LOCK:
            stale = [k for k in _HOT_VECTOR_CACHE if k[:2] == cache_key[:2] and k != cache_key]
            for s in stale:
                _HOT_VECTOR_CACHE.pop(s, None)
            _HOT_VECTOR_CACHE[cache_key] = hot
        return hot
    except Exception:
        return None


def _count_ascii_identifier_matches(matched_tokens: list[str] | set[str]) -> int:
    return sum(1 for tok in matched_tokens if any(ch.isascii() and ch.isalnum() for ch in tok) and len(tok) >= 2)


def _extract_ascii_query_groups(query: str) -> list[set[str]]:
    """提取查询中的英文/数字标识符词族，避免多个非停用技术词完全未命中时仍强行召回。"""
    lowered = (query or '').lower()
    groups: list[set[str]] = []
    for match in _ASCII_TOKEN_RE.finditer(lowered):
        tok = match.group(0).strip('._:/-')
        if not tok or tok in _ASCII_STOPWORDS or len(tok) < 2:
            continue
        grp = {tok}
        parts = [p for p in re.split(r'[._:/-]+', tok) if len(p) >= 2 and p not in _ASCII_STOPWORDS]
        if len(parts) > 1:
            grp.update(parts)
        groups.append(grp)
    return groups


def _count_matched_concept_clusters(query: str, matched_tokens: list[str] | set[str]) -> tuple[int, float]:
    """统计查询中被命中的独立概念簇数量与概念覆盖率，防止连续专名二元切片重叠虚高得分。"""
    matched_set = set(matched_tokens)
    lowered = (query or '').lower()
    clusters = 0
    total_units = 0

    for grp in _extract_ascii_query_groups(query):
        total_units += 1
        if grp & matched_set:
            clusters += 1

    cleaned_cjk = _CJK_STOP_RE.sub(' ', lowered)
    for run_match in _CJK_RUN_RE.finditer(cleaned_cjk):
        run = run_match.group(0)
        if len(run) == 1:
            total_units += 1
            if run in matched_set:
                clusters += 1
            continue
        spans = []
        for i in range(len(run) - 1):
            if run[i:i + 2] in matched_set:
                spans.append((i, i + 2))
        merged = []
        for start, end in spans:
            if merged and start <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], end))
            else:
                merged.append((start, end))
        clusters += sum(max(1, (end - start) // 3) for start, end in merged)
        total_units += max(1, (len(run) + 1) // 2)

    coverage = clusters / max(total_units, 1)
    return clusters, coverage


def _passes_relevance_gate(
    mode: str,
    distance: float | None,
    bm25_score: float,
    matched_tokens: list[str],
    distance_threshold: float,
    bm25_min_score: float,
    bm25_strong_score: float,
    hybrid_max_distance: float,
    hybrid_exact_ascii_max_distance: float,
    *,
    query: str = '',
    doc_text: str = '',
    borderline_needs_lexical: bool = False,
) -> bool:
    if mode == 'vector':
        return distance is not None and distance <= distance_threshold

    q_ascii_groups = _extract_ascii_query_groups(query) if query else []
    matched_set = set(matched_tokens)
    ascii_hits = _count_ascii_identifier_matches(matched_set)
    clusters, coverage = _count_matched_concept_clusters(query, matched_set) if query else (len(matched_set), 1.0)
    ascii_grp_cov = (sum(1 for g in q_ascii_groups if g & matched_set) / len(q_ascii_groups)) if q_ascii_groups else 1.0

    if mode == 'bm25':
        if bm25_min_score <= 0:
            return bm25_score >= bm25_min_score and len(matched_tokens) >= 1
        has_ascii = ascii_hits >= 1 and bm25_score >= bm25_min_score
        cjk_min = max(bm25_min_score, min(bm25_strong_score, KB_BM25_CJK_MIN_SCORE))
        has_cjk = bm25_score >= cjk_min and (not query or clusters >= 2 or coverage >= 0.6)
        return (has_ascii or has_cjk) and ascii_grp_cov >= 0.5

    # hybrid: 核心语义距离直接放行；边界语义距离（>0.78）需词法复核；其余走关键词 + 距离安全上限
    strong_single_brand_cjk = (
        len(q_ascii_groups) == 1
        and clusters >= 3
        and bm25_score >= max(bm25_strong_score, 5.5)
    )
    if distance is not None and distance <= distance_threshold:
        if query and q_ascii_groups and distance > 0.65 and doc_text and not strong_single_brand_cjk:
            doc_tokens = set(tokenize_mixed(doc_text))
            doc_ascii_cov = sum(1 for g in q_ascii_groups if g & doc_tokens) / len(q_ascii_groups)
            if doc_ascii_cov < 0.6:
                return False
        if borderline_needs_lexical and distance > min(0.78, distance_threshold - 0.05):
            if bm25_score < bm25_min_score:
                return False
            if query and ascii_hits == 0 and clusters < 2 and coverage < 0.6:
                return False
        return True

    if bm25_score >= bm25_min_score:
        max_dist = hybrid_exact_ascii_max_distance if ascii_hits >= 2 else hybrid_max_distance
        if bm25_min_score <= 0:
            return len(matched_tokens) >= 1 and (distance is None or distance <= max_dist)
        has_ascii = ascii_hits >= 1 and (len(q_ascii_groups) <= 1 or ascii_grp_cov >= 0.5)
        cjk_min = max(bm25_min_score, min(bm25_strong_score, KB_BM25_CJK_MIN_SCORE))
        cjk_strong = bm25_score >= bm25_strong_score or (
            bm25_score >= cjk_min and distance is not None and distance <= 1.05
        )
        has_cjk = (
            cjk_strong
            and (not query or clusters >= 2 or coverage >= 0.6)
            and (ascii_grp_cov >= 0.5 or strong_single_brand_cjk)
        )
        if not (has_ascii or has_cjk):
            return False
        if distance is not None:
            return distance <= max_dist
        return bm25_score >= bm25_strong_score * 1.5 and (ascii_hits >= 2 or clusters >= 3)
    return False


def _sql_quote(value: str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def _search_vector_candidates(
    vector_db,
    query: str,
    fetch_k: int,
    scopes_set: set[str] | None,
    published_versions=None,
    *,
    query_vec=None,
    hot_table: HotVectorTable | None = None,
):
    from web.documents.utils.publication import document_is_visible
    if hot_table is not None and query_vec is not None:
        return hot_table.search(query_vec, fetch_k, scopes_set, published_versions)
    if (scopes_set or published_versions is not None) and hasattr(vector_db, '_embedding'):
        table = getattr(vector_db, '_table', None)
        if table is None and hasattr(vector_db, 'get_table'):
            try:
                table = vector_db.get_table()
            except Exception:
                table = None
        if table is not None and hasattr(table, 'search'):
            try:
                schema_field = table.schema.field('metadata')
                has_char_field = any(child.name == 'character_id' for child in getattr(schema_field, 'type', []))
            except Exception:
                has_char_field = False
            if has_char_field:
                try:
                    vec = query_vec if query_vec is not None else vector_db._embedding.embed_query(query)
                    clauses = []
                    if scopes_set:
                        in_list = ', '.join(_sql_quote(s) for s in sorted(scopes_set))
                        clauses.append(f'metadata.character_id IN ({in_list})')
                    if published_versions is not None:
                        ids = ', '.join(_sql_quote(s) for s in published_versions)
                        allowed = ['metadata.doc_id LIKE \'builtin:%\'', 'metadata.doc_id LIKE \'file:%\'',
                                   "metadata.doc_id = ''", 'metadata.doc_id IS NULL']
                        if ids:
                            allowed.append(f'metadata.doc_id IN ({ids})')
                        clauses.append('(' + ' OR '.join(allowed) + ')')
                    rows = table.search(vec).where(' AND '.join(clauses)).limit(fetch_k).to_list()
                    return [
                        (
                            Document(
                                page_content=row.get('text') or '',
                                metadata={**(row.get('metadata') or {}), 'chunk_id': row.get('id') or ''},
                            ),
                            row.get('_distance'),
                        )
                        for row in rows if document_is_visible((row.get('metadata') or {}).get('doc_id'), published_versions)
                    ]
                except Exception:
                    pass

    raw_k = max(fetch_k * 3, 36) if scopes_set or published_versions is not None else fetch_k
    results = vector_db.similarity_search_with_score(query, k=raw_k)
    if not scopes_set and published_versions is None:
        return results
    filtered = []
    for doc, score in results:
        meta = getattr(doc, 'metadata', None) or {}
        char_id = str(meta.get('character_id') or 'global')
        if (not scopes_set or char_id in scopes_set) and document_is_visible(meta.get('doc_id'), published_versions):
            filtered.append((doc, score))
    return filtered[:fetch_k]


def hybrid_retrieve(
    query: str,
    vector_db,
    db=None,
    k: int = 3,
    mode: str = 'hybrid',
    bm25_index: BM25Index | None = None,
    allowed_scopes: tuple[str, ...] | list[str] | None = None,
    distance_threshold: float | None = None,
    bm25_min_score: float | None = None,
    bm25_strong_score: float | None = None,
    hybrid_max_distance: float | None = None,
    hybrid_exact_ascii_max_distance: float | None = None,
    published_versions: dict[str, int] | None = None,
    preferred_scope: str | None = None,
) -> list[dict]:
    """执行向量检索、BM25 关键词检索并做 RRF 融合，返回过滤后的命中片段列表（支持按角色隔离）。"""
    dist_th = KB_DISTANCE_THRESHOLD if distance_threshold is None else distance_threshold
    bm25_min = KB_BM25_MIN_SCORE if bm25_min_score is None else bm25_min_score
    bm25_strong = KB_BM25_STRONG_SCORE if bm25_strong_score is None else bm25_strong_score
    hyb_max_dist = KB_HYBRID_MAX_DISTANCE if hybrid_max_distance is None else hybrid_max_distance
    hyb_exact_ascii_max_dist = (
        KB_HYBRID_EXACT_ASCII_MAX_DISTANCE
        if hybrid_exact_ascii_max_distance is None
        else hybrid_exact_ascii_max_distance
    )
    scopes_set = {str(s) for s in allowed_scopes if str(s)} if allowed_scopes else None

    fetch_k = max(k * 4, 12)
    vec_fetch_k = max(fetch_k, 24) if mode == 'hybrid' else fetch_k
    candidates: dict[tuple[str, str, str, str, str], dict] = {}

    if mode in ('hybrid', 'vector') and vector_db is not None:
        hot_table = _get_hot_vector_table(vector_db)
        shared_query_vec = None
        if hasattr(vector_db, '_embedding') and hasattr(vector_db._embedding, 'embed_query'):
            if hot_table is not None or (
                preferred_scope is not None and scopes_set and str(preferred_scope) in scopes_set
            ):
                shared_query_vec = vector_db._embedding.embed_query(query)
        vec_results = _search_vector_candidates(
            vector_db, query, vec_fetch_k, scopes_set, published_versions,
            query_vec=shared_query_vec, hot_table=hot_table,
        )
        if preferred_scope is not None and scopes_set and str(preferred_scope) in scopes_set:
            # 各自召回，防止全局资料占满候选集后角色资料根本没进入优先级排序；复用同次向量与热索引。
            vec_results += _search_vector_candidates(
                vector_db, query, vec_fetch_k, {str(preferred_scope)}, published_versions,
                query_vec=shared_query_vec, hot_table=hot_table,
            )
        for rank, (doc, score) in enumerate(vec_results, start=1):
            if score is None:
                continue
            meta = getattr(doc, 'metadata', None) or {}
            source = meta.get('source') or '（条目未标注来源）'
            section = meta.get('section') or ''
            character_id = str(meta.get('character_id') or 'global')
            content = doc.page_content
            key = (str(meta.get('doc_id') or ''), character_id, source, section, content)
            entry = candidates.setdefault(key, {
                'source': source,
                'section': section,
                'character_id': character_id,
                'doc_id': str(meta.get('doc_id') or ''),
                'chunk_id': str(meta.get('chunk_id') or getattr(doc, 'id', '') or ''),
                'content': content,
                'distance': None,
                'bm25_score': 0.0,
                'matched_tokens': [],
                'vec_rank': None,
                'bm25_rank': None,
            })
            dist_val = float(score)
            if entry['distance'] is None or dist_val < entry['distance']:
                entry['distance'] = dist_val
                entry['vec_rank'] = rank

    idx = None
    if mode in ('hybrid', 'bm25'):
        idx = (
            bm25_index
            if bm25_index is not None
            else get_bm25_index(
                db,
                allowed_scopes=tuple(sorted(scopes_set)) if scopes_set else None,
                published_versions=published_versions,
            )
        )
        if idx is not None:
            if published_versions is not None and bm25_index is not None:
                from web.documents.utils.publication import document_is_visible
                idx = BM25Index([r for r in idx.records if document_is_visible(r.doc_id, published_versions)])
            bm25_fetch = fetch_k * 3 if (bm25_index is not None and scopes_set) else fetch_k
            bm25_results = idx.search(query, k=bm25_fetch)
            if preferred_scope is not None:
                if bm25_index is None:
                    preferred_index = get_bm25_index(
                        db,
                        allowed_scopes=(str(preferred_scope),),
                        published_versions=published_versions,
                    )
                else:
                    preferred_index = BM25Index([r for r in idx.records if r.character_id == str(preferred_scope)])
                if preferred_index is not None:
                    bm25_results = preferred_index.search(query, k=fetch_k) + bm25_results
            scoped_rank = 0
            for rec, bm25_val, matched in bm25_results:
                if scopes_set and rec.character_id not in scopes_set:
                    continue
                scoped_rank += 1
                key = (rec.doc_id, rec.character_id, rec.source, rec.section, rec.content)
                entry = candidates.setdefault(key, {
                    'source': rec.source,
                    'section': rec.section,
                    'character_id': rec.character_id,
                    'doc_id': rec.doc_id,
                    'chunk_id': rec.chunk_id,
                    'content': rec.content,
                    'distance': None,
                    'bm25_score': 0.0,
                    'matched_tokens': [],
                    'vec_rank': None,
                    'bm25_rank': None,
                })
                entry['bm25_score'] = bm25_val
                entry['matched_tokens'] = matched
                entry['bm25_rank'] = scoped_rank
                if scoped_rank >= fetch_k:
                    break

    borderline_needs_lexical = bool(idx is not None and idx.n_docs >= 5 and bm25_min > 0)
    passed: list[dict] = []
    for entry in candidates.values():
        if not _passes_relevance_gate(
            mode=mode,
            distance=entry['distance'],
            bm25_score=entry['bm25_score'],
            matched_tokens=entry['matched_tokens'],
            distance_threshold=dist_th,
            bm25_min_score=bm25_min,
            bm25_strong_score=bm25_strong,
            hybrid_max_distance=hyb_max_dist,
            hybrid_exact_ascii_max_distance=hyb_exact_ascii_max_dist,
            query=query,
            doc_text=f"{entry.get('section', '')}\n{entry.get('content', '')}",
            borderline_needs_lexical=borderline_needs_lexical,
        ):
            continue

        rrf_score = 0.0
        if entry['vec_rank'] is not None:
            rrf_score += KB_VEC_WEIGHT / (KB_RRF_K + entry['vec_rank'])
        if entry['bm25_rank'] is not None:
            rrf_score += KB_BM25_WEIGHT / (KB_RRF_K + entry['bm25_rank'])

        has_vec = entry['vec_rank'] is not None and entry['distance'] is not None and entry['distance'] <= dist_th
        has_bm25 = entry['bm25_rank'] is not None and entry['bm25_score'] >= bm25_min
        if has_vec and has_bm25:
            match_type = 'both'
        elif has_bm25:
            match_type = 'bm25'
        else:
            match_type = 'vector'

        passed.append({
            'source': entry['source'],
            'section': entry['section'],
            'character_id': entry.get('character_id', 'global'),
            'doc_id': entry.get('doc_id', ''),
            'chunk_id': entry.get('chunk_id', ''),
            'version': (published_versions or {}).get(entry.get('doc_id', '')),
            'distance': round(entry['distance'], 4) if entry['distance'] is not None else None,
            'bm25_score': round(entry['bm25_score'], 4),
            'rrf_score': round(rrf_score, 6),
            'match_type': match_type,
            'content': entry['content'],
        })

    if mode == 'vector':
        passed.sort(key=lambda item: (item['distance'] if item['distance'] is not None else 999.0))
    elif mode == 'bm25':
        passed.sort(key=lambda item: -item['bm25_score'])
    else:
        passed.sort(
            key=lambda item: (
                -item['rrf_score'],
                item['distance'] if item['distance'] is not None else 999.0,
            )
        )

    if preferred_scope is not None:
        # 仅已通过相关性门槛的候选参与；稳定排序保留各作用域内原RRF次序。
        passed.sort(key=lambda item: item['character_id'] != str(preferred_scope))
    results = passed[:k]
    for i, item in enumerate(results, start=1):
        item['index'] = i
    return results


_NON_CASUAL_STYLE_SECTION_RE = re.compile(
    r'无法战斗|重回战斗|回复生命|迷宫普攻|受击|轻伤|重伤|倒下|战斗胜利|发现敌方目标|'
    r'开启.*战利品|解谜成功|角色晋阶|角色满级|行迹激活|星魂激活|队伍编成|返回城镇|'
    r'终结技|战技|普攻|秘技|忆灵技'
)
_CASUAL_GREETING_QUERY_RE = re.compile(r'你好|您好|嗨|哈喽|早安?|早上好|午安|晚安|在吗|在不在|初遇|见面|打招呼|最近好吗|好久没聊|好久不见|你在干嘛')
_CASUAL_GREETING_TARGET_RE = re.compile(r'初次见面|重逢|问候|打招呼|道别|日常|闲谈|你好|嗨|早安')
_STYLE_DOC_PRIORITY_RE = re.compile(r'示例|日常聊天|对话|口吻|语录')


def retrieve_character_style_examples(
    query: str,
    vector_db,
    db=None,
    *,
    character_id,
    published_versions: dict[str, int] | None = None,
    k: int = 2,
    max_distance: float = 1.25,
    scenario_id: str | None = None,
    prev_assistant_text: str = '',
    turn_id: str | None = None,
    allow_llm_classifier: bool | None = None,
    scenario_out: dict | None = None,
) -> list[dict]:
    """日常闲聊情景门控风格检索：先识别标准情景并锁定同情景示例池，再做洁净语义精排（无命中时安全兜底）。"""
    from web.documents.utils.scenarios import consume_scenario_classification, infer_chunk_scenario

    clean_query = (query or '').strip()
    if not clean_query or character_id is None or vector_db is None:
        return []
    cid = str(character_id).strip()
    if not cid:
        return []

    hot_table = _get_hot_vector_table(vector_db)
    embedder = getattr(vector_db, '_embedding', None)
    query_vec = None
    if hot_table is not None and embedder is not None and hasattr(embedder, 'embed_query'):
        query_vec = embedder.embed_query(clean_query)

    if scenario_id is not None:
        active_scenario = str(scenario_id or 'general_lore')
        if scenario_out is not None:
            scenario_out.update({'scenario_id': active_scenario, 'classifier_source': 'explicit', 'classifier_ms': 0.0})
    else:
        pred = consume_scenario_classification(
            turn_id,
            clean_query,
            prev_assistant_text=prev_assistant_text,
            allow_llm=allow_llm_classifier,
            query_vec=query_vec,
            embedder=embedder,
        )
        active_scenario = pred.scenario_id
        if scenario_out is not None:
            scenario_out.update({
                'scenario_id': active_scenario,
                'classifier_source': pred.source,
                'classifier_ms': pred.latency_ms,
            })

    # 热索引模式下扫描全角色候选，避免短切片池挤爆固定 Top24 窗口而淘汰长示例切片
    fetch_k = max(len(hot_table.records), 64) if hot_table is not None else max(k * 20, 60)
    raw = _search_vector_candidates(
        vector_db,
        clean_query,
        fetch_k,
        {cid},
        published_versions,
        query_vec=query_vec,
        hot_table=hot_table,
    )
    is_greeting_query = bool(_CASUAL_GREETING_QUERY_RE.search(clean_query))
    query_tokens = list(dict.fromkeys(tok for tok in tokenize_mixed(clean_query) if len(tok) >= 2))

    scored_candidates: list[tuple[float, float, dict]] = []
    seen_contents: set[str] = set()
    for doc, score in raw:
        if score is None or float(score) > max_distance:
            continue
        content = (getattr(doc, 'page_content', '') or '').strip()
        if not content or content in seen_contents:
            continue
        meta = getattr(doc, 'metadata', None) or {}
        source = str(meta.get('source') or '角色专属档案')
        section = str(meta.get('section') or '')
        if _NON_CASUAL_STYLE_SECTION_RE.search(section):
            continue
        seen_contents.add(content)

        chunk_sid = str(meta.get('scenario_id') or '') or infer_chunk_scenario(source, section, content)
        raw_dist = float(score)
        effective_rank = raw_dist
        if _STYLE_DOC_PRIORITY_RE.search(source) or _STYLE_DOC_PRIORITY_RE.search(section):
            effective_rank -= 0.04
        if (active_scenario == 'greeting_reunion' or is_greeting_query) and _CASUAL_GREETING_TARGET_RE.search(f'{section}\n{content}'):
            effective_rank -= 0.05
        if query_tokens:
            doc_tok_set = set(tokenize_mixed(f'{section}\n{content}'))
            hits = sum(1 for tok in query_tokens if tok in doc_tok_set)
            # 克制实词微调：仅辅助打破近距平局，绝不凭虚词/重叠词掀翻语义距离排序
            effective_rank -= min(0.05, hits * 0.025)

        scored_candidates.append((
            effective_rank,
            raw_dist,
            {
                'source': source,
                'section': section,
                'character_id': str(meta.get('character_id') or cid),
                'scenario_id': chunk_sid,
                'content': content,
                'distance': round(raw_dist, 4),
            },
        ))

    scored_candidates.sort(key=lambda item: (item[0], item[1]))
    fallback_pool = [item[2] for item in scored_candidates]
    if active_scenario and active_scenario != 'general_lore':
        scenario_pool = [item for item in fallback_pool if item['scenario_id'] == active_scenario]
        scenario_cap = min(float(max_distance), 0.72)
        if scenario_pool and scenario_pool[0]['distance'] <= scenario_cap:
            return scenario_pool[:k]
    return fallback_pool[:k]
