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


def published_document_versions():
    from web.models.knowledge import KnowledgeDocument
    return {str(pk): version for pk, version in KnowledgeDocument.objects.filter(
        is_active=True, status='indexed',
    ).values_list('pk', 'version')}


def document_is_visible(doc_id, versions):
    # 内置/兼容文档不由KnowledgeDocument表管理；上传资料必须命中激活快照。
    doc_id = str(doc_id or '')
    return versions is None or not doc_id.isdecimal() or doc_id in versions
