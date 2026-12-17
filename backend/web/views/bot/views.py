import hmac

from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction
from django.utils.timezone import localtime, now
from rest_framework import status as http_status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from web.models.character import Character
from web.models.friend import Friend
from web.models.notification import notify_qq_binding_review
from web.models.qq import QQBindCode, QQBinding
from web.models.user import UserProfile
from web.views.friend.memory_manage import clear_friend_summary
from web.views.friend.message.chat.service import (
    resume_bot_chat,
    run_bot_chat,
    synthesize_wav_base64,
)


def _check_bot_secret(request):
    expected = settings.BOT_API_SECRET
    provided = (request.headers.get('X-Bot-Secret') or '').strip()
    if not expected:
        return Response(
            {'result': 'error', 'message': '服务端未配置 BOT_API_SECRET'},
            status=http_status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    if not provided or not hmac.compare_digest(provided, expected):
        return Response(
            {'result': 'unauthorized', 'message': 'Bot 鉴权失败'},
            status=http_status.HTTP_403_FORBIDDEN,
        )
    return None


def _bind_page_url() -> str:
    base = (getattr(settings, 'PUBLIC_WEB_URL', '') or 'https://lorrie.ltd').strip().rstrip('/')
    return f'{base}/user/profile/'


def _get_approved_binding(qq_id: str):
    if not qq_id:
        return None, Response(
            {'result': 'bad_request', 'message': '缺少 qq_id'},
            status=http_status.HTTP_400_BAD_REQUEST,
        )

    binding = QQBinding.objects.select_related(
        'user_profile__user',
        'active_friend__character',
    ).filter(qq_id=qq_id).first()

    if binding is None:
        bind_url = _bind_page_url()
        return None, Response(
            {
                'result': 'forbidden',
                'status': 'unbound',
                'message': (
                    '你尚未绑定 AIFriends 账号，暂不能在 QQ 私聊使用。\n'
                    f'请先前往网站生成绑定码：{bind_url}\n'
                    '（登录后在「编辑资料 -> QQ 机器人绑定」点击「生成绑定码」），然后私聊发送：\n'
                    '/绑定 <绑定码>\n'
                    '（或发送 /绑定 <用户名> <密码>）\n'
                    '提交后等待管理员审核通过即可使用；未通过前请使用网页端。'
                ),
            },
            status=http_status.HTTP_403_FORBIDDEN,
        )

    if binding.status == QQBinding.STATUS_PENDING:
        return None, Response(
            {
                'result': 'forbidden',
                'status': 'pending',
                'message': '你的 QQ 私聊绑定申请正在等待管理员审核，审核通过前请先使用 AIFriends 网页端。',
            },
            status=http_status.HTTP_403_FORBIDDEN,
        )

    if binding.status in (QQBinding.STATUS_REJECTED, QQBinding.STATUS_REVOKED):
        return None, Response(
            {
                'result': 'forbidden',
                'status': binding.status,
                'message': (
                    f'当前 QQ 私聊权限未获通过或已停用，请先使用网页端（{_bind_page_url()}），'
                    '或前往生成新绑定码后重新发起 /绑定 申请。'
                ),
            },
            status=http_status.HTTP_403_FORBIDDEN,
        )

    return binding, None


DEFAULT_QQ_CHARACTER_NAME = '大肥鱼'


def _find_preferred_character(preferred_name: str = DEFAULT_QQ_CHARACTER_NAME) -> Character | None:
    return (
        Character.objects.filter(name=preferred_name).order_by('id').first()
        or Character.objects.filter(name__icontains=preferred_name).order_by('id').first()
    )


def _assign_default_friend(binding: QQBinding) -> Friend | None:
    if binding.active_friend and binding.active_friend.me_id == binding.user_profile_id:
        return binding.active_friend
    preferred = _find_preferred_character()
    if preferred is None:
        return _resolve_active_friend(binding)
    friend, _ = Friend.objects.get_or_create(me=binding.user_profile, character=preferred)
    binding.active_friend = friend
    binding.update_time = now()
    binding.save(update_fields=['active_friend', 'update_time'])
    return friend


def _resolve_active_friend(binding: QQBinding) -> Friend | None:
    if binding.active_friend and binding.active_friend.me_id == binding.user_profile_id:
        return binding.active_friend

    friend = Friend.objects.select_related('character').filter(
        me=binding.user_profile,
    ).order_by('-update_time').first()

    if friend is None:
        default_char = (
            _find_preferred_character()
            or Character.objects.filter(author=binding.user_profile).order_by('id').first()
            or Character.objects.order_by('id').first()
        )
        if default_char is None:
            return None
        friend = Friend.objects.create(me=binding.user_profile, character=default_char)

    binding.active_friend = friend
    binding.update_time = now()
    binding.save(update_fields=['active_friend', 'update_time'])
    return friend


class BotBaseAPIView(APIView):
    permission_classes = [AllowAny]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        err = _check_bot_secret(request)
        if err is not None:
            self._auth_error = err
        else:
            self._auth_error = None

    def dispatch(self, request, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs
        request = self.initialize_request(request, *args, **kwargs)
        self.request = request
        self.headers = self.default_response_headers
        try:
            self.initial(request, *args, **kwargs)
            if self._auth_error is not None:
                response = self._auth_error
            else:
                handler = getattr(self, request.method.lower(), self.http_method_not_allowed)
                response = handler(request, *args, **kwargs)
        except Exception as exc:
            response = self.handle_exception(exc)
        self.response = self.finalize_response(request, response, *args, **kwargs)
        return self.response


class BotBindApplyView(BotBaseAPIView):
    """POST /api/bot/bind/apply/

    校验用户确实拥有 AIFriends 账号（一次性绑定码或账号密码校验），
    通过后将绑定记录置为 pending，等待管理员审核。
    """

    def post(self, request):
        qq_id = str(request.data.get('qq_id') or '').strip()
        code = (request.data.get('code') or '').strip().upper()
        username = (request.data.get('username') or '').strip()
        password = request.data.get('password') or ''

        if not qq_id:
            return Response({'result': 'error', 'message': '缺少 qq_id'}, status=400)

        with transaction.atomic():
            bind_code_obj = None
            if code:
                bind_code_obj = QQBindCode.objects.select_for_update().select_related(
                    'user_profile__user'
                ).filter(code=code).first()
                if not bind_code_obj or not bind_code_obj.is_valid():
                    return Response(
                        {'result': 'error', 'message': f'绑定码无效或已过期，请前往 {_bind_page_url()} 重新生成。'},
                        status=400,
                    )
                user_profile = bind_code_obj.user_profile
                verify_method = QQBinding.VERIFY_CODE
            elif username and password:
                user = User.objects.filter(username=username).first()
                if not user or not user.check_password(password):
                    return Response(
                        {'result': 'error', 'message': '用户名或密码错误，请确认已在 AIFriends 网站注册。'},
                        status=400,
                    )
                user_profile, _ = UserProfile.objects.get_or_create(user=user)
                verify_method = QQBinding.VERIFY_PASSWORD
            else:
                return Response(
                    {
                        'result': 'error',
                        'message': (
                            f'请先前往 {_bind_page_url()} 生成绑定码并发送：/绑定 <绑定码>\n'
                            '（或发送 /绑定 <用户名> <密码>）。'
                        ),
                    },
                    status=400,
                )

            existing_by_user = QQBinding.objects.filter(user_profile=user_profile).first()
            if existing_by_user and existing_by_user.qq_id != qq_id:
                if existing_by_user.status in (QQBinding.STATUS_APPROVED, QQBinding.STATUS_PENDING):
                    return Response(
                        {
                            'result': 'error',
                            'message': f'账号 {user_profile.user.username} 已绑定或正在申请绑定其他 QQ 号，请先前往 {_bind_page_url()} 解绑。',
                        },
                        status=400,
                    )
                existing_by_user.delete()

            existing_by_qq = QQBinding.objects.filter(qq_id=qq_id).first()
            if existing_by_qq and existing_by_qq.user_profile_id != user_profile.id:
                if existing_by_qq.status == QQBinding.STATUS_APPROVED:
                    return Response(
                        {'result': 'error', 'message': '当前 QQ 已绑定其他 AIFriends 账号。'},
                        status=400,
                    )
                existing_by_qq.delete()

            binding = QQBinding.objects.filter(qq_id=qq_id, user_profile=user_profile).first()
            if binding and binding.status == QQBinding.STATUS_APPROVED:
                active_friend = _resolve_active_friend(binding)
                return Response({
                    'result': 'already_approved',
                    'status': binding.status,
                    'username': user_profile.user.username,
                    'qq_id': qq_id,
                    'active_character': active_friend.character.name if active_friend else None,
                    'message': f'你的 QQ 已通过审核并绑定账号 {user_profile.user.username}，可以直接开始聊天。',
                })

            current = now()
            if binding is None:
                binding = QQBinding.objects.create(
                    qq_id=qq_id,
                    user_profile=user_profile,
                    status=QQBinding.STATUS_PENDING,
                    verify_method=verify_method,
                    create_time=current,
                    update_time=current,
                )
            else:
                binding.status = QQBinding.STATUS_PENDING
                binding.verify_method = verify_method
                binding.reviewed_at = None
                binding.review_note = ''
                binding.update_time = current
                binding.save(
                    update_fields=['status', 'verify_method', 'reviewed_at', 'review_note', 'update_time']
                )

            if bind_code_obj is not None:
                bind_code_obj.used_at = current
                bind_code_obj.save(update_fields=['used_at'])

        return Response({
            'result': 'success',
            'status': binding.status,
            'verify_method': binding.get_verify_method_display(),
            'username': user_profile.user.username,
            'qq_id': qq_id,
            'message': (
                f'账号校验通过（{user_profile.user.username}），已提交 QQ 私聊使用申请，'
                '请等待管理员审核通过。'
            ),
        })


class BotAdminReviewView(BotBaseAPIView):
    """POST /api/bot/admin/review/ — 管理员通过 QQ 指令审批绑定申请。"""

    def post(self, request):
        admin_qq_id = str(request.data.get('admin_qq_id') or '').strip()
        if not admin_qq_id or admin_qq_id not in settings.ADMIN_QQ_IDS:
            return Response(
                {'result': 'forbidden', 'message': '仅管理员 QQ 可执行审批操作。'},
                status=http_status.HTTP_403_FORBIDDEN,
            )

        action = (request.data.get('action') or '').strip().lower()
        target_qq_id = str(request.data.get('target_qq_id') or '').strip()
        note = (request.data.get('note') or '').strip()[:255]

        if action == 'list_pending':
            pending_items = QQBinding.objects.select_related('user_profile__user').filter(
                status=QQBinding.STATUS_PENDING
            ).order_by('create_time')
            return Response({
                'result': 'success',
                'pending': [
                    {
                        'qq_id': item.qq_id,
                        'username': item.user_profile.user.username,
                        'verify_method': item.get_verify_method_display(),
                        'create_time': localtime(item.create_time).strftime('%Y-%m-%d %H:%M:%S'),
                    }
                    for item in pending_items
                ],
            })

        status_map = {
            'approve': QQBinding.STATUS_APPROVED,
            'reject': QQBinding.STATUS_REJECTED,
            'revoke': QQBinding.STATUS_REVOKED,
        }
        if action not in status_map or not target_qq_id:
            return Response({'result': 'error', 'message': '无效的审批指令或缺少目标 QQ 号'}, status=400)

        binding = QQBinding.objects.select_related('user_profile__user').filter(
            qq_id=target_qq_id
        ).first()
        if binding is None:
            return Response({'result': 'error', 'message': f'未找到 QQ {target_qq_id} 的绑定记录'}, status=404)

        prev_status = binding.status
        current = now()
        binding.status = status_map[action]
        binding.reviewed_at = current
        binding.review_note = note
        binding.update_time = current
        binding.save(update_fields=['status', 'reviewed_at', 'review_note', 'update_time'])

        active_friend = None
        if action == 'approve':
            if binding.verify_method == QQBinding.VERIFY_CODE:
                active_friend = _assign_default_friend(binding)
            else:
                active_friend = _resolve_active_friend(binding)

        if binding.status != prev_status:
            notify_qq_binding_review(binding, status=binding.status, note=note)

        return Response({
            'result': 'success',
            'qq_id': binding.qq_id,
            'username': binding.user_profile.user.username,
            'status': binding.status,
            'status_display': binding.get_status_display(),
            'active_character': active_friend.character.name if active_friend else None,
        })


class BotStatusView(BotBaseAPIView):
    """GET /api/bot/status/?qq_id=..."""

    def get(self, request):
        qq_id = str(request.query_params.get('qq_id') or '').strip()
        binding, err = _get_approved_binding(qq_id)
        if err is not None:
            return err

        friend = _resolve_active_friend(binding)
        return Response({
            'result': 'success',
            'qq_id': binding.qq_id,
            'username': binding.user_profile.user.username,
            'status': binding.status,
            'tts_enabled': binding.tts_enabled,
            'active_character': friend.character.name if friend else None,
            'friend_id': friend.id if friend else None,
        })


class BotCharactersView(BotBaseAPIView):
    """GET /api/bot/characters/?qq_id=..."""

    def get(self, request):
        qq_id = str(request.query_params.get('qq_id') or '').strip()
        binding, err = _get_approved_binding(qq_id)
        if err is not None:
            return err

        active_friend = _resolve_active_friend(binding)
        active_char_id = active_friend.character_id if active_friend else None
        friend_char_ids = set(
            Friend.objects.filter(me=binding.user_profile).values_list('character_id', flat=True)
        )

        characters = Character.objects.select_related('author__user').order_by('-id')[:30]
        return Response({
            'result': 'success',
            'active_character_id': active_char_id,
            'characters': [
                {
                    'id': char.id,
                    'name': char.name,
                    'author': char.author.user.username,
                    'is_friend': char.id in friend_char_ids,
                    'is_active': char.id == active_char_id,
                }
                for char in characters
            ],
        })


class BotSwitchCharacterView(BotBaseAPIView):
    """POST /api/bot/switch/  {qq_id, target}"""

    def post(self, request):
        qq_id = str(request.data.get('qq_id') or '').strip()
        binding, err = _get_approved_binding(qq_id)
        if err is not None:
            return err

        target = str(request.data.get('target') or '').strip()
        if not target:
            return Response({'result': 'error', 'message': '请指定角色 ID 或名称'}, status=400)

        character = None
        if target.isdigit():
            character = Character.objects.filter(pk=int(target)).first()
        if character is None:
            character = Character.objects.filter(name=target).first()
        if character is None:
            character = Character.objects.filter(name__icontains=target).order_by('id').first()
        if character is None:
            return Response({'result': 'error', 'message': f'未找到匹配的角色：{target}'}, status=404)

        friend, _ = Friend.objects.get_or_create(
            me=binding.user_profile,
            character=character,
        )
        binding.active_friend = friend
        binding.update_time = now()
        binding.save(update_fields=['active_friend', 'update_time'])

        return Response({
            'result': 'success',
            'friend_id': friend.id,
            'character_id': character.id,
            'character_name': character.name,
        })


class BotMemoryView(BotBaseAPIView):
    """POST /api/bot/memory/  {qq_id, action: 'get'|'clear'}"""

    def post(self, request):
        qq_id = str(request.data.get('qq_id') or '').strip()
        binding, err = _get_approved_binding(qq_id)
        if err is not None:
            return err

        friend = _resolve_active_friend(binding)
        if friend is None:
            return Response({'result': 'error', 'message': '当前没有可用角色，请先在网站创建角色。'}, status=400)

        action = (request.data.get('action') or 'get').strip().lower()
        if action == 'clear':
            target = (request.data.get('target') or 'memory').strip().lower()
            if target not in ('memory', 'summary', 'all'):
                return Response({'result': 'error', 'message': '不支持的清空目标'}, status=400)
            if target in ('summary', 'all'):
                clear_friend_summary(friend, clear_memory=target == 'all')
            else:
                friend.memory = ''
                friend.update_time = now()
                friend.save(update_fields=['memory', 'update_time'])
            return Response({
                'result': 'success',
                'character_name': friend.character.name,
                'memory': friend.memory or '',
                'session_summary': friend.session_summary or '',
                'message': f'已清空与「{friend.character.name}」的长期记忆。',
            })

        return Response({
            'result': 'success',
            'character_name': friend.character.name,
            'memory': friend.memory or '暂无长期记忆',
            'session_summary': friend.session_summary or '暂无对话摘要',
        })


class BotTTSToggleView(BotBaseAPIView):
    """POST /api/bot/tts/  {qq_id, enabled}"""

    def post(self, request):
        qq_id = str(request.data.get('qq_id') or '').strip()
        binding, err = _get_approved_binding(qq_id)
        if err is not None:
            return err

        raw_enabled = request.data.get('enabled')
        if isinstance(raw_enabled, bool):
            enabled = raw_enabled
        else:
            enabled = str(raw_enabled).strip().lower() in ('1', 'true', 'yes', 'on')

        binding.tts_enabled = enabled
        binding.update_time = now()
        binding.save(update_fields=['tts_enabled', 'update_time'])
        return Response({'result': 'success', 'tts_enabled': binding.tts_enabled})


class BotChatView(BotBaseAPIView):
    """POST /api/bot/chat/  {qq_id, message}"""

    def post(self, request):
        qq_id = str(request.data.get('qq_id') or '').strip()
        binding, err = _get_approved_binding(qq_id)
        if err is not None:
            return err

        message = (request.data.get('message') or '').strip()
        if not message:
            return Response({'result': 'error', 'message': '消息不能为空'}, status=400)

        friend = _resolve_active_friend(binding)
        if friend is None:
            return Response(
                {'result': 'error', 'message': '网站内暂无可用角色，请先去 AIFriends 网页创建角色。'},
                status=400,
            )

        res = run_bot_chat(friend, message)
        audio_b64 = None
        if binding.tts_enabled and res['content'] and not res['interrupt']:
            audio_b64 = synthesize_wav_base64(res['content'], friend)

        return Response({
            'result': 'success',
            'friend_id': friend.id,
            'character_name': friend.character.name,
            'content': res['content'],
            'interrupt': res['interrupt'],
            'usage': res['usage'],
            'audio_base64': audio_b64,
        })


class BotChatResumeView(BotBaseAPIView):
    """POST /api/bot/chat/resume/  {qq_id, approve}"""

    def post(self, request):
        qq_id = str(request.data.get('qq_id') or '').strip()
        binding, err = _get_approved_binding(qq_id)
        if err is not None:
            return err

        friend = _resolve_active_friend(binding)
        if friend is None:
            return Response({'result': 'error', 'message': '当前没有可用角色'}, status=400)

        raw_approve = request.data.get('approve')
        approve = (
            raw_approve
            if isinstance(raw_approve, bool)
            else str(raw_approve).strip().lower() in ('1', 'true', 'yes', 'on')
        )

        res = resume_bot_chat(friend, approve)
        if res.get('error'):
            return Response({'result': 'error', 'message': res['error']}, status=409)
        audio_b64 = None
        if binding.tts_enabled and res['content'] and not res['interrupt']:
            audio_b64 = synthesize_wav_base64(res['content'], friend)

        return Response({
            'result': 'success',
            'friend_id': friend.id,
            'character_name': friend.character.name,
            'content': res['content'],
            'interrupt': res['interrupt'],
            'audio_base64': audio_b64,
        })
