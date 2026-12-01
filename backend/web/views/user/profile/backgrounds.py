import re

from django.db import transaction
from django.utils.timezone import now
from rest_framework import status as http_status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.models.user import UserBackground, UserProfile
from web.views.utils.photo import remove_old_photo

_PAGE_KEY_RE = re.compile(r'^[a-z0-9_-]{1,64}$')


def serialize_user_backgrounds(user_profile: UserProfile, request) -> dict:
    """将用户的全局背景及所有页面独立背景序列化为以 page_key 为键的字典。"""
    rows = UserBackground.objects.filter(user_profile=user_profile)
    result = {}
    for item in rows:
        if not item.image:
            continue
        result[item.page_key] = {
            'page_key': item.page_key,
            'image': request.build_absolute_uri(item.image.url),
            'pos_y': item.pos_y,
            'opacity': item.opacity,
        }
    return result


class UserBackgroundsView(APIView):
    """查询、设置、调整或清除用户的全局背景与单页面独立背景。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
        return Response({
            'result': 'success',
            'backgrounds': serialize_user_backgrounds(user_profile, request),
        })

    def post(self, request):
        user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
        page_key = (request.data.get('page_key') or UserBackground.SCOPE_GLOBAL).strip().lower()
        if not _PAGE_KEY_RE.match(page_key):
            return Response(
                {'result': '无效的页面标识'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        reset = str(request.data.get('reset') or '').strip().lower() in ('1', 'true', 'yes')
        image = request.FILES.get('background_image')

        existing = UserBackground.objects.filter(
            user_profile=user_profile,
            page_key=page_key,
        ).first()

        if reset:
            if existing:
                old_img = existing.image
                with transaction.atomic():
                    existing.delete()
                    if old_img:
                        transaction.on_commit(lambda: remove_old_photo(old_img))
            return Response({
                'result': 'success',
                'backgrounds': serialize_user_backgrounds(user_profile, request),
            })

        raw_pos_y = request.data.get('pos_y')
        try:
            pos_y = max(0, min(100, int(raw_pos_y))) if raw_pos_y is not None else (existing.pos_y if existing else 50)
        except (TypeError, ValueError):
            pos_y = existing.pos_y if existing else 50

        raw_opacity = request.data.get('opacity')
        try:
            opacity = (
                max(10, min(100, int(raw_opacity)))
                if raw_opacity is not None
                else (existing.opacity if existing else 30)
            )
        except (TypeError, ValueError):
            opacity = existing.opacity if existing else 30

        if not image and existing is None:
            return Response(
                {'result': '请上传背景图片'},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        old_img = existing.image if (image and existing and existing.image) else None
        with transaction.atomic():
            if existing is None:
                UserBackground.objects.create(
                    user_profile=user_profile,
                    page_key=page_key,
                    image=image,
                    pos_y=pos_y,
                    opacity=opacity,
                    update_time=now(),
                )
            else:
                update_fields = ['pos_y', 'opacity', 'update_time']
                if image:
                    existing.image = image
                    update_fields.append('image')
                existing.pos_y = pos_y
                existing.opacity = opacity
                existing.update_time = now()
                existing.save(update_fields=update_fields)

            if old_img:
                transaction.on_commit(lambda: remove_old_photo(old_img))

        return Response({
            'result': 'success',
            'backgrounds': serialize_user_backgrounds(user_profile, request),
        })
