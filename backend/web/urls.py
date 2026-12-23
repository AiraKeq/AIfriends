from django.urls import path, re_path

from web.views.friend.get_list import GetlistFriendView
from web.views.friend.get_or_create import GetOrCreateFriendView
from web.views.friend.memory_manage import FriendMemoryView
from web.views.friend.remove import RemoveFriendView
from web.views.friend.message.chat.chat import MessageCancelView, MessageChatView, MessageResumeView
from web.views.friend.message.asr.asr import ASRView
from web.views.friend.message.get_history import GetHistoryView
from web.views.homepage.index import HomepageIndexView
from web.views.message.views import (
    DirectMessageClearView,
    DirectMessageConversationsView,
    DirectMessageHistoryView,
    DirectMessageReportView,
    DirectMessageSendView,
    DirectMessageSettingView,
    DirectMessageUnreadCountView,
)
from web.views.notification.views import (
    NotificationListView,
    NotificationMarkReadView,
    NotificationRemoveView,
    NotificationSendView,
    NotificationUnreadCountView,
)
from web.views.create.character.create import CreateCharacterView
from web.views.create.character.get_list import GetListCharacterView
from web.views.create.character.get_single import GetSingleCharacterView
from web.views.create.character.persona_preview import PersonaSpecPreviewView
from web.views.create.character.remove import RemoveCharacterView
from web.views.create.character.update import UpdateCharacterView
from web.views.create.character.voice.get_list import GetVoiceListView
from web.views.create.character.voice.custom.create_voice import CreateVoiceView
from web.views.create.character.voice.custom.list_voice import ListVoiceView
from web.views.create.character.voice.custom.delete_voice import DeleteVoiceView

from web.views.health import health
from web.views.index import index
from web.views.demo import DemoStartView
from web.views.user.account.get_user_info import GetUserInfoView
from web.views.user.account.login import LoginViews
from web.views.user.account.logout import LogoutView
from web.views.user.account.refresh_token import RefreshTokenViews
from web.views.user.account.register import RegisterView
from web.views.user.account.captcha import RegistrationCaptchaView
from web.views.user.follow import FollowListView, FollowToggleView, UserPrivacyView
from web.views.user.profile.backgrounds import UserBackgroundsView
from web.views.user.profile.space_background import UpdateSpaceBackgroundView
from web.views.user.profile.update import UpdateProfileView
from web.views.user.qq_binding import (
    QQBindingGenerateCodeView,
    QQBindingStatusView,
    QQBindingUnbindView,
)
from web.views.user.security.views import (
    AccountSecurityStatusView,
    BindQQEmailView,
    ChangePasswordView,
    ResetPasswordByEmailView,
    SendEmailVerificationCodeView,
    SendResetPasswordCodeView,
)
from web.views.bot.views import (
    BotAdminReviewView,
    BotBindApplyView,
    BotCharactersView,
    BotChatResumeView,
    BotChatView,
    BotMemoryView,
    BotStatusView,
    BotSwitchCharacterView,
    BotTTSToggleView,
)
from web.views.knowledge.views import (
    CharacterKnowledgeScopeView,
    KnowledgeDocumentContentView,
    KnowledgeDocumentDeleteView,
    KnowledgeDocumentDownloadView,
    KnowledgeDocumentListView,
    KnowledgeDocumentRollbackView,
    KnowledgeDocumentUploadView,
    ObservabilityOverviewView,
)

urlpatterns = [
    path('api/user/account/login/', LoginViews.as_view()),
    path('api/user/account/logout/', LogoutView.as_view()),
    path('api/user/account/register/', RegisterView.as_view()),
    path('api/user/account/captcha/', RegistrationCaptchaView.as_view()),
    path('api/user/account/refresh_token/', RefreshTokenViews.as_view()),
    path('api/user/account/get_user_info/', GetUserInfoView.as_view()),
    path('api/user/profile/update/', UpdateProfileView.as_view()),
    path('api/user/profile/space_background/', UpdateSpaceBackgroundView.as_view()),
    path('api/user/backgrounds/', UserBackgroundsView.as_view()),
    path('api/user/privacy/', UserPrivacyView.as_view()),
    path('api/user/follow/toggle/', FollowToggleView.as_view()),
    path('api/user/follow/list/', FollowListView.as_view()),
    path('api/user/qq_binding/status/', QQBindingStatusView.as_view()),
    path('api/user/qq_binding/code/', QQBindingGenerateCodeView.as_view()),
    path('api/user/qq_binding/unbind/', QQBindingUnbindView.as_view()),
    path('api/user/security/status/', AccountSecurityStatusView.as_view()),
    path('api/user/security/send_code/', SendEmailVerificationCodeView.as_view()),
    path('api/user/security/bind_email/', BindQQEmailView.as_view()),
    path('api/user/security/change_password/', ChangePasswordView.as_view()),
    path('api/user/security/forgot_password/send_code/', SendResetPasswordCodeView.as_view()),
    path('api/user/security/forgot_password/reset/', ResetPasswordByEmailView.as_view()),

    path('api/bot/bind/apply/', BotBindApplyView.as_view()),
    path('api/bot/admin/review/', BotAdminReviewView.as_view()),
    path('api/bot/status/', BotStatusView.as_view()),
    path('api/bot/characters/', BotCharactersView.as_view()),
    path('api/bot/switch/', BotSwitchCharacterView.as_view()),
    path('api/bot/memory/', BotMemoryView.as_view()),
    path('api/bot/tts/', BotTTSToggleView.as_view()),
    path('api/bot/chat/', BotChatView.as_view()),
    path('api/bot/chat/resume/', BotChatResumeView.as_view()),

    path('api/create/character/create/', CreateCharacterView.as_view()),
    # ★ 这里之前错绑成 UpdateProfileView,编辑角色会直接去改用户资料
    path('api/create/character/update/', UpdateCharacterView.as_view()),
    path('api/create/character/remove/', RemoveCharacterView.as_view()),
    path('api/create/character/get_single/', GetSingleCharacterView.as_view()),
    path('api/create/character/get_list/', GetListCharacterView.as_view()),
    path('api/create/character/persona_preview/', PersonaSpecPreviewView.as_view()),
    path('api/create/character/voice/get_list/', GetVoiceListView.as_view()),
    path('api/create/character/voice/custom/create/', CreateVoiceView.as_view()),
    path('api/create/character/voice/custom/list/', ListVoiceView.as_view()),
    path('api/create/character/voice/custom/delete/', DeleteVoiceView.as_view()),

    path('api/homepage/index/',HomepageIndexView.as_view()),
    path('api/health/', health),
    path('api/demo/start/', DemoStartView.as_view()),

    path('api/friend/get_or_create/',GetOrCreateFriendView.as_view()),
    path('api/friend/remove/',RemoveFriendView.as_view()),
    path('api/friend/get_list/',GetlistFriendView.as_view()),
    path('api/friend/memory/', FriendMemoryView.as_view()),
    path('api/friend/message/chat/',MessageChatView.as_view()),
    path('api/friend/message/chat/resume/',MessageResumeView.as_view()),
    path('api/friend/message/chat/cancel/',MessageCancelView.as_view()),
    path('api/friend/message/asr/asr/',ASRView.as_view()),
    path('api/friend/message/get_history/',GetHistoryView.as_view()),

    path('api/notification/unread_count/', NotificationUnreadCountView.as_view()),
    path('api/notification/get_list/', NotificationListView.as_view()),
    path('api/notification/read/', NotificationMarkReadView.as_view()),
    path('api/notification/remove/', NotificationRemoveView.as_view()),
    path('api/notification/send/', NotificationSendView.as_view()),

    path('api/message/unread_count/', DirectMessageUnreadCountView.as_view()),
    path('api/message/conversations/', DirectMessageConversationsView.as_view()),
    path('api/message/history/', DirectMessageHistoryView.as_view()),
    path('api/message/send/', DirectMessageSendView.as_view()),
    path('api/message/setting/', DirectMessageSettingView.as_view()),
    path('api/message/clear/', DirectMessageClearView.as_view()),
    path('api/message/report/', DirectMessageReportView.as_view()),

    path('api/knowledge/documents/', KnowledgeDocumentListView.as_view()),
    path('api/knowledge/documents/<int:document_id>/content/', KnowledgeDocumentContentView.as_view()),
    path('api/knowledge/documents/<int:document_id>/download/', KnowledgeDocumentDownloadView.as_view()),
    path('api/knowledge/documents/upload/', KnowledgeDocumentUploadView.as_view()),
    path('api/knowledge/documents/rollback/', KnowledgeDocumentRollbackView.as_view()),
    path('api/knowledge/documents/delete/', KnowledgeDocumentDeleteView.as_view()),
    path('api/knowledge/characters/scope/', CharacterKnowledgeScopeView.as_view()),
    path('api/observability/overview/', ObservabilityOverviewView.as_view()),

    path('', index),

    # 管理后台交给 Django，前端兜底不要接住 /admin。
    re_path(r'^(?!admin(?:/|$)|media/|static/|assets/).*$', index),
]
