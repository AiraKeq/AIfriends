from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.persona import has_custom_persona_fields
from web.persona_generator import generate_persona_spec


class PersonaSpecPreviewView(APIView):
    """POST /api/create/character/persona_preview/

    前端建角/编辑页点击「AI 一键生成说话设定」时，按当前名称、简介和风格定位
    生成并经 Humanizer-zh 去 AI 味校准的 persona_spec 草案供用户当场编辑。
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        name = (request.data.get('name') or '').strip()
        profile = (request.data.get('profile') or '').strip()[:100000]
        style_mode = (request.data.get('style_mode') or '').strip()
        if not name:
            return Response({'result': '请先填写角色名字'}, status=status.HTTP_400_BAD_REQUEST)
        if not profile:
            return Response({'result': '请先填写角色介绍'}, status=status.HTTP_400_BAD_REQUEST)

        spec = generate_persona_spec(name, profile, style_mode_override=style_mode)
        return Response({
            'result': 'success',
            'generated': has_custom_persona_fields(spec),
            'persona_spec': spec,
        })
