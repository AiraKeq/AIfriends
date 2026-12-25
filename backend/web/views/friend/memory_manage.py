from django.db.models import F, Max, Value
from django.db.models.functions import Greatest
from django.utils.timezone import now
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.memory_store import (
    clear_friend_episodes,
    clear_friend_facts,
    get_friend_memory_pool_stats,
    list_friend_fact_items,
    replace_friend_facts,
    toggle_friend_fact_pin,
)
from web.models.friend import Friend, FriendMessage


def _parse_fact_lines(text: str | None) -> list[str]:
    seen = set()
    lines = []
    for raw in (text or '').splitlines():
        line = raw.strip()
        if line and line not in seen:
            seen.add(line)
            lines.append(line)
    return lines


def clear_friend_summary(friend, *, clear_memory=False):
    """推进摘要修订号与消息边界，阻止清空前的后台任务回写，并同步清理已归档片段/事实向量池。"""
    through_id = FriendMessage.objects.filter(friend=friend).aggregate(value=Max('id'))['value'] or 0
    values = {
        'session_summary': '',
        'summary_revision': F('summary_revision') + 1,
        'summary_message_id': Greatest(F('summary_message_id'), Value(through_id)),
        'update_time': now(),
    }
    if clear_memory:
        values['memory'] = ''
    Friend.objects.filter(pk=friend.pk).update(**values)
    clear_friend_episodes(friend)
    if clear_memory:
        clear_friend_facts(friend)
    friend.refresh_from_db()


class FriendMemoryView(APIView):
    """GET/POST /api/friend/memory/ — 查看、编辑、置顶、单条删除或清空『授权记忆』与『对话摘要』。"""

    permission_classes = [IsAuthenticated]

    def _get_friend(self, request, friend_id):
        if not friend_id:
            return None
        return Friend.objects.select_related('character').filter(
            pk=friend_id,
            me__user=request.user,
        ).first()

    def _payload(self, friend: Friend) -> dict:
        fact_items = list_friend_fact_items(friend)
        return {
            'result': 'success',
            'character_name': friend.character.name,
            'memory': friend.memory or '',
            'facts': [it['content'] for it in fact_items],
            'fact_items': fact_items,
            'pool_stats': get_friend_memory_pool_stats(friend),
            'session_summary': friend.session_summary or '',
        }

    def get(self, request):
        friend_id = request.query_params.get('friend_id')
        friend = self._get_friend(request, friend_id)
        if friend is None:
            return Response({'result': '好友不存在'}, status=status.HTTP_404_NOT_FOUND)
        return Response(self._payload(friend))

    def post(self, request):
        friend_id = request.data.get('friend_id')
        friend = self._get_friend(request, friend_id)
        if friend is None:
            return Response({'result': '好友不存在'}, status=status.HTTP_404_NOT_FOUND)

        action = (request.data.get('action') or 'save_facts').strip()
        if action == 'clear_memory':
            clear_friend_facts(friend)
            Friend.objects.filter(pk=friend.pk).update(update_time=now())
        elif action == 'clear_summary':
            clear_friend_summary(friend)
        elif action == 'toggle_pin':
            item_id = request.data.get('item_id')
            try:
                toggled = toggle_friend_fact_pin(friend, int(item_id))
            except (TypeError, ValueError):
                toggled = None
            if toggled is None:
                return Response({'result': '记忆条目不存在'}, status=status.HTTP_404_NOT_FOUND)
            Friend.objects.filter(pk=friend.pk).update(update_time=now())
        elif action == 'save_facts':
            raw_facts = request.data.get('facts')
            if isinstance(raw_facts, list):
                lines = _parse_fact_lines('\n'.join(str(x) for x in raw_facts))
            else:
                lines = _parse_fact_lines(str(request.data.get('memory') or ''))
            replace_friend_facts(friend, lines)
            Friend.objects.filter(pk=friend.pk).update(update_time=now())
        else:
            return Response({'result': '不支持的操作类型'}, status=status.HTTP_400_BAD_REQUEST)

        friend.refresh_from_db()
        return Response(self._payload(friend))
