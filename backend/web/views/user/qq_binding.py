from django.utils.timezone import localtime
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from web.models.qq import QQBindCode, QQBinding
from web.models.user import UserProfile


def _serialize_binding(user_profile: UserProfile) -> dict:
    """绑定码是给当前登录用户拿到 QQ 侧发送 /绑定 的自助凭据；只返回给本人，并另行限频。"""
    binding = QQBinding.objects.filter(user_profile=user_profile).select_related(
        'active_friend__character'
    ).first()
    active_code = QQBindCode.objects.filter(
        user_profile=user_profile,
        used_at__isnull=True,
    ).order_by('-create_time').first()
    if active_code and not active_code.is_valid():
        active_code = None

    return {
        'result': 'success',
        'binding': {
            'qq_id': binding.qq_id,
            'status': binding.status,
            'status_display': binding.get_status_display(),
            'tts_enabled': binding.tts_enabled,
            'active_character': (
                binding.active_friend.character.name
                if binding.active_friend and binding.active_friend.character
                else None
            ),
            'update_time': localtime(binding.update_time).strftime('%Y-%m-%d %H:%M:%S'),
        } if binding else None,
        'bind_code': {
            'code': active_code.code,
            'expires_at': localtime(active_code.expires_at).strftime('%Y-%m-%d %H:%M:%S'),
        } if active_code else None,
    }


class QQBindingStatusView(APIView):
    """查询当前登录用户的 QQ 绑定与一次性绑定码状态。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user_profile = UserProfile.objects.get(user=request.user)
        return Response(_serialize_binding(user_profile))


class QQBindingGenerateCodeView(APIView):
    """在网站个人页生成 10 分钟有效的一次性 QQ 绑定码。

    绑定码必须由本人拿给 QQ 机器人消费，因此响应体返回 code 是设计的一部分；
    安全性依赖登录态、短有效期、一次性消费与生成接口限频。
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        user_profile = UserProfile.objects.get(user=request.user)
        existing = QQBinding.objects.filter(user_profile=user_profile).first()
        if existing and existing.status == QQBinding.STATUS_APPROVED:
            return Response({
                'result': f'当前账号已绑定 QQ（{existing.qq_id}），如需换绑请先解绑',
            })

        bind_code = QQBindCode.generate_for_user(user_profile, ttl_minutes=10)
        return Response({
            'result': 'success',
            'code': bind_code.code,
            'expires_at': localtime(bind_code.expires_at).strftime('%Y-%m-%d %H:%M:%S'),
        })


class QQBindingUnbindView(APIView):
    """用户主动解除自己账号与 QQ 的绑定。"""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        user_profile = UserProfile.objects.get(user=request.user)
        deleted, _ = QQBinding.objects.filter(user_profile=user_profile).delete()
        QQBindCode.objects.filter(user_profile=user_profile).delete()
        if not deleted:
            return Response({'result': '当前账号尚未绑定 QQ'})
        return Response({'result': 'success'})
