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
    <div class="flex items-center justify-between gap-2">
      <div>
        <h3 class="text-base font-bold">账号关联</h3>
        <p class="text-xs opacity-70 mt-0.5">关联 QQ 邮箱后可用于接收验证码及密码修改验证</p>
      </div>
      <span
        class="badge badge-sm"
        :class="hasBoundEmail ? 'badge-success badge-soft' : 'badge-ghost'"
      >
        {{ hasBoundEmail ? '已关联' : '未关联' }}
      </span>
    </div>

    <div class="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-base-200/80 border border-base-content/20 p-4">
      <div class="min-w-0">
        <div class="text-sm font-medium">QQ 邮箱</div>
        <div class="text-xs opacity-75 mt-0.5 break-all">
          {{ hasBoundEmail ? `当前关联：${securityInfo.masked_qq_email}` : '尚未关联 QQ 邮箱' }}
        </div>
      </div>
      <RouterLink
        :to="{ name: 'user-security-email' }"
        class="btn btn-sm shrink-0"
        :class="hasBoundEmail ? 'btn-outline border-base-content/25' : 'btn-primary'"
      >
        {{ hasBoundEmail ? '更换邮箱' : '关联 QQ 邮箱' }}
      </RouterLink>
    </div>
  </section>
</template>
