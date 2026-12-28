"""单进程知识发布串行化、重启孤儿任务修复与关系库可见版本快照。"""
from datetime import timedelta
from functools import wraps
from threading import RLock

from django.db.utils import OperationalError, ProgrammingError
from django.utils.timezone import now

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


def reconcile_stale_pending_documents(
    *,
    max_age_seconds: int = 0,
    reason: str = '服务重启或异常中断导致后台索引未完成，请删除后重新上传',
) -> int:
    """将因服务重启或线程异常残留的 pending 文档收口为 failed，防止界面永久轮询并解锁后续操作。"""
    from web.models.knowledge import KnowledgeDocument

    try:
        qs = KnowledgeDocument.objects.filter(status='pending')
        if max_age_seconds > 0:
            cutoff = now() - timedelta(seconds=int(max_age_seconds))
            qs = qs.filter(update_time__lt=cutoff)
            if not qs.exists():
                return 0
        return qs.update(
            status='failed',
            is_active=False,
            error_message=str(reason)[:500],
            update_time=now(),
        )
    except (OperationalError, ProgrammingError):
        return 0
