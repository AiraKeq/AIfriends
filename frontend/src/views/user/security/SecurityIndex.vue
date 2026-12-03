<script setup>
import { onMounted, ref } from 'vue'
import api from '@/js/http/api.js'
import AccountSecurityIcon from '@/components/icons/AccountSecurityIcon.vue'
import AccountLinkPanel from '@/views/user/security/components/AccountLinkPanel.vue'
import PasswordChangePanel from '@/views/user/security/components/PasswordChangePanel.vue'

const isLoading = ref(true)
const loadError = ref('')
const securityInfo = ref({
  username: '',
  qq_email: '',
  masked_qq_email: '',
  has_qq_email: false,
  smtp_configured: false,
})

async function fetchSecurityStatus() {
  isLoading.value = true
  loadError.value = ''
  try {
    const res = await api.get('/api/user/security/status/')
    const data = res.data
    if (data?.result === 'success') {
      securityInfo.value = {
        username: data.username || '',
        qq_email: data.qq_email || '',
        masked_qq_email: data.masked_qq_email || '',
        has_qq_email: Boolean(data.has_qq_email),
        smtp_configured: Boolean(data.smtp_configured),
      }
    } else {
      loadError.value = data?.result || '加载账号安全信息失败'
    }
  } catch {
    loadError.value = '加载账号安全信息失败，请稍后重试'
  } finally {
    isLoading.value = false
  }
}

onMounted(() => {
  fetchSecurityStatus()
})
</script>

<template>
  <div class="flex flex-col items-center px-4 pb-12">
    <div class="card w-full max-w-2xl bg-base-100/95 backdrop-blur-xs border border-base-content/25 shadow-md mt-8 sm:mt-14">
      <div class="card-body gap-5">
        <!-- 卡片头部：账号与安全 -->
        <div class="flex items-center justify-between gap-3 border-b border-base-content/15 pb-4">
          <div class="flex items-center gap-2.5">
            <AccountSecurityIcon class="text-primary" />
            <div>
              <h2 class="text-lg font-bold leading-snug">账号与安全</h2>
              <p class="text-xs opacity-70">管理 QQ 邮箱关联与登录密码安全</p>
            </div>
          </div>
          <span v-if="securityInfo.username" class="badge badge-outline border-base-content/25 text-xs">
            {{ securityInfo.username }}
          </span>
        </div>

        <div v-if="isLoading" class="py-10 text-center text-sm opacity-70">
          加载账号与安全信息中...
        </div>

        <div
          v-else-if="loadError"
          class="flex items-center justify-between gap-3 rounded-xl bg-error/10 border border-error/35 px-4 py-3"
        >
          <span class="text-sm text-error">{{ loadError }}</span>
          <button type="button" @click="fetchSecurityStatus" class="btn btn-outline btn-xs">
            重试
          </button>
        </div>

        <div v-else class="space-y-6">
          <!-- 一类：账号关联 -->
          <AccountLinkPanel :security-info="securityInfo" />

          <div class="border-t border-base-content/15 pt-5">
            <!-- 二类：安全管理 -->
            <PasswordChangePanel :security-info="securityInfo" />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
