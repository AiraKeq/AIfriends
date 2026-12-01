from django.contrib.auth.models import User
from django.utils.timezone import localtime, now
from rest_framework import status as http_status
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.models.notification import Notification
from web.models.user import UserProfile


def _serialize_notification(item: Notification) -> dict:
    return {
        'id': item.id,
        'category': item.category,
        'category_display': item.get_category_display(),
        'title': item.title,
        'content': item.content,
        'link': item.link,
        'is_read': item.is_read,
        'read_at': localtime(item.read_at).strftime('%Y-%m-%d %H:%M:%S') if item.read_at else None,
        'create_time': localtime(item.create_time).strftime('%Y-%m-%d %H:%M:%S'),
    }


def _unread_count_for_user(user) -> int:
    return Notification.objects.filter(recipient__user=user, is_read=False).count()


class NotificationUnreadCountView(APIView):
    """查询当前登录用户的未读通知数量。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({
            'result': 'success',
            'unread_count': _unread_count_for_user(request.user),
        })


class NotificationListView(APIView):
    """分页获取当前登录用户的通知列表，支持全部/未读筛选与分类筛选。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            items_count = max(0, int(request.query_params.get('items_count', 0)))
        except (TypeError, ValueError):
            items_count = 0

        filter_mode = (request.query_params.get('filter') or 'all').strip().lower()
        category = (request.query_params.get('category') or '').strip().lower()

        queryset = Notification.objects.filter(recipient__user=request.user)
        if filter_mode == 'unread':
            queryset = queryset.filter(is_read=False)
        if category in (Notification.CATEGORY_SYSTEM, Notification.CATEGORY_QQ_BIND):
            queryset = queryset.filter(category=category)

        rows = queryset.order_by('-create_time', '-id')[items_count:items_count + 20]
        return Response({
            'result': 'success',
            'unread_count': _unread_count_for_user(request.user),
            'notifications': [_serialize_notification(item) for item in rows],
        })


class NotificationMarkReadView(APIView):
    """将单条通知或当前用户的全部未读通知标记为已读。"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        mark_all = bool(request.data.get('all'))
        current = now()

        if mark_all:
            Notification.objects.filter(
                recipient__user=request.user,
                is_read=False,
            ).update(is_read=True, read_at=current)
            return Response({
                'result': 'success',
                'unread_count': 0,
            })

        notification_id = request.data.get('notification_id')
        if not notification_id:
            return Response(
                {'result': '缺少 notification_id'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        updated = Notification.objects.filter(
            id=notification_id,
            recipient__user=request.user,
        ).update(is_read=True, read_at=current)
        if not updated:
            return Response(
                {'result': '通知不存在'},
                status=http_status.HTTP_404_NOT_FOUND,
            )

        return Response({
            'result': 'success',
            'unread_count': _unread_count_for_user(request.user),
        })


class NotificationRemoveView(APIView):
    """删除当前登录用户的一条通知。"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        notification_id = request.data.get('notification_id')
        if not notification_id:
            return Response(
                {'result': '缺少 notification_id'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        deleted, _ = Notification.objects.filter(
            id=notification_id,
            recipient__user=request.user,
        ).delete()
        if not deleted:
            return Response(
                {'result': '通知不存在'},
                status=http_status.HTTP_404_NOT_FOUND,
            )

        return Response({
            'result': 'success',
            'unread_count': _unread_count_for_user(request.user),
        })


class NotificationSendView(APIView):
    """管理员接口：向指定用户或全体用户发送站内通知。"""

    permission_classes = [IsAdminUser]

    def post(self, request):
        title = (request.data.get('title') or '').strip()
        content = (request.data.get('content') or '').strip()
        link = (request.data.get('link') or '').strip()
        category = (request.data.get('category') or Notification.CATEGORY_SYSTEM).strip()
        recipient_user_id = request.data.get('user_id')

        if not title:
            return Response(
                {'result': '通知标题不能为空'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        if category not in (Notification.CATEGORY_SYSTEM, Notification.CATEGORY_QQ_BIND):
            category = Notification.CATEGORY_SYSTEM

        if recipient_user_id:
            target_user = User.objects.filter(id=recipient_user_id).first()
            if not target_user:
                return Response(
                    {'result': '目标用户不存在'},
                    status=http_status.HTTP_404_NOT_FOUND,
                )
            profile, _ = UserProfile.objects.get_or_create(user=target_user)
            Notification.notify_user(
                user_profile=profile,
                title=title,
                content=content,
                category=category,
                link=link,
            )
            return Response({'result': 'success', 'sent_count': 1})

        sent_count = Notification.broadcast(title=title, content=content, link=link)
        return Response({'result': 'success', 'sent_count': sent_count})
