from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.models.character import Character, Voice
from web.persona import has_custom_persona_fields, parse_submitted_persona_spec, resolve_style_mode
from web.persona_generator import schedule_persona_spec_generation
from web.views.utils.photo import remove_old_photo


class UpdateCharacterView(APIView):
    """POST /api/create/character/update/

    只允许改自己的角色。字段都可选,但 name / profile 传了就不能是空的。
    图片换了才删旧文件,且在新文件确实落盘之后才删 —— 顺序反了会丢图。
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        character_id = request.data.get('character_id')
        name = (request.data.get('name') or '').strip()
        profile = (request.data.get('profile') or '').strip()[:100000]
        photo = request.FILES.get('photo')
        background_image = request.FILES.get('background_image')
        voice_id = request.data.get('voice_id')
        knowledge_scope = (request.data.get('knowledge_scope') or '').strip()

        if not character_id:
            return Response({'result': '缺少角色 ID'}, status=status.HTTP_400_BAD_REQUEST)
        if not name:
            return Response({'result': '名字不能为空'}, status=status.HTTP_400_BAD_REQUEST)
        if not profile:
            return Response({'result': '角色简介不能为空'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            # author__user=request.user 是权限边界:别人的角色查不到
            character = Character.objects.get(id=character_id, author__user=request.user)
        except Character.DoesNotExist:
            return Response({'result': '角色不存在'}, status=status.HTTP_404_NOT_FOUND)

        old_name = character.name
        old_profile = character.profile
        old_persona_prompt = character.persona_prompt or ''
        old_photo = character.photo if photo else None
        old_background = character.background_image if background_image else None

        submitted_spec, has_custom_submitted = parse_submitted_persona_spec(request.data.get('persona_spec'))
        sync_spec_from_prompt = str(request.data.get('sync_spec_from_prompt') or '').strip() in ('1', 'true', 'True')
        existing_has_custom = has_custom_persona_fields(character.persona_spec)
        character.name = name
        character.profile = profile
        if 'persona_prompt' in request.data:
            character.persona_prompt = (request.data.get('persona_prompt') or '').strip()[:100000]
        prompt_changed = (character.persona_prompt or '') != old_persona_prompt
        needs_regen = False
        if submitted_spec is not None:
            character.persona_spec = submitted_spec
            if (sync_spec_from_prompt and prompt_changed) or (
                not has_custom_submitted and ((name != old_name) or (profile != old_profile) or prompt_changed or not existing_has_custom)
            ):
                spec = dict(submitted_spec)
                if not spec.get('style_mode'):
                    spec['style_mode'] = resolve_style_mode(character)
                character.persona_spec = spec
                needs_regen = True
        else:
            needs_regen = (not existing_has_custom) or (name != old_name) or (profile != old_profile) or prompt_changed
            if needs_regen and not existing_has_custom:
                spec = dict(character.persona_spec) if isinstance(character.persona_spec, dict) else {}
                spec['style_mode'] = resolve_style_mode(character)
                character.persona_spec = spec
        if photo:
            character.photo = photo
        if background_image:
            character.background_image = background_image
        if voice_id:
            voice = Voice.objects.filter(id=voice_id).first()
            if voice is None:
                return Response({'result': '音色不存在'}, status=status.HTTP_400_BAD_REQUEST)
            character.voice = voice
        if knowledge_scope in ('exclusive', 'hybrid_global', 'global_only'):
            character.knowledge_scope = knowledge_scope

        with transaction.atomic():
            character.save()
            # 事务提交成功后再删旧文件并异步校准人设，避免并发或回滚冲突
            if old_photo:
                transaction.on_commit(lambda: remove_old_photo(old_photo))
            if old_background:
                transaction.on_commit(lambda: remove_old_photo(old_background))
            if needs_regen:
                transaction.on_commit(
                    lambda: schedule_persona_spec_generation(
                        character.id,
                        expected_name=name,
                        expected_profile=profile,
                        expected_prompt=character.persona_prompt or '',
                    )
                )

        return Response({
            'result': 'success',
            'character': {
                'id': character.id,
                'name': character.name,
                'profile': character.profile,
                'persona_prompt': character.persona_prompt or '',
                'photo': request.build_absolute_uri(character.photo.url),
                'background_image': request.build_absolute_uri(character.background_image.url),
                'knowledge_scope': character.knowledge_scope,
            },
        })
