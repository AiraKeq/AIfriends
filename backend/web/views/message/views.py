from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Q
from django.utils.timezone import localtime, now
from rest_framework import status as http_status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.models.direct_message import DirectMessage, is_mutual_follow
from web.models.follow import UserFollow
from web.models.user import UserProfile


def _serialize_message(msg: DirectMessage, me_profile: UserProfile) -> dict:
    return {
        'id': msg.id,
        'sender_id': msg.sender.user_id,
        'receiver_id': msg.receiver.user_id,
        'content': msg.content,
        'is_mine': msg.sender_id == me_profile.id,
        'is_read': msg.is_read,
        'create_time': localtime(msg.create_time).strftime('%Y-%m-%d %H:%M:%S'),
    }


def _serialize_peer(profile: UserProfile, request) -> dict:
    return {
        'user_id': profile.user_id,
        'username': profile.user.username,
        'photo': request.build_absolute_uri(profile.photo.url),
        'profile': profile.profile,
    }


def _unread_dm_count(me_profile: UserProfile) -> int:
    return DirectMessage.objects.filter(receiver=me_profile, is_read=False).count()


class DirectMessageUnreadCountView(APIView):
    """查询当前登录用户的未读私信总数。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        me_profile, _ = UserProfile.objects.get_or_create(user=request.user)
        return Response({
            'result': 'success',
            'unread_count': _unread_dm_count(me_profile),
        })


class DirectMessageConversationsView(APIView):
    """获取当前登录用户的私信会话列表（按最新消息时间倒序）。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        me_profile, _ = UserProfile.objects.get_or_create(user=request.user)
        all_msgs = DirectMessage.objects.filter(
            Q(sender=me_profile) | Q(receiver=me_profile)
        ).select_related('sender__user', 'receiver__user').order_by('-create_time', '-id')

        latest_by_peer = {}
        unread_by_peer = {}
        sent_by_me_counts = {}

        for msg in all_msgs:
            is_mine = msg.sender_id == me_profile.id
            peer_profile = msg.receiver if is_mine else msg.sender
            peer_id = peer_profile.id

            if peer_id not in latest_by_peer:
                latest_by_peer[peer_id] = (peer_profile, msg)
            if is_mine:
                sent_by_me_counts[peer_id] = sent_by_me_counts.get(peer_id, 0) + 1
            elif not msg.is_read:
                unread_by_peer[peer_id] = unread_by_peer.get(peer_id, 0) + 1

        peer_ids = list(latest_by_peer.keys())
        my_following = set(
            UserFollow.objects.filter(
                follower=me_profile,
                following_id__in=peer_ids,
            ).values_list('following_id', flat=True)
        )
        my_followers = set(
            UserFollow.objects.filter(
                following=me_profile,
                follower_id__in=peer_ids,
            ).values_list('follower_id', flat=True)
        )

        conversations = []
        for peer_id, (peer_profile, last_msg) in latest_by_peer.items():
            is_mutual = peer_id in my_following and peer_id in my_followers
            sent_count = sent_by_me_counts.get(peer_id, 0)
            conversations.append({
                'peer': _serialize_peer(peer_profile, request),
                'last_message': _serialize_message(last_msg, me_profile),
                'unread_count': unread_by_peer.get(peer_id, 0),
                'is_mutual': is_mutual,
                'sent_by_me_count': sent_count,
                'can_send': is_mutual or sent_count == 0,
            })

        return Response({
            'result': 'success',
            'unread_count': _unread_dm_count(me_profile),
            'conversations': conversations,
        })


class DirectMessageHistoryView(APIView):
    """获取与指定用户的私信聊天记录，并把对方发来的未读消息标记为已读。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            peer_user_id = int(request.query_params.get('peer_user_id'))
        except (TypeError, ValueError):
            return Response({'result': '无效的用户 ID'}, status=http_status.HTTP_400_BAD_REQUEST)

        if peer_user_id == request.user.id:
            return Response({'result': '不能与自己私信'}, status=http_status.HTTP_400_BAD_REQUEST)

        peer_user = User.objects.filter(id=peer_user_id).first()
        if not peer_user:
            return Response({'result': '用户不存在'}, status=http_status.HTTP_404_NOT_FOUND)

        me_profile, _ = UserProfile.objects.get_or_create(user=request.user)
        peer_profile, _ = UserProfile.objects.get_or_create(user=peer_user)

        DirectMessage.objects.filter(
            sender=peer_profile,
            receiver=me_profile,
            is_read=False,
        ).update(is_read=True, read_at=now())

        msgs = DirectMessage.objects.filter(
            Q(sender=me_profile, receiver=peer_profile) | Q(sender=peer_profile, receiver=me_profile)
        ).order_by('create_time', 'id')

        i_follow_peer = UserFollow.objects.filter(follower=me_profile, following=peer_profile).exists()
        peer_follows_me = UserFollow.objects.filter(follower=peer_profile, following=me_profile).exists()
        is_mutual = i_follow_peer and peer_follows_me
        sent_by_me_count = DirectMessage.objects.filter(sender=me_profile, receiver=peer_profile).count()

        return Response({
            'result': 'success',
            'peer': _serialize_peer(peer_profile, request),
            'is_mutual': is_mutual,
            'i_follow_peer': i_follow_peer,
            'peer_follows_me': peer_follows_me,
            'sent_by_me_count': sent_by_me_count,
            'can_send': is_mutual or sent_by_me_count == 0,
            'messages': [_serialize_message(m, me_profile) for m in msgs],
            'unread_count': _unread_dm_count(me_profile),
        })


class DirectMessageSendView(APIView):
    """向指定用户发送私信：互相关注不限条数，非互相关注最多发送 1 条。"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            peer_user_id = int(request.data.get('peer_user_id'))
        except (TypeError, ValueError):
            return Response({'result': '无效的用户 ID'}, status=http_status.HTTP_400_BAD_REQUEST)

        if peer_user_id == request.user.id:
            return Response({'result': '不能给自己发送私信'}, status=http_status.HTTP_400_BAD_REQUEST)

        content = (request.data.get('content') or '').strip()
        if not content:
            return Response({'result': '消息内容不能为空'}, status=http_status.HTTP_400_BAD_REQUEST)
        if len(content) > 2000:
            return Response({'result': '消息长度不能超过 2000 字'}, status=http_status.HTTP_400_BAD_REQUEST)

        peer_user = User.objects.filter(id=peer_user_id).first()
        if not peer_user:
            return Response({'result': '目标用户不存在'}, status=http_status.HTTP_404_NOT_FOUND)

        me_profile, _ = UserProfile.objects.get_or_create(user=request.user)
        peer_profile, _ = UserProfile.objects.get_or_create(user=peer_user)

        with transaction.atomic():
            # 加锁读取自己记录，防止并发连点绕过单条限制
            UserProfile.objects.select_for_update().filter(pk=me_profile.pk).first()
            is_mutual = is_mutual_follow(me_profile, peer_profile)
            sent_count = DirectMessage.objects.filter(
                sender=me_profile,
                receiver=peer_profile,
            ).count()

            if not is_mutual and sent_count >= 1:
                return Response(
                    {
                        'result': 'forbidden',
                        'message': '未互相关注，最多只能发送 1 条消息，对方回关后即可无限畅聊。',
                        'is_mutual': False,
                        'sent_by_me_count': sent_count,
                        'can_send': False,
                    },
                    status=http_status.HTTP_403_FORBIDDEN,
                )

            msg = DirectMessage.objects.create(
                sender=me_profile,
                receiver=peer_profile,
                content=content,
                create_time=now(),
            )
            sent_count += 1

        return Response({
            'result': 'success',
            'message': _serialize_message(msg, me_profile),
            'is_mutual': is_mutual,
            'sent_by_me_count': sent_count,
            'can_send': is_mutual or sent_count == 0,
        })
