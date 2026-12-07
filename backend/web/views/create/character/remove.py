from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.documents.utils.insert_documents import delete_character_chunks
from web.models.character import Character
from web.models.knowledge import KnowledgeDocument
from web.views.utils.photo import remove_old_photo


class RemoveCharacterView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            character_id = request.data.get('character_id')
            character = Character.objects.filter(pk=character_id, author__user=request.user).first()
            if character is None:
                return Response({'result': '角色不存在'})

            for doc in KnowledgeDocument.objects.filter(character=character):
                remove_old_photo(doc.file)
            try:
                delete_character_chunks(character.id)
            except Exception:
                pass

            remove_old_photo(character.photo)
            remove_old_photo(character.background_image)
            character.delete()
            return Response({'result': 'success'})
        except Exception:
            return Response({'result': '系统异常，请稍后重试'})
