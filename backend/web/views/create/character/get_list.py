from django.contrib.auth.models import User
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
from rest_framework.response import Response

from web.models.character import Character
from web.models.follow import UserFollow
from web.models.user import UserProfile


class GetListCharacterView(APIView):
    """GET /api/create/character/get_list/?user_id=1&items_count=0
    按用户空间分页拉角色,一页 20 个。
    前端靠 items_count == 已有条数 来判断「还有没有下一页」。
    """

    permission_classes = [AllowAny]

    def get(self, request):
        try:
            items_count = int(request.query_params.get('items_count'))
            user_id = int(request.query_params.get('user_id'))
            user = User.objects.filter(id=user_id).first()
            if user is None:
                return Response({'result': '用户不存在'}, status=404)
            if (user.is_superuser or user.is_staff) and not (request.user.is_superuser or request.user.is_staff):
                return Response({'result': '用户不存在'}, status=404)
            user_profile = UserProfile.objects.filter(user=user).first()
            if user_profile is None:
                return Response({'result': '用户不存在'}, status=404)
            characters_raw = Character.objects.filter(
                author=user_profile
            ).order_by('-id')[items_count: items_count + 20]
            characters = []
            for character in characters_raw:
                author = character.author
                characters.append({
                    'id': character.id,
                    'name': character.name,
                    'profile': character.profile,
                    'photo': request.build_absolute_uri(character.photo.url),
                    'background_image': request.build_absolute_uri(character.background_image.url),
                    'author': {
                        'user_id': author.user_id,
                        'username': author.user.username,
                        'photo': request.build_absolute_uri(author.photo.url),
                    }
                })
            is_me = request.user.is_authenticated and request.user.id == user.id
            is_following = (
                request.user.is_authenticated
                and not is_me
                and UserFollow.objects.filter(
                    follower__user=request.user,
                    following=user_profile,
                ).exists()
            )
            following_count = UserFollow.objects.filter(follower=user_profile).count()
            followers_count = UserFollow.objects.filter(following=user_profile).count()
            return Response({
                'result': 'success',
                'user_profile': {
                    'user_id': user.id,
                    'username': user.username,
                    'profile': user_profile.profile,
                    'photo': request.build_absolute_uri(user_profile.photo.url),
                    'space_background': (
                        request.build_absolute_uri(user_profile.space_background.url)
                        if user_profile.space_background
                        else ''
                    ),
                    'space_bg_mode': user_profile.space_bg_mode,
                    'space_bg_pos_y': user_profile.space_bg_pos_y,
                    'space_bg_opacity': user_profile.space_bg_opacity,
                    'following_count': following_count,
                    'followers_count': followers_count,
                    'is_following': is_following,
                    'is_me': is_me,
                    'show_following': user_profile.show_following,
                    'show_followers': user_profile.show_followers,
                    'can_view_following': is_me or user_profile.show_following,
                    'can_view_followers': is_me or user_profile.show_followers,
                },
                'characters': characters,
            })
        except (TypeError, ValueError):
            return Response({'result': '无效的用户 ID 或分页参数'}, status=400)
        except Exception:
            return Response({
                'result': '系统异常，请稍后重试'
            })
