import json
import os
from pathlib import Path

from django.conf import settings
from django.db.models import Avg, Count, Q, Sum
from django.utils.timezone import localtime, now
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.documents.utils.insert_documents import (
    delete_document_chunks,
    upsert_document_chunks,
)
from web.models.character import Character
from web.models.knowledge import ChatTraceLog, KnowledgeDocument
from web.models.user import UserProfile
from web.views.utils.photo import remove_old_photo

ALLOWED_KNOWLEDGE_EXTS = {'.md', '.markdown', '.txt', '.pdf'}
MAX_KNOWLEDGE_FILE_BYTES = 20 * 1024 * 1024
VALID_SCOPES = {'exclusive', 'hybrid_global', 'global_only'}


def _serialize_doc(doc: KnowledgeDocument) -> dict:
    return {
        'id': doc.id,
        'title': doc.title,
        'source_name': doc.source_name,
        'file_type': doc.file_type,
        'file_size': doc.file_size,
        'chunk_count': doc.chunk_count,
        'status': doc.status,
        'error_message': doc.error_message,
        'character_id': doc.character_id,
        'character_name': doc.character.name if doc.character_id else '全局公共知识库',
        'is_global': doc.character_id is None,
        'owner_username': doc.owner.user.username,
        'update_time': localtime(doc.update_time).strftime('%Y-%m-%d %H:%M'),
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
            docs = KnowledgeDocument.objects.select_related('character', 'owner__user').filter(character=character)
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
        else:
            docs_qs = KnowledgeDocument.objects.select_related('character', 'owner__user').filter(
                Q(owner=user_profile) | Q(character__isnull=True)
            )

        my_chars = (
            Character.objects.filter(author=user_profile)
            .annotate(doc_count=Count('knowledge_documents'))
            .order_by('-id')
        )
        return Response({
            'result': 'success',
            'is_admin': bool(request.user.is_superuser),
            'documents': [_serialize_doc(d) for d in docs_qs],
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


class KnowledgeDocumentUploadView(APIView):
    """POST /api/knowledge/documents/upload/"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        user_profile = UserProfile.objects.filter(user=request.user).first()
        if user_profile is None:
            return Response({'result': '用户资料不存在'}, status=status.HTTP_400_BAD_REQUEST)

        uploaded_file = request.FILES.get('file')
        if uploaded_file is None:
            return Response({'result': '请选择要上传的文档（支持 .md / .txt / .pdf）'}, status=status.HTTP_400_BAD_REQUEST)

        orig_name = Path(uploaded_file.name).name
        ext = Path(orig_name).suffix.lower()
        if ext not in ALLOWED_KNOWLEDGE_EXTS:
            return Response({'result': '仅支持 .md / .txt / .pdf 格式文档'}, status=status.HTTP_400_BAD_REQUEST)
        if uploaded_file.size > MAX_KNOWLEDGE_FILE_BYTES:
            return Response({'result': '单个文档不能超过 20MB'}, status=status.HTTP_400_BAD_REQUEST)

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
        doc = KnowledgeDocument.objects.create(
            owner=user_profile,
            character=character,
            title=title,
            source_name=orig_name[:200],
            file=uploaded_file,
            file_type=ext.lstrip('.'),
            file_size=uploaded_file.size,
            status='pending',
        )

        char_scope = str(character.id) if character else 'global'
        try:
            chunk_count = upsert_document_chunks(
                file_path=Path(doc.file.path),
                source_name=doc.source_name,
                character_id=char_scope,
                doc_id=str(doc.id),
            )
        except Exception as exc:
            remove_old_photo(doc.file)
            doc.delete()
            return Response({'result': f'文档解析或向量入库失败：{exc}'}, status=status.HTTP_400_BAD_REQUEST)

        doc.chunk_count = chunk_count
        doc.status = 'indexed'
        doc.update_time = now()
        doc.save(update_fields=['chunk_count', 'status', 'update_time'])

        return Response({
            'result': 'success',
            'document': _serialize_doc(doc),
        }, status=status.HTTP_201_CREATED)


class KnowledgeDocumentDeleteView(APIView):
    """POST /api/knowledge/documents/delete/"""

    permission_classes = [IsAuthenticated]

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

        try:
            delete_document_chunks(str(doc.id))
        except Exception as exc:
            return Response({'result': f'清理检索索引失败：{exc}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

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


def _load_eval_report_summary() -> dict | None:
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
                'avg_latency_ms': m.get('avg_latency_ms', 0),
            }
        return {
            'modes': compact_modes,
            'closed_loop': raw.get('closed_loop'),
            'real_llm_smoke': raw.get('real_llm_smoke'),
        }
    except Exception:
        return None


class ObservabilityOverviewView(APIView):
    """GET /api/observability/overview/"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        scope_param = request.query_params.get('scope')
        if request.user.is_superuser and scope_param == 'all':
            qs = ChatTraceLog.objects.select_related('character', 'user__user').all()
        else:
            qs = ChatTraceLog.objects.select_related('character', 'user__user').filter(user__user=request.user)

        total_turns = qs.count()
        kb_qs = qs.exclude(kb_status='')
        kb_calls = kb_qs.count()
        kb_hits = kb_qs.filter(kb_status='hit').count()
        kb_no_match = kb_qs.filter(kb_status='no_match').count()
        kb_errors = kb_qs.filter(kb_status='error').count()
        agg = qs.aggregate(
            avg_latency=Avg('latency_ms'),
            sum_tokens=Sum('total_tokens'),
        )
        interrupted_count = qs.filter(interrupted=True).count()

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

        recent = []
        for row in qs[:30]:
            trace_url = f'{langfuse_host}/trace/{row.langfuse_trace_id}' if row.langfuse_trace_id else ''
            recent.append({
                'id': row.id,
                'username': row.user.user.username,
                'character_name': row.character.name if row.character_id else '已删除角色',
                'channel': row.channel,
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
            'is_admin': bool(request.user.is_superuser),
            'scope': 'all' if (request.user.is_superuser and scope_param == 'all') else 'mine',
            'langfuse': {
                'sdk_installed': sdk_installed,
                'configured': bool(langfuse_public and langfuse_secret),
                'host': langfuse_host,
            },
            'summary': {
                'total_turns': total_turns,
                'kb_calls': kb_calls,
                'kb_hits': kb_hits,
                'kb_no_match': kb_no_match,
                'kb_errors': kb_errors,
                'kb_hit_rate': round(kb_hits / kb_calls, 4) if kb_calls else 0.0,
                'avg_latency_ms': round(float(agg['avg_latency'] or 0), 1),
                'total_tokens': int(agg['sum_tokens'] or 0),
                'interrupted_count': interrupted_count,
            },
            'recent_traces': recent,
            'eval_report': _load_eval_report_summary(),
        })
