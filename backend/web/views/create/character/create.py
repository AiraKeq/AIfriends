from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.models.character import Character, Voice
from web.models.user import UserProfile
from web.persona import parse_submitted_persona_spec, resolve_style_mode
from web.persona_generator import schedule_persona_spec_generation


class CreateCharacterView(APIView):
    """POST /api/create/character/create/

    返回新建角色的 id:前端建完要直接跳去编辑页/聊天页,
    没有 id 就只能再去列表里猜哪一个是最新创建的。
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            user_profile = UserProfile.objects.get(user=request.user)
        except UserProfile.DoesNotExist:
            return Response({'result': '用户资料不存在'}, status=status.HTTP_400_BAD_REQUEST)

        name = (request.data.get('name') or '').strip()
        profile = (request.data.get('profile') or '').strip()[:100000]
        persona_prompt = (request.data.get('persona_prompt') or '').strip()[:100000]
        photo = request.FILES.get('photo')
        background_image = request.FILES.get('background_image')
        voice_id = request.data.get('voice_id')
        knowledge_scope = (request.data.get('knowledge_scope') or 'hybrid_global').strip()
        if knowledge_scope not in ('exclusive', 'hybrid_global', 'global_only'):
            knowledge_scope = 'hybrid_global'

        if not name:
            return Response({'result': '名字不能为空'}, status=status.HTTP_400_BAD_REQUEST)
        if not profile:
            return Response({'result': '角色简介不能为空'}, status=status.HTTP_400_BAD_REQUEST)
        if not photo:
            return Response({'result': '头像不能为空'}, status=status.HTTP_400_BAD_REQUEST)
        if not background_image:
            return Response({'result': '聊天背景不能为空'}, status=status.HTTP_400_BAD_REQUEST)

        voice = None
        if voice_id:
            voice = Voice.objects.filter(id=voice_id).first()
            if voice is None:
                return Response({'result': '音色不存在'}, status=status.HTTP_400_BAD_REQUEST)

        submitted_spec, has_custom = parse_submitted_persona_spec(request.data.get('persona_spec'))

        character = Character.objects.create(
            author=user_profile,
            name=name,
            profile=profile,
            persona_prompt=persona_prompt,
            photo=photo,
            background_image=background_image,
            voice=voice,
            knowledge_scope=knowledge_scope,
        )
        if submitted_spec is not None and (has_custom or submitted_spec.get('style_mode')):
            character.persona_spec = submitted_spec
            character.save(update_fields=['persona_spec'])
        else:
            character.persona_spec = {'style_mode': resolve_style_mode(character)}
            character.save(update_fields=['persona_spec'])

        if not has_custom:
            schedule_persona_spec_generation(
                character.id,
                expected_name=name,
                expected_profile=profile,
                expected_prompt=persona_prompt,
            )
        return Response({
            'result': 'success',
            'character_id': character.id,
        }, status=status.HTTP_201_CREATED)
