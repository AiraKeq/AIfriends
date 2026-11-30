from django.contrib import admin
from django.utils.timezone import now
from web.models.user import UserProfile
from web.models.character import Character
from web.models.friend import Friend, FriendMessage
from web.models.prompt import SystemPrompt
from web.models.qq import QQBindCode, QQBinding


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    raw_id_fields = ('user',)    # 逗号千万别删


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

    @admin.action(description='审批通过选中的 QQ 绑定')
    def approve_selected(self, request, queryset):
        current = now()
        queryset.update(status=QQBinding.STATUS_APPROVED, reviewed_at=current, update_time=current)

    @admin.action(description='拒绝选中的 QQ 绑定')
    def reject_selected(self, request, queryset):
        current = now()
        queryset.update(status=QQBinding.STATUS_REJECTED, reviewed_at=current, update_time=current)

    @admin.action(description='停用选中的 QQ 绑定')
    def revoke_selected(self, request, queryset):
        current = now()
        queryset.update(status=QQBinding.STATUS_REVOKED, reviewed_at=current, update_time=current)


@admin.register(QQBindCode)
class QQBindCodeAdmin(admin.ModelAdmin):
    list_display = ('code', 'user_profile', 'expires_at', 'used_at', 'create_time')
    search_fields = ('code', 'user_profile__user__username')
    raw_id_fields = ('user_profile',)
