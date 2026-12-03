from django.contrib import admin
from django.utils.timezone import now
from web.models.user import EmailVerificationCode, UserBackground, UserProfile
from web.models.character import Character
from web.models.direct_message import DirectMessage, DirectMessageConversationSetting, DirectMessageReport
from web.models.follow import UserFollow
from web.models.friend import Friend, FriendMessage
from web.models.notification import Notification, SystemAnnouncement, notify_qq_binding_review
from web.models.prompt import SystemPrompt
from web.models.qq import QQBindCode, QQBinding


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'qq_email', 'show_following', 'show_followers', 'update_time')
    raw_id_fields = ('user',)    # 逗号千万别删


@admin.register(EmailVerificationCode)
class EmailVerificationCodeAdmin(admin.ModelAdmin):
    list_display = ('user_profile', 'email', 'purpose', 'code', 'attempts', 'is_used', 'expires_at')
    list_filter = ('purpose', 'is_used')
    raw_id_fields = ('user_profile',)


@admin.register(UserBackground)
class UserBackgroundAdmin(admin.ModelAdmin):
    list_display = ('user_profile', 'page_key', 'opacity', 'pos_y', 'update_time')
    list_filter = ('page_key',)
    raw_id_fields = ('user_profile',)


@admin.register(UserFollow)
class UserFollowAdmin(admin.ModelAdmin):
    list_display = ('follower', 'following', 'create_time')
    raw_id_fields = ('follower', 'following')


@admin.register(DirectMessage)
class DirectMessageAdmin(admin.ModelAdmin):
    list_display = ('sender', 'receiver', 'content', 'is_read', 'create_time')
    list_filter = ('is_read',)
    search_fields = ('content', 'sender__user__username', 'receiver__user__username')
    raw_id_fields = ('sender', 'receiver')


@admin.register(DirectMessageConversationSetting)
class DirectMessageConversationSettingAdmin(admin.ModelAdmin):
    list_display = ('owner', 'peer', 'is_muted', 'is_pinned', 'cleared_at', 'update_time')
    list_filter = ('is_muted', 'is_pinned')
    raw_id_fields = ('owner', 'peer')


@admin.register(DirectMessageReport)
class DirectMessageReportAdmin(admin.ModelAdmin):
    list_display = ('reporter', 'reported_user', 'reason', 'status', 'create_time')
    list_filter = ('status', 'reason')
    search_fields = ('reason', 'detail', 'reporter__user__username', 'reported_user__user__username')
    raw_id_fields = ('reporter', 'reported_user')


@admin.register(Character)
class CharacterAdmin(admin.ModelAdmin):
    raw_id_fields = ('author',)


@admin.register(Friend)
class FriendAdmin(admin.ModelAdmin):
    raw_id_fields = ('me', 'character',)


@admin.register(FriendMessage)
class FriendMessageAdmin(admin.ModelAdmin):
    raw_id_fields = ('friend',)


@admin.register(SystemPrompt)
class SystemPromptAdmin(admin.ModelAdmin):
    list_display = ('title', 'order_number', 'prompt')
    list_filter = ('title',)
    ordering = ('order_number',)


@admin.register(QQBinding)
class QQBindingAdmin(admin.ModelAdmin):
    list_display = ('qq_id', 'user_profile', 'status', 'verify_method', 'tts_enabled', 'update_time')
    list_filter = ('status', 'verify_method', 'tts_enabled')
    search_fields = ('qq_id', 'user_profile__user__username')
    raw_id_fields = ('user_profile', 'active_friend')
    actions = ('approve_selected', 'reject_selected', 'revoke_selected')

    def _bulk_update_status(self, queryset, target_status):
        current = now()
        bindings = list(
            queryset.select_related('user_profile__user').exclude(status=target_status)
        )
        queryset.update(status=target_status, reviewed_at=current, update_time=current)
        for binding in bindings:
            binding.status = target_status
            notify_qq_binding_review(binding, status=target_status)

    @admin.action(description='审批通过选中的 QQ 绑定')
    def approve_selected(self, request, queryset):
        self._bulk_update_status(queryset, QQBinding.STATUS_APPROVED)

    @admin.action(description='拒绝选中的 QQ 绑定')
    def reject_selected(self, request, queryset):
        self._bulk_update_status(queryset, QQBinding.STATUS_REJECTED)

    @admin.action(description='停用选中的 QQ 绑定')
    def revoke_selected(self, request, queryset):
        self._bulk_update_status(queryset, QQBinding.STATUS_REVOKED)

    def save_model(self, request, obj, form, change):
        prev_status = None
        if change and obj.pk:
            prev_status = QQBinding.objects.filter(pk=obj.pk).values_list('status', flat=True).first()
        if prev_status != obj.status and obj.status in (
            QQBinding.STATUS_APPROVED,
            QQBinding.STATUS_REJECTED,
            QQBinding.STATUS_REVOKED,
        ):
            obj.reviewed_at = now()
        obj.update_time = now()
        super().save_model(request, obj, form, change)
        if prev_status != obj.status:
            notify_qq_binding_review(obj, status=obj.status)


@admin.register(QQBindCode)
class QQBindCodeAdmin(admin.ModelAdmin):
    list_display = ('code', 'user_profile', 'expires_at', 'used_at', 'create_time')
    search_fields = ('code', 'user_profile__user__username')
    raw_id_fields = ('user_profile',)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'recipient', 'category', 'is_read', 'create_time')
    list_filter = ('category', 'is_read')
    search_fields = ('title', 'content', 'recipient__user__username')
    raw_id_fields = ('recipient',)


@admin.register(SystemAnnouncement)
class SystemAnnouncementAdmin(admin.ModelAdmin):
    list_display = ('title', 'is_published', 'sent_at', 'create_time')
    list_filter = ('is_published',)
    search_fields = ('title', 'content')
    readonly_fields = ('sent_at',)
    actions = ('send_to_all_users',)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.is_published and obj.sent_at is None:
            obj.publish_to_all_users()

    @admin.action(description='群发选中公告给全体用户')
    def send_to_all_users(self, request, queryset):
        total = 0
        for item in queryset:
            item.is_published = True
            item.save(update_fields=['is_published'])
            total += item.publish_to_all_users(force=True)
        self.message_user(request, f'已向全体用户派发 {total} 条站内通知。')
