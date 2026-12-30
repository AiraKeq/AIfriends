import json
import os
import threading
import unicodedata
from pathlib import Path

from django.conf import settings
from django.http import FileResponse
from django.db import connections, transaction
from django.db.models import Avg, Count, Max, Q, Sum
from django.utils.timezone import localtime, now
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from pypdf import PdfReader

from web.documents.utils.insert_documents import (
    _read_text_file,
    delete_document_chunks,
    upsert_document_chunks,
)
from web.models.character import Character
from web.models.knowledge import ChatTraceLog, KnowledgeDocument, KnowledgePublishLog
from web.models.user import UserProfile
from web.redis_queue import enqueue_kb_index_task
from web.views.utils.photo import remove_old_photo
from web.documents.utils.publication import (
    KNOWLEDGE_WRITE_LOCK,
    reconcile_stale_pending_documents,
    serialize_knowledge_write,
)

_UPLOAD_STAGING_LOCK = threading.Lock()

ALLOWED_KNOWLEDGE_EXTS = {'.md', '.markdown', '.txt', '.pdf'}
MAX_KNOWLEDGE_FILE_BYTES = 20 * 1024 * 1024
VALID_SCOPES = {'exclusive', 'hybrid_global', 'global_only'}


def _safe_upload_name(raw_name: str) -> str:
    """去掉路径片段并拒绝编码后的目录穿越，避免异常文件名进入版本组与追踪记录。"""
    name = unicodedata.normalize('NFKC', str(raw_name or '')).replace('\\', '/').strip()
    name = Path(name).name.strip()
    if not name or name in ('.', '..'):
        return ''
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in name):
        return ''
    if '%2f' in name.casefold() or '%5c' in name.casefold():
        return ''
    return name[:200]


def _upload_content_is_plausible(uploaded_file, ext: str) -> bool:
    """轻量魔数/二进制检查：PDF 必须带 PDF 头，文本格式不能是含 NUL 的二进制。"""
    uploaded_file.seek(0)
    head = uploaded_file.read(2048)
    uploaded_file.seek(0)
    if ext == '.pdf':
        return b'%PDF-' in head
    if ext in {'.md', '.markdown', '.txt'}:
        return b'\x00' not in head
    return False


def _clean_archived_vectors(documents):
    warnings = []
    for document in documents:
        try:
            delete_document_chunks(str(document.pk))
        except Exception:
            warning = f'v{document.version}旧索引待清理（已从查询范围排除）'
            KnowledgeDocument.objects.filter(pk=document.pk).update(error_message=warning)
            warnings.append(warning)
        else:
            KnowledgeDocument.objects.filter(pk=document.pk).update(error_message='')
    return warnings


def _activate_version(document, chunk_count, operator, action):
    siblings = KnowledgeDocument.objects.filter(version_group=document.version_group).exclude(pk=document.pk)
    archived = list(siblings.filter(is_active=True))
    with transaction.atomic():
        siblings.update(is_active=False)
        document.is_active = True
        document.chunk_count = chunk_count
        document.status = 'indexed'
        document.error_message = ''
        document.update_time = now()
        document.save(update_fields=['is_active', 'chunk_count', 'status', 'error_message', 'update_time'])
        log = KnowledgePublishLog.objects.create(
            operator=operator, character=document.character, action=action, source_name=document.source_name,
            version=document.version, chunk_count=chunk_count,
            detail=f'{"发布" if action == "upload" else "回滚"} v{document.version}；归档旧版 {", ".join(str(d.version) for d in archived) or "无"}',
        )
    return archived, log


def _serialize_doc(doc: KnowledgeDocument) -> dict:
    return {
        'id': doc.id,
        'title': doc.title,
        'source_name': doc.source_name,
        'file_type': doc.file_type,
        'file_size': doc.file_size,
        'chunk_count': doc.chunk_count,
        'version_group': doc.version_group,
        'version': doc.version,
        'is_active': doc.is_active,
        'status': doc.status,
        'error_message': doc.error_message,
        'character_id': doc.character_id,
        'character_name': doc.character.name if doc.character_id else '全局公共知识库',
        'is_global': doc.character_id is None,
        'owner_username': doc.owner.user.username,
        'update_time': localtime(doc.update_time).strftime('%Y-%m-%d %H:%M'),
    }


def _serialize_publish_log(log: KnowledgePublishLog) -> dict:
    action_labels = {
        'upload': '上传版本',
        'rollback': '回滚启用',
        'delete': '删除文档',
        'rebuild': '全量重建',
    }
    return {
        'id': log.id,
        'action': log.action,
        'action_label': action_labels.get(log.action, log.action),
        'source_name': log.source_name,
        'version': log.version,
        'chunk_count': log.chunk_count,
        'character_name': log.character.name if log.character_id else '全局公共知识库',
        'operator': log.operator.user.username if log.operator_id else '系统脚本',
        'detail': log.detail,
        'create_time': localtime(log.create_time).strftime('%m-%d %H:%M'),
    }


def _list_builtin_docs() -> list[dict]:
    raw_dir = Path(settings.BASE_DIR) / 'web' / 'documents' / 'raw'
    if not raw_dir.exists():
        return []
    items = []
    for path in sorted(list(raw_dir.glob('*.md')) + list(raw_dir.glob('*.txt')) + list(raw_dir.glob('*.pdf'))):
        items.append({
            'source_name': path.name,
            'file_type': path.suffix.lstrip('.').lower(),
            'file_size': path.stat().st_size,
            'scope': '全局内置',
        })
    return items


class KnowledgeDocumentListView(APIView):
    """GET /api/knowledge/documents/?character_id=..."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        reconcile_stale_pending_documents(
            max_age_seconds=1800,
            reason='后台入库超时未完成，请删除后重新上传',
        )
        character_id = request.query_params.get('character_id')
        user_profile = UserProfile.objects.filter(user=request.user).first()
        if user_profile is None:
            return Response({'result': '用户资料不存在'}, status=status.HTTP_400_BAD_REQUEST)

        if character_id:
            if request.user.is_superuser:
                character = Character.objects.filter(pk=character_id).first()
            else:
                character = Character.objects.filter(pk=character_id, author=user_profile).first()
            if character is None:
                return Response({'result': '角色不存在或无权限'}, status=status.HTTP_404_NOT_FOUND)
            docs = (
                KnowledgeDocument.objects.select_related('character', 'owner__user')
                .filter(character=character)
                .order_by('-is_active', '-version', '-id')
            )
            return Response({
                'result': 'success',
                'is_admin': bool(request.user.is_superuser),
                'character': {
                    'id': character.id,
                    'name': character.name,
                    'knowledge_scope': character.knowledge_scope,
                },
                'documents': [_serialize_doc(d) for d in docs],
            })

        if request.user.is_superuser:
            docs_qs = KnowledgeDocument.objects.select_related('character', 'owner__user').all()
            logs_qs = KnowledgePublishLog.objects.select_related('character', 'operator__user').all()[:20]
        else:
            docs_qs = KnowledgeDocument.objects.select_related('character', 'owner__user').filter(
                Q(owner=user_profile) | Q(character__isnull=True)
            )
            logs_qs = KnowledgePublishLog.objects.select_related('character', 'operator__user').filter(
                Q(operator=user_profile) | Q(character__isnull=True)
            )[:20]

        my_chars = (
            Character.objects.filter(author=user_profile)
            .annotate(doc_count=Count('knowledge_documents', filter=Q(knowledge_documents__is_active=True)))
            .order_by('-id')
        )
        return Response({
            'result': 'success',
            'is_admin': bool(request.user.is_superuser),
            'documents': [_serialize_doc(d) for d in docs_qs.order_by('-is_active', '-update_time', '-id')],
            'publish_logs': [_serialize_publish_log(lg) for lg in logs_qs],
            'builtin_documents': _list_builtin_docs(),
            'characters': [
                {
                    'id': c.id,
                    'name': c.name,
                    'knowledge_scope': c.knowledge_scope,
                    'doc_count': c.doc_count,
                }
                for c in my_chars
            ],
        })


@serialize_knowledge_write
def _process_document_index_and_activate(
    doc_id: int,
    user_profile_id: int,
    char_scope: str,
    *,
    raise_on_error: bool = False,
) -> tuple[str, object, int]:
    """统一执行文档切片向量化与版本原子激活（同步直跑和后台线程共用同一串行写通道）。"""
    doc = KnowledgeDocument.objects.filter(pk=doc_id).first()
    user_profile = UserProfile.objects.filter(pk=user_profile_id).first()
    if doc is None or user_profile is None:
        return ('missing', '文档或用户不存在', 404)

    try:
        chunk_count = upsert_document_chunks(
            file_path=Path(doc.file.path),
            source_name=doc.source_name,
            character_id=char_scope,
            doc_id=str(doc.id),
        )
    except Exception as exc:
        if raise_on_error:
            remove_old_photo(doc.file)
            doc.delete()
            return ('index_error', f'文档解析或向量入库失败：{exc}', status.HTTP_400_BAD_REQUEST)
        KnowledgeDocument.objects.filter(pk=doc.pk).update(
            status='failed',
            is_active=False,
            error_message=str(exc)[:500] or '文档解析或向量入库失败',
            update_time=now(),
        )
        return ('index_error', str(exc), status.HTTP_400_BAD_REQUEST)

    try:
        archived, log = _activate_version(doc, chunk_count, user_profile, 'upload')
    except Exception:
        KnowledgeDocument.objects.filter(pk=doc.pk).update(
            status='failed',
            is_active=False,
            error_message='发布切换失败，未激活',
            update_time=now(),
        )
        return ('activate_error', '发布切换失败，旧版本仍可查询，请稍后重试', 503)

    warnings = _clean_archived_vectors(archived)
    if warnings:
        log.detail = (log.detail + '；' + '；'.join(warnings))[:500]
        log.save(update_fields=['detail'])
    doc.refresh_from_db()
    return ('ok', {'document': doc, 'warnings': warnings}, status.HTTP_201_CREATED)


def _run_async_document_index(doc_id: int, user_profile_id: int, char_scope: str) -> None:
    try:
        _process_document_index_and_activate(doc_id, user_profile_id, char_scope, raise_on_error=False)
    finally:
        connections.close_all()


class KnowledgeDocumentUploadView(APIView):
    """POST /api/knowledge/documents/upload/（支持 async=1 后台索引并返回 202）"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        user_profile = UserProfile.objects.filter(user=request.user).first()
        if user_profile is None:
            return Response({'result': '用户资料不存在'}, status=status.HTTP_400_BAD_REQUEST)

        uploaded_file = request.FILES.get('file')
        if uploaded_file is None:
            return Response({'result': '请选择要上传的文档（支持 .md / .txt / .pdf）'}, status=status.HTTP_400_BAD_REQUEST)

        orig_name = _safe_upload_name(uploaded_file.name)
        if not orig_name:
            return Response({'result': '文件名不合法'}, status=status.HTTP_400_BAD_REQUEST)
        ext = Path(orig_name).suffix.lower()
        if ext not in ALLOWED_KNOWLEDGE_EXTS:
            return Response({'result': '仅支持 .md / .txt / .pdf 格式文档'}, status=status.HTTP_400_BAD_REQUEST)
        if uploaded_file.size > MAX_KNOWLEDGE_FILE_BYTES:
            return Response({'result': '单个文档不能超过 20MB'}, status=status.HTTP_400_BAD_REQUEST)
        if not _upload_content_is_plausible(uploaded_file, ext):
            return Response({'result': '文件内容与扩展名不匹配或不是可解析的文本/PDF'}, status=status.HTTP_400_BAD_REQUEST)

        raw_char_id = (request.data.get('character_id') or '').strip()
        character = None
        if raw_char_id and raw_char_id != 'global':
            if request.user.is_superuser:
                character = Character.objects.filter(pk=raw_char_id).first()
            else:
                character = Character.objects.filter(pk=raw_char_id, author=user_profile).first()
            if character is None:
                return Response({'result': '目标角色不存在或无权限绑定'}, status=status.HTTP_404_NOT_FOUND)
        elif not request.user.is_superuser:
            return Response(
                {'result': '仅管理员可上传全局公共文档；请先选择一个自己的角色进行绑定'},
                status=status.HTTP_403_FORBIDDEN,
            )

        title = (request.data.get('title') or '').strip()[:200] or Path(orig_name).stem[:200] or orig_name
        char_scope = str(character.id) if character else 'global'
        version_group = f'{char_scope}:{orig_name[:200]}'[:255]
        with _UPLOAD_STAGING_LOCK:
            prev_qs = KnowledgeDocument.objects.filter(version_group=version_group)
            max_ver = prev_qs.aggregate(Max('version'))['version__max'] or 0
            next_version = int(max_ver) + 1
            doc = KnowledgeDocument.objects.create(
                owner=user_profile,
                character=character,
                title=title,
                source_name=orig_name[:200],
                file=uploaded_file,
                file_type=ext.lstrip('.'),
                file_size=uploaded_file.size,
                version_group=version_group,
                version=next_version,
                is_active=False,
                status='pending',
            )

        use_async = str(
            request.data.get('async') or request.query_params.get('async') or ''
        ).strip().lower() in ('1', 'true', 'yes')
        if use_async:
            if not enqueue_kb_index_task(doc.pk, user_profile.pk, char_scope):
                threading.Thread(
                    target=_run_async_document_index,
                    args=(doc.pk, user_profile.pk, char_scope),
                    daemon=True,
                ).start()
            return Response({
                'result': 'pending',
                'async': True,
                'document': _serialize_doc(doc),
            }, status=status.HTTP_202_ACCEPTED)

        outcome, payload, http_status = _process_document_index_and_activate(
            doc.pk,
            user_profile.pk,
            char_scope,
            raise_on_error=True,
        )
        if outcome != 'ok':
            return Response({'result': payload}, status=http_status)
        return Response({
            'result': 'success',
            'document': _serialize_doc(payload['document']),
            'warnings': payload['warnings'],
        }, status=status.HTTP_201_CREATED)


MAX_PREVIEW_CHARS = 512_000


def _get_authorized_document(request, document_id):
    document = KnowledgeDocument.objects.select_related('owner__user', 'character__author__user').filter(pk=document_id).first()
    if document is None:
        return None
    if request.user.is_superuser or document.owner.user_id == request.user.id or (
        document.character_id and document.character.author.user_id == request.user.id
    ):
        return document
    return None


def _extract_readonly_preview(document: KnowledgeDocument) -> tuple[str, str, bool]:
    file_path = Path(document.file.path)
    if not file_path.exists():
        raise FileNotFoundError(document.source_name)
    file_type = (document.file_type or file_path.suffix.lstrip('.')).lower()
    if file_type == 'pdf':
        reader = PdfReader(str(file_path))
        parts: list[str] = []
        total_pages = len(reader.pages)
        max_pages = min(total_pages, 50)
        for idx in range(max_pages):
            page_text = (reader.pages[idx].extract_text() or '').strip()
            if page_text:
                parts.append(f'--- 第 {idx + 1} 页 ---\n{page_text}')
        raw_text = '\n\n'.join(parts) or '（该 PDF 未检测到可提取文本层，可通过右下角下载原文件查看）'
        truncated = total_pages > max_pages or len(raw_text) > MAX_PREVIEW_CHARS
        return 'pdf_text', raw_text[:MAX_PREVIEW_CHARS], truncated

    raw_text = _read_text_file(file_path)
    truncated = len(raw_text) > MAX_PREVIEW_CHARS
    return 'text', raw_text[:MAX_PREVIEW_CHARS], truncated


class KnowledgeDocumentDownloadView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, document_id):
        document = _get_authorized_document(request, document_id)
        if document is None:
            return Response({'result': '文档不存在或无下载权限'}, status=404)
        try:
            response = FileResponse(document.file.open('rb'), as_attachment=True, filename=document.source_name)
        except FileNotFoundError:
            return Response({'result': '原文件不存在'}, status=404)
        response['Cache-Control'] = 'private, no-store'
        response['X-Content-Type-Options'] = 'nosniff'
        response['Content-Security-Policy'] = "default-src 'none'; sandbox"
        return response


class KnowledgeDocumentContentView(APIView):
    """GET /api/knowledge/documents/<id>/content/

    只读预览：仅文档作者/所属角色作者/管理员可查看正文，不支持网页在线改写。
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, document_id):
        document = _get_authorized_document(request, document_id)
        if document is None:
            return Response({'result': '文档不存在或无查看权限'}, status=404)
        try:
            preview_mode, content, truncated = _extract_readonly_preview(document)
        except FileNotFoundError:
            return Response({'result': '原文件不存在'}, status=404)
        except Exception as exc:
            return Response({'result': f'文档预览解析失败：{exc}'}, status=400)

        response = Response({
            'result': 'success',
            'read_only': True,
            'preview_mode': preview_mode,
            'content': content,
            'truncated': truncated,
            'document': _serialize_doc(document),
        })
        response['Cache-Control'] = 'private, no-store'
        response['X-Content-Type-Options'] = 'nosniff'
        return response


class KnowledgeDocumentRollbackView(APIView):
    """POST /api/knowledge/documents/rollback/  {document_id}"""

    permission_classes = [IsAuthenticated]

    @serialize_knowledge_write
    def post(self, request):
        user_profile = UserProfile.objects.filter(user=request.user).first()
        if user_profile is None:
            return Response({'result': '用户资料不存在'}, status=status.HTTP_400_BAD_REQUEST)

        doc_id = request.data.get('document_id')
        if not doc_id:
            return Response({'result': '缺少 document_id'}, status=status.HTTP_400_BAD_REQUEST)

        target_doc = KnowledgeDocument.objects.select_related('character', 'owner__user').filter(pk=doc_id).first()
        if target_doc is None:
            return Response({'result': '历史版本文档不存在'}, status=status.HTTP_404_NOT_FOUND)

        is_owner = target_doc.owner.user_id == request.user.id or (
            target_doc.character_id and target_doc.character.author.user_id == request.user.id
        )
        if not (is_owner or request.user.is_superuser):
            return Response({'result': '无权回滚该文档'}, status=status.HTTP_403_FORBIDDEN)

        if target_doc.status == 'pending':
            return Response({'result': '该版本仍在索引中，请稍后再试'}, status=status.HTTP_409_CONFLICT)

        if target_doc.is_active:
            return Response({'result': 'success', 'document': _serialize_doc(target_doc)})

        try:
            file_path = Path(target_doc.file.path)
        except Exception:
            file_path = None
        if file_path is None or not file_path.exists():
            return Response({'result': '该历史版本的原始文件已不存在，无法回滚'}, status=status.HTTP_400_BAD_REQUEST)

        char_scope = str(target_doc.character_id) if target_doc.character_id else 'global'
        try:
            chunk_count = upsert_document_chunks(
                file_path=file_path,
                source_name=target_doc.source_name,
                character_id=char_scope,
                doc_id=str(target_doc.id),
            )
        except Exception as exc:
            return Response({'result': f'回滚重建切片失败：{exc}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        try:
            archived, log = _activate_version(target_doc, chunk_count, user_profile, 'rollback')
        except Exception:
            return Response({'result': '回滚切换失败，原生效版本仍可查询，请稍后重试'}, status=503)
        warnings = _clean_archived_vectors(archived)
        if warnings:
            log.detail = (log.detail + '；' + '；'.join(warnings))[:500]
            log.save(update_fields=['detail'])

        return Response({
            'result': 'success',
            'document': _serialize_doc(target_doc),
            'warnings': warnings,
        })


class KnowledgeDocumentDeleteView(APIView):
    """POST /api/knowledge/documents/delete/"""

    permission_classes = [IsAuthenticated]

    @serialize_knowledge_write
    def post(self, request):
        doc_id = request.data.get('document_id')
        if not doc_id:
            return Response({'result': '缺少 document_id'}, status=status.HTTP_400_BAD_REQUEST)

        doc = KnowledgeDocument.objects.select_related('character', 'owner__user').filter(pk=doc_id).first()
        if doc is None:
            return Response({'result': '文档不存在'}, status=status.HTTP_404_NOT_FOUND)

        is_owner = doc.owner.user_id == request.user.id or (
            doc.character_id and doc.character.author.user_id == request.user.id
        )
        if not (is_owner or request.user.is_superuser):
            return Response({'result': '无权删除该文档'}, status=status.HTTP_403_FORBIDDEN)

        if doc.is_active:
            try:
                delete_document_chunks(str(doc.id))
            except Exception as exc:
                return Response({'result': f'清理检索索引失败：{exc}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        user_profile = UserProfile.objects.filter(user=request.user).first()
        KnowledgePublishLog.objects.create(
            operator=user_profile,
            character=doc.character,
            action='delete',
            source_name=doc.source_name,
            version=doc.version,
            chunk_count=doc.chunk_count,
            detail=f'删除{"生效" if doc.is_active else "历史"}版本 v{doc.version}',
        )

        remove_old_photo(doc.file)
        doc.delete()
        return Response({'result': 'success'})


class CharacterKnowledgeScopeView(APIView):
    """POST /api/knowledge/characters/scope/"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        character_id = request.data.get('character_id')
        scope = (request.data.get('knowledge_scope') or '').strip()
        if not character_id:
            return Response({'result': '缺少 character_id'}, status=status.HTTP_400_BAD_REQUEST)
        if scope not in VALID_SCOPES:
            return Response({'result': '不支持的知识库隔离模式'}, status=status.HTTP_400_BAD_REQUEST)

        if request.user.is_superuser:
            character = Character.objects.filter(pk=character_id).first()
        else:
            character = Character.objects.filter(pk=character_id, author__user=request.user).first()
        if character is None:
            return Response({'result': '角色不存在或无权限'}, status=status.HTTP_404_NOT_FOUND)

        character.knowledge_scope = scope
        character.save(update_fields=['knowledge_scope'])
        return Response({'result': 'success', 'knowledge_scope': character.knowledge_scope})


def _load_eval_report_summary(*, include_details: bool = False) -> dict | None:
    report_path = Path(settings.BASE_DIR) / 'web' / 'documents' / 'eval_report.json'
    if not report_path.exists():
        return None
    try:
        raw = json.loads(report_path.read_text(encoding='utf-8'))
        modes = raw.get('modes') or {}
        compact_modes = {}
        for mode_name in ('vector', 'bm25', 'hybrid'):
            m = modes.get(mode_name)
            if not isinstance(m, dict):
                continue
            compact_modes[mode_name] = {
                'hit_at_3': m.get('hit_at_3', 0),
                'pos_hits': m.get('pos_hits', ''),
                'mrr_at_3': m.get('mrr_at_3', 0),
                'rejection_acc': m.get('rejection_acc', 0),
                'neg_rejected': m.get('neg_rejected', ''),
                'overall_acc': m.get('overall_acc', 0),
                'avg_latency_ms': m.get('retrieval_avg_latency_ms', m.get('avg_latency_ms', 0)),
                'retrieval_avg_latency_ms': m.get('retrieval_avg_latency_ms', m.get('avg_latency_ms', 0)),
            }
        summary = {
            'dataset_size': raw.get('dataset_size', 0),
            'modes': compact_modes,
        }
        if include_details:
            summary.update({
                'closed_loop': raw.get('closed_loop'),
                'generation_eval': raw.get('generation_eval'),
                'generation_replay_eval': raw.get('generation_replay_eval'),
            })
        return summary
    except Exception:
        return None


class ObservabilityOverviewView(APIView):
    """GET /api/observability/overview/"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        is_admin = bool(request.user.is_superuser)
        scope_param = request.query_params.get('scope')
        if is_admin and scope_param == 'all':
            qs = ChatTraceLog.objects.select_related('character', 'user__user').all()
        else:
            qs = ChatTraceLog.objects.select_related('character', 'user__user').filter(user__user=request.user)

        chat_qs = qs.filter(stage='chat')
        total_turns = chat_qs.count()
        kb_qs = chat_qs.exclude(kb_status='')
        kb_calls = kb_qs.count()
        kb_hits = kb_qs.filter(kb_status__in=['hit', 'partial', 'partial_error']).count()
        kb_no_match = kb_qs.filter(kb_status='no_match').count()
        kb_errors = kb_qs.filter(kb_status__in=['error', 'partial_error']).count()
        kb_partial = kb_qs.filter(kb_status__in=['partial', 'partial_error']).count()
        agg = qs.aggregate(
            sum_tokens=Sum('total_tokens'),
        )
        interrupted_count = qs.filter(interrupted=True).count()

        recent = []
        langfuse_payload = None
        if is_admin:
            langfuse_public = (os.getenv('LANGFUSE_PUBLIC_KEY') or '').strip()
            langfuse_secret = (os.getenv('LANGFUSE_SECRET_KEY') or '').strip()
            langfuse_host = (
                os.getenv('LANGFUSE_HOST')
                or os.getenv('LANGFUSE_BASE_URL')
                or 'https://cloud.langfuse.com'
            ).strip().rstrip('/')
            try:
                import langfuse  # noqa: F401
                sdk_installed = True
            except Exception:
                sdk_installed = False
            langfuse_payload = {
                'sdk_installed': sdk_installed,
                'configured': bool(langfuse_public and langfuse_secret),
                'delivery_verified': False,
                'host': langfuse_host,
            }
            for row in qs[:30]:
                trace_url = f'{langfuse_host}/trace/{row.langfuse_trace_id}' if row.langfuse_trace_id else ''
                recent.append({
                    'id': row.id,
                    'username': row.user.user.username,
                    'character_name': row.character.name if row.character_id else '已删除角色',
                    'channel': row.channel,
                    'turn_id': str(row.turn_id or ''), 'stage': row.stage, 'status': row.status,
                    'usage_complete': row.usage_complete, 'model_responses': row.model_responses,
                    'responses_with_usage': row.responses_with_usage, 'timings': row.timings,
                    'kb_references': row.kb_references,
                    'user_query': row.user_query,
                    'tool_calls': row.tool_calls or [],
                    'kb_status': row.kb_status,
                    'kb_scope': row.kb_scope,
                    'kb_sources': row.kb_sources or [],
                    'latency_ms': row.latency_ms,
                    'input_tokens': row.input_tokens,
                    'output_tokens': row.output_tokens,
                    'total_tokens': row.total_tokens,
                    'interrupted': row.interrupted,
                    'langfuse_trace_id': row.langfuse_trace_id,
                    'langfuse_url': trace_url,
                    'create_time': localtime(row.create_time).strftime('%m-%d %H:%M:%S'),
                })

        return Response({
            'result': 'success',
            'is_admin': is_admin,
            'scope': 'all' if (is_admin and scope_param == 'all') else 'mine',
            'langfuse': langfuse_payload,
            'summary': {
                'total_turns': total_turns,
                'kb_calls': kb_calls,
                'kb_hits': kb_hits,
                'kb_no_match': kb_no_match,
                'kb_errors': kb_errors,
                'kb_partial': kb_partial,
                'kb_hit_rate': round(kb_hits / kb_calls, 4) if kb_calls else 0.0,
                'avg_latency_ms': round(float(chat_qs.aggregate(value=Avg('latency_ms'))['value'] or 0), 1),
                'total_tokens': int(agg['sum_tokens'] or 0),
                'usage_incomplete_stages': qs.exclude(usage_complete=True).count(),
                'total_stages': qs.count(),
                'interrupted_count': interrupted_count,
            },
            'recent_traces': recent,
            'eval_report': _load_eval_report_summary(include_details=is_admin),
        })
