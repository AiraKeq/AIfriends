from django.db import transaction
from django.utils.timezone import now
from rest_framework import status as http_status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.models.user import UserProfile
from web.views.utils.photo import remove_old_photo


class UpdateSpaceBackgroundView(APIView):
    """上传、调整显示（位置与淡化比例）或重置当前登录用户的个人空间背景图。"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
        reset = str(request.data.get('reset') or '').strip().lower() in ('1', 'true', 'yes')
        background = request.FILES.get('background_image')

        raw_pos_y = request.data.get('pos_y')
        try:
            pos_y = max(0, min(100, int(raw_pos_y))) if raw_pos_y is not None else user_profile.space_bg_pos_y
        except (TypeError, ValueError):
            pos_y = user_profile.space_bg_pos_y

        raw_opacity = request.data.get('opacity')
        try:
            opacity = (
                max(10, min(100, int(raw_opacity)))
                if raw_opacity is not None
                else user_profile.space_bg_opacity
            )
        except (TypeError, ValueError):
            opacity = user_profile.space_bg_opacity

        has_adjust = 'pos_y' in request.data or 'opacity' in request.data or 'mode' in request.data
        if not reset and not background and not (has_adjust and user_profile.space_background):
            return Response(
                {'result': '请上传背景图片'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        old_bg = user_profile.space_background if (background or reset) and user_profile.space_background else None
        with transaction.atomic():
            update_fields = ['space_bg_mode', 'space_bg_pos_y', 'space_bg_opacity', 'update_time']
            if reset:
                user_profile.space_background = None
                user_profile.space_bg_mode = 'cover'
                user_profile.space_bg_pos_y = 50
                user_profile.space_bg_opacity = 30
                update_fields.append('space_background')
            else:
                if background:
                    user_profile.space_background = background
                    update_fields.append('space_background')
                user_profile.space_bg_mode = 'cover'
                user_profile.space_bg_pos_y = pos_y
                user_profile.space_bg_opacity = opacity

            user_profile.update_time = now()
            user_profile.save(update_fields=update_fields)

            if old_bg:
                transaction.on_commit(lambda: remove_old_photo(old_bg))

        return Response({
            'result': 'success',
            'space_background': (
                request.build_absolute_uri(user_profile.space_background.url)
                if user_profile.space_background
                else ''
            ),
            'space_bg_mode': user_profile.space_bg_mode,
            'space_bg_pos_y': user_profile.space_bg_pos_y,
            'space_bg_opacity': user_profile.space_bg_opacity,
        })
