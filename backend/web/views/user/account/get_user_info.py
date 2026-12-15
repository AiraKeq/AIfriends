from django.db import DatabaseError
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated

from web.models.user import UserProfile
from web.views.user.profile.backgrounds import serialize_user_backgrounds


class GetUserInfoView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self,request):
        try:
            user = request.user
            user_profile = UserProfile.objects.get(user=user)
            return Response({
                'result':'success',
                'user_id':user.id,
                'username':user.username,
                'photo': request.build_absolute_uri(user_profile.photo.url),
                'space_background': (
                    request.build_absolute_uri(user_profile.space_background.url)
                    if user_profile.space_background
                    else ''
                ),
                'space_bg_mode': user_profile.space_bg_mode,
                'space_bg_pos_y': user_profile.space_bg_pos_y,
                'space_bg_opacity': user_profile.space_bg_opacity,
                'backgrounds': serialize_user_backgrounds(user_profile, request),
                'profile':user_profile.profile,
                'show_following': user_profile.show_following,
                'show_followers': user_profile.show_followers,
            })
        except (UserProfile.DoesNotExist, ValueError, DatabaseError):
            return Response({
                'result': '系统异常，请稍后重试'
            })