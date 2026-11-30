from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.models.character import DEFAULT_VOICE_ID, Voice


class GetVoiceListView(APIView):
    """GET /api/create/character/voice/get_list/

    返回所有可选音色。创建/编辑角色页的下拉框用它填。
    默认音色排在最前，新建角色时自动选它。
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        voices = Voice.objects.order_by('id')
        return Response({
            'result': 'success',
            'voices': [
                {
                    'id': v.id,
                    'name': v.name,
                    'voice_id': v.voice_id,
                }
                for v in sorted(
                    voices,
                    key=lambda v: (v.voice_id != DEFAULT_VOICE_ID, v.id),
                )
            ],
        })
