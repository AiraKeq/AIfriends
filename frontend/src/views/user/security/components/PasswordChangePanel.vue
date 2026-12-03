<script setup>
import { computed } from 'vue'

const props = defineProps({
  securityInfo: {
    type: Object,
    required: true,
  },
})

const hasBoundEmail = computed(() => Boolean(props.securityInfo?.has_qq_email))
</script>

<template>
  <section class="space-y-3">
    <div>
      <h3 class="text-base font-bold">安全管理</h3>
      <p class="text-xs opacity-70 mt-0.5">管理登录密码等账号安全验证设置</p>
    </div>

    <div class="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-base-200/80 border border-base-content/20 p-4">
      <div class="min-w-0">
        <div class="text-sm font-medium">修改密码</div>
        <div class="text-xs opacity-75 mt-0.5">
          {{ hasBoundEmail ? `需跳转到独立验证页，通过 ${securityInfo.masked_qq_email} 验证码验证` : '需先关联 QQ 邮箱后才能进行验证码修改密码' }}
        </div>
      </div>
      <RouterLink
        :to="{ name: 'user-security-password' }"
        class="btn btn-sm btn-outline border-base-content/25 shrink-0"
      >
        修改密码
      </RouterLink>
    </div>
  </section>
</template>
