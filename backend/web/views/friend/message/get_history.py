from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.models.friend import FriendMessage
from web.models.knowledge import ChatTraceLog


class GetHistoryView(APIView):
    """按游标往前翻聊天记录：last_message_id=0 表示从最新开始，取最新 10 条。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            last_message_id = int(request.query_params.get('last_message_id', 0))
            friend_id = request.query_params.get('friend_id')
            queryset = FriendMessage.objects.filter(
                friend_id=friend_id,
                friend__me__user=request.user,
            )
            if last_message_id > 0:
                queryset = queryset.filter(pk__lt=last_message_id)
            messages_raw = list(queryset.order_by('-id')[:10])
            turn_ids = [m.turn_id for m in messages_raw if m.turn_id]
            traces_by_turn = {
                t.turn_id: t
                for t in ChatTraceLog.objects.filter(turn_id__in=turn_ids, stage='chat')
            } if turn_ids else {}
            messages = []
            for m in messages_raw:
                trace_obj = traces_by_turn.get(m.turn_id) if m.turn_id else None
                trace_data = None
                if trace_obj:
                    timings = trace_obj.timings or {}
                    trace_data = {
                        'tool_calls': list(trace_obj.tool_calls or []),
                        'kb_status': trace_obj.kb_status or '',
                        'kb_scope': trace_obj.kb_scope or '',
                        'kb_sources': list(trace_obj.kb_sources or []),
                        'kb_snippets': [
                            {
                                'source': ref.get('source', ''),
                                'section': ref.get('section', ''),
                                'version': ref.get('version'),
                                'doc_id': ref.get('doc_id'),
                                'excerpt': '',
                            }
                            for ref in (trace_obj.kb_references or [])
                        ],
                        'latency_ms': trace_obj.latency_ms,
                        'first_text_ms': timings.get('first_text_ms'),
                        'first_audio_ms': timings.get('first_audio_ms'),
                        'interrupted': trace_obj.interrupted,
                        'total_tokens': trace_obj.total_tokens,
                    }
                messages.append({
                    'id': m.id,
                    'user_message': m.user_message,
                    'output': m.output,
                    'trace': trace_data,
                })
            return Response({
                'result': 'success',
                'messages': messages,
            })
        except Exception:
            return Response({
                'result': '系统异常，请稍后重试',
            })
