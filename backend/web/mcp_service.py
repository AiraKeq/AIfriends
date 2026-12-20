"""只读 MCP 服务边界：只向外部 Agent 暴露官方演示角色的公开知识库。"""
from __future__ import annotations

import logging
from pathlib import Path

import lancedb
from django.conf import settings
from django.utils.timezone import localtime, now
from langchain_community.vectorstores import LanceDB

from web.documents.utils.custom_embeddings import CustomEmbeddings
from web.documents.utils.publication import published_document_versions
from web.documents.utils.retriever import (
    TABLE_NAME,
    get_cached_knowledge_stores,
    hybrid_retrieve,
)
from web.models.character import Character

logger = logging.getLogger(__name__)

DOCS_DIR = Path(settings.BASE_DIR) / 'web' / 'documents'
MCP_SCOPE_NOTE = (
    '仅检索官方演示角色（is_demo=True）的专属知识库；'
    '用户私有资料、全局资料与写操作均不在本服务边界内。'
)


def get_current_time_text() -> str:
    """返回与站内 get_time 工具一致的本地时间字符串。"""
    return localtime(now()).strftime('%Y-%m-%d %H:%M:%S')


def list_demo_characters() -> list[dict]:
    """列出可被 MCP 查询的官方演示角色，只返回公开字段。"""
    return [
        {
            'id': character.id,
            'name': character.name,
            'summary': character.demo_summary,
        }
        for character in Character.objects.filter(is_demo=True).order_by('id')
    ]


def _retrieve_demo_passages(query: str, character: Character, top_k: int) -> list[dict]:
    """复用站内混合检索链路，但把作用域硬限制为该官方演示角色自身。"""
    db, vector_db = get_cached_knowledge_stores(
        DOCS_DIR / 'lancedb_storage',
        TABLE_NAME,
        lancedb.connect,
        CustomEmbeddings,
        LanceDB,
    )
    published_versions = published_document_versions()
    return hybrid_retrieve(
        query,
        vector_db=vector_db,
        db=db,
        published_versions=published_versions,
        k=top_k,
        allowed_scopes=(str(character.id),),
    )


def _public_passage(passage: dict) -> dict:
    """只保留可展示给外部客户端的来源与正文信息，不泄漏内部排序信号。"""
    return {
        'index': passage.get('index'),
        'source': passage.get('source') or '',
        'section': passage.get('section') or '',
        'version': passage.get('version'),
        'content': passage.get('content') or '',
    }


def search_demo_knowledge(query: str, character_id: int, top_k: int = 3) -> dict:
    """只读检索官方演示角色的公开知识库。

    非 is_demo 角色（包括用户自己创建的角色）在检索前直接返回 not_found，
    不会把其 ID 或私有资料暴露给调用方。
    """
    normalized = str(query or '').strip()
    if not normalized:
        return {
            'status': 'error',
            'message': 'query 不能为空',
            'passages': [],
            'note': MCP_SCOPE_NOTE,
        }
    if not isinstance(top_k, int) or not 1 <= top_k <= 5:
        return {
            'status': 'error',
            'message': 'top_k 必须是 1 到 5 之间',
            'passages': [],
            'note': MCP_SCOPE_NOTE,
        }

    character = Character.objects.filter(pk=character_id, is_demo=True).first()
    if character is None:
        return {
            'status': 'not_found',
            'message': '未找到官方演示角色；请先调用 list_demo_characters 获取可用 character_id。',
            'passages': [],
            'note': MCP_SCOPE_NOTE,
        }

    try:
        passages = _retrieve_demo_passages(normalized, character, top_k)
    except Exception:
        logger.exception('MCP demo knowledge retrieval failed; character_id=%s', character.id)
        return {
            'status': 'error',
            'message': '知识库检索暂不可用，请稍后重试。',
            'character': {'id': character.id, 'name': character.name},
            'query': normalized,
            'passages': [],
            'note': MCP_SCOPE_NOTE,
        }

    return {
        'status': 'hit' if passages else 'no_match',
        'retrieval_mode': 'hybrid_bm25_vector_rrf',
        'scope': 'official_demo',
        'character': {'id': character.id, 'name': character.name},
        'query': normalized,
        'passages': [_public_passage(passage) for passage in passages],
        'note': MCP_SCOPE_NOTE,
    }
