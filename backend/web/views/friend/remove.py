from django.db import DatabaseError
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated

from web.models.friend import Friend
from web.views.friend.cleanup import cleanup_friends_external_state


class RemoveFriendView(APIView):
    permission_classes = [IsAuthenticated]
    def post(self,request):
        try:
            friend_id = request.data['friend_id']
            qs = Friend.objects.filter(id=friend_id,me__user=request.user)
            friend_ids = list(qs.values_list('id', flat=True))
            qs.delete()
            cleanup_friends_external_state(friend_ids)
            return Response({
                'result':'success',
            })


        except (KeyError, ValueError, TypeError, DatabaseError):
            return Response({
                'result':'系统异常，请稍后再试'
            })