from django.db import DatabaseError
from django.db.models import Count, Q
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
from rest_framework.response import Response

from web.models.character import Character
from web.models.knowledge import KnowledgeDocument


class HomepageIndexView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            items_count = int(request.query_params.get('items_count') or 0)
            search_query = request.query_params.get('search_query', '').strip()
            if search_query:
                queryset = Character.objects.filter(
                    Q(name__icontains=search_query) | Q(profile__icontains=search_query)
                )
            else:
                queryset = Character.objects.all()
            if not (request.user.is_superuser or request.user.is_staff):
                queryset = queryset.exclude(author__user__is_superuser=True).exclude(
                    author__user__is_staff=True
                )
            characters_raw = list(queryset.select_related('author__user').order_by('-is_demo', '-id')[items_count: items_count + 20])
            char_ids = [c.id for c in characters_raw]
            doc_counts = dict(
                KnowledgeDocument.objects.filter(
                    character_id__in=char_ids,
                    is_active=True,
                    status='indexed',
                ).values('character_id').annotate(cnt=Count('id')).values_list('character_id', 'cnt')
            ) if char_ids else {}
            characters = []
            for character in characters_raw:
                author = character.author
                characters.append({
                    'id': character.id,
                    'name': character.name,
                    'profile': character.profile,
                    'photo': character.photo.url,
                    'background_image': character.background_image.url,
                    'is_demo': bool(character.is_demo),
                    'demo_summary': character.demo_summary or '',
                    'demo_prompts': list(character.demo_prompts or []),
                    'knowledge_scope': character.knowledge_scope,
                    'kb_doc_count': int(doc_counts.get(character.id, 0)),
                    'author': {
                        'user_id': author.user_id,
                        'username': author.user.username,
                        'photo': author.photo.url,
                    }
                })
            return Response({
                'result': 'success',
                'characters': characters
            })
        except (ValueError, TypeError, DatabaseError):
            return Response({
                'result': '系统异常，请稍后重试'
            })
