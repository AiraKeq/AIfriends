from django.conf import settings
from django.db import DatabaseError
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from web.auth import is_guest_user
from web.models.character import Character
from web.models.friend import Friend, FriendMessage
from web.models.user import UserProfile
from web.views.demo import serialize_demo_character


class GetOrCreateFriendView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            character_id = request.data['character_id']
            user = request.user
            user_profile = UserProfile.objects.get(user=user)
            character = Character.objects.select_related('author__user').get(pk=character_id)
            if is_guest_user(user) and not character.is_demo:
                return Response({'result': '游客模式仅支持官方演示角色'}, status=status.HTTP_403_FORBIDDEN)
            friends = Friend.objects.filter(character_id=character_id, me=user_profile)
            if friends.exists():
                friend = friends.first()
            else:
                friend = Friend.objects.create(character_id=character_id, me=user_profile)
            max_turns = getattr(settings, 'DEMO_MAX_TURNS', 5)
            remaining_turns = (
                max(0, max_turns - FriendMessage.objects.filter(friend=friend).count())
                if is_guest_user(user) else None
            )
            return Response({
                'result': 'success',
                'is_guest': is_guest_user(user),
                'remaining_turns': remaining_turns,
                'friend': {
                    'id': friend.id,
                    'character': serialize_demo_character(character),
                }
            })
        except (KeyError, ValueError, TypeError, UserProfile.DoesNotExist, Character.DoesNotExist, DatabaseError):
            return Response({
                'result': '系统异常，请稍后再试'
            })