import uuid

from django.conf import settings
from django.contrib.auth.models import User
from django.db import IntegrityError
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import AccessToken

from web.models.character import Character
from web.models.friend import Friend, FriendMessage
from web.models.user import UserProfile


def serialize_demo_character(character: Character) -> dict:
    author = character.author
    return {
        'id': character.id,
        'name': character.name,
        'profile': character.profile,
        'photo': character.photo.url,
        'background_image': character.background_image.url,
        'is_demo': bool(character.is_demo),
        'demo_summary': character.demo_summary or '',
        'demo_prompts': list(character.demo_prompts or []),
        'knowledge_scope': character.knowledge_scope,
        'author': {
            'user_id': author.user_id,
            'username': author.user.username,
            'photo': author.photo.url,
        },
    }


def _resolve_guest_profile(raw_session_id: str | None) -> tuple[str, UserProfile]:
    session_id = ''
    if raw_session_id:
        try:
            session_id = uuid.UUID(str(raw_session_id)).hex
        except (ValueError, TypeError):
            session_id = ''
    if not session_id:
        session_id = uuid.uuid4().hex

    username = f'guest_{session_id[:16]}'
    user = User.objects.filter(username=username).first()
    if user is None:
        try:
            user = User(username=username)
            user.set_unusable_password()
            user.save()
        except IntegrityError:
            user = User.objects.get(username=username)
    profile, created = UserProfile.objects.get_or_create(
        user=user,
        defaults={'is_guest': True, 'profile': '游客试玩体验账号'},
    )
    if not created and not profile.is_guest:
        # 避免与真实账号冲突：若意外撞名则分配全新游客会话
        session_id = uuid.uuid4().hex
        username = f'guest_{session_id[:16]}'
        user = User(username=username)
        user.set_unusable_password()
        user.save()
        profile = UserProfile.objects.create(user=user, is_guest=True, profile='游客试玩体验账号')
    return session_id, profile


class DemoStartView(APIView):
    """POST /api/demo/start/  {character_id, guest_session_id?}

    为未登录访客开通针对官方预设演示角色的临时试玩会话与受限令牌。
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        character_id = request.data.get('character_id')
        if not character_id:
            return Response({'result': '请选择要体验的演示角色'}, status=status.HTTP_400_BAD_REQUEST)

        character = Character.objects.select_related('author__user').filter(
            pk=character_id,
            is_demo=True,
        ).first()
        if character is None:
            return Response({'result': '演示角色不存在或未开放免注册体验'}, status=status.HTTP_404_NOT_FOUND)

        session_id, guest_profile = _resolve_guest_profile(request.data.get('guest_session_id'))
        friend, _ = Friend.objects.get_or_create(me=guest_profile, character=character)

        max_turns = getattr(settings, 'DEMO_MAX_TURNS', 5)
        used_turns = FriendMessage.objects.filter(friend=friend).count()
        remaining_turns = max(0, max_turns - used_turns)

        token = AccessToken.for_user(guest_profile.user)
        token['guest_demo'] = True

        return Response({
            'result': 'success',
            'guest_session_id': session_id,
            'guest_token': str(token),
            'max_turns': max_turns,
            'used_turns': used_turns,
            'remaining_turns': remaining_turns,
            'friend': {
                'id': friend.id,
                'character': serialize_demo_character(character),
            },
        })
