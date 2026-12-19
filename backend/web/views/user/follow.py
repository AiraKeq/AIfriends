from django.contrib.auth.models import User
from django.utils.timezone import now
from rest_framework import status as http_status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.models.follow import UserFollow
from web.models.user import UserProfile


def _parse_bool(raw, default: bool) -> bool:
    if isinstance(raw, bool):
        return raw
    if raw is None:
        return default
    return str(raw).strip().lower() in ('1', 'true', 'yes', 'on')


class FollowToggleView(APIView):
    """关注或取消关注指定用户。"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            target_user_id = int(request.data.get('target_user_id'))
        except (TypeError, ValueError):
            return Response(
                {'result': '无效的目标用户 ID'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        if target_user_id == request.user.id:
            return Response(
                {'result': '不能关注自己'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        target_user = User.objects.filter(id=target_user_id).first()
        if not target_user:
            return Response(
                {'result': '目标用户不存在'},
                status=http_status.HTTP_404_NOT_FOUND,
            )

        me_profile, _ = UserProfile.objects.get_or_create(user=request.user)
        target_profile, _ = UserProfile.objects.get_or_create(user=target_user)

        action = (request.data.get('action') or '').strip().lower()
        existing = UserFollow.objects.filter(follower=me_profile, following=target_profile)

        if action == 'follow':
            if not existing.exists():
                UserFollow.objects.create(follower=me_profile, following=target_profile, create_time=now())
            is_following = True
        elif action == 'unfollow':
            existing.delete()
            is_following = False
        else:
            if existing.exists():
                existing.delete()
                is_following = False
            else:
                UserFollow.objects.create(follower=me_profile, following=target_profile, create_time=now())
                is_following = True

        return Response({
            'result': 'success',
            'is_following': is_following,
            'following_count': UserFollow.objects.filter(follower=target_profile).count(),
            'followers_count': UserFollow.objects.filter(following=target_profile).count(),
        })


class FollowListView(APIView):
    """分页查看指定用户的关注或粉丝列表（受用户隐私设置控制，本人始终可看）。"""

    permission_classes = [AllowAny]

    def get(self, request):
        try:
            target_user_id = int(request.query_params.get('user_id'))
        except (TypeError, ValueError):
            return Response({'result': '无效的用户 ID'}, status=http_status.HTTP_400_BAD_REQUEST)

        list_type = (request.query_params.get('type') or 'following').strip().lower()
        if list_type not in ('following', 'followers'):
            return Response({'result': '无效的列表类型'}, status=http_status.HTTP_400_BAD_REQUEST)

        try:
            items_count = max(0, int(request.query_params.get('items_count', 0)))
        except (TypeError, ValueError):
            items_count = 0

        target_user = User.objects.filter(id=target_user_id).first()
        if not target_user:
            return Response({'result': '用户不存在'}, status=http_status.HTTP_404_NOT_FOUND)
        if (target_user.is_superuser or target_user.is_staff) and not (
            request.user.is_superuser or request.user.is_staff
        ):
            return Response({'result': '用户不存在'}, status=http_status.HTTP_404_NOT_FOUND)

        target_profile, _ = UserProfile.objects.get_or_create(user=target_user)
        is_me = request.user.is_authenticated and request.user.id == target_user.id

        if list_type == 'following' and not is_me and not target_profile.show_following:
            return Response({
                'result': 'forbidden',
                'can_view': False,
                'message': '对方已开启隐私保护，暂不允许查看关注列表',
                'users': [],
            })

        if list_type == 'followers' and not is_me and not target_profile.show_followers:
            return Response({
                'result': 'forbidden',
                'can_view': False,
                'message': '对方已开启隐私保护，暂不允许查看粉丝列表',
                'users': [],
            })

        if list_type == 'following':
            relations = UserFollow.objects.filter(
                follower=target_profile,
            ).select_related('following__user').order_by('-create_time', '-id')[items_count:items_count + 20]
            profiles = [rel.following for rel in relations]
        else:
            relations = UserFollow.objects.filter(
                following=target_profile,
            ).select_related('follower__user').order_by('-create_time', '-id')[items_count:items_count + 20]
            profiles = [rel.follower for rel in relations]

        my_following_ids = set()
        if request.user.is_authenticated:
            my_following_ids = set(
                UserFollow.objects.filter(
                    follower__user=request.user,
                    following_id__in=[p.id for p in profiles],
                ).values_list('following_id', flat=True)
            )

        users = [
            {
                'user_id': profile.user_id,
                'username': profile.user.username,
                'photo': request.build_absolute_uri(profile.photo.url),
                'profile': profile.profile,
                'is_following': profile.id in my_following_ids,
                'is_me': request.user.is_authenticated and request.user.id == profile.user_id,
            }
            for profile in profiles
        ]

        return Response({
            'result': 'success',
            'can_view': True,
            'users': users,
        })


class UserPrivacyView(APIView):
    """读取或更新当前登录用户的关注/粉丝列表可见性隐私设置。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
        return Response({
            'result': 'success',
            'show_following': user_profile.show_following,
            'show_followers': user_profile.show_followers,
        })

    def post(self, request):
        user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
        update_fields = []

        if 'show_following' in request.data:
            user_profile.show_following = _parse_bool(
                request.data.get('show_following'),
                user_profile.show_following,
            )
            update_fields.append('show_following')

        if 'show_followers' in request.data:
            user_profile.show_followers = _parse_bool(
                request.data.get('show_followers'),
                user_profile.show_followers,
            )
            update_fields.append('show_followers')

        if update_fields:
            user_profile.update_time = now()
            update_fields.append('update_time')
            user_profile.save(update_fields=update_fields)

        return Response({
            'result': 'success',
            'show_following': user_profile.show_following,
            'show_followers': user_profile.show_followers,
        })
