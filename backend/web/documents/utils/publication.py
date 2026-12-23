"""单进程知识发布串行化与关系库中的可见版本快照。"""
from functools import wraps
from threading import RLock

KNOWLEDGE_WRITE_LOCK = RLock()


def serialize_knowledge_write(function):
    @wraps(function)
    def wrapped(*args, **kwargs):
        with KNOWLEDGE_WRITE_LOCK:
            return function(*args, **kwargs)
    return wrapped


def published_knowledge_snapshot() -> tuple[dict[str, int], frozenset[str]]:
    """一次查询返回当前激活文档版本映射及拥有专属激活文档的角色 ID 集合。"""
    from web.models.knowledge import KnowledgeDocument
    versions: dict[str, int] = {}
    char_ids: set[str] = set()
    for pk, version, cid in KnowledgeDocument.objects.filter(
        is_active=True, status='indexed',
    ).values_list('pk', 'version', 'character_id'):
        versions[str(pk)] = version
        if cid is not None:
            char_ids.add(str(cid))
    return versions, frozenset(char_ids)


def published_document_versions():
    return published_knowledge_snapshot()[0]


def has_character_documents(character_id) -> bool:
    if character_id is None:
        return False
    _, char_ids = published_knowledge_snapshot()
    return str(character_id) in char_ids


def document_is_visible(doc_id, versions):
    # 内置/兼容文档不由KnowledgeDocument表管理；上传资料必须命中激活快照。
    doc_id = str(doc_id or '')
    return versions is None or not doc_id.isdecimal() or doc_id in versions
