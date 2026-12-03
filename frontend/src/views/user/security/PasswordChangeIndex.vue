<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/js/http/api.js'
import { useUserStore } from '@/stores/user.js'
import AccountSecurityIcon from '@/components/icons/AccountSecurityIcon.vue'

const router = useRouter()
const user = useUserStore()

const isLoading = ref(true)
const loadError = ref('')
const securityInfo = ref({
  qq_email: '',
  masked_qq_email: '',
  has_qq_email: false,
})

const code = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const isSendingCode = ref(false)
const isSubmitting = ref(false)
const cooldown = ref(0)
const errorMessage = ref('')
const successMessage = ref('')
const devCodeHint = ref('')

let timer = null
let redirectTimer = null

const hasBoundEmail = computed(() => Boolean(securityInfo.value.has_qq_email))

function stopTimer() {
  if (timer !== null) {
    clearInterval(timer)
    timer = null
  }
}

function startCooldown(seconds = 60) {
  stopTimer()
  cooldown.value = seconds
  timer = window.setInterval(() => {
    if (cooldown.value <= 1) {
      cooldown.value = 0
      stopTimer()
    } else {
      cooldown.value -= 1
    }
  }, 1000)
}

async function fetchSecurityStatus() {
  isLoading.value = true
  loadError.value = ''
  try {
    const res = await api.get('/api/user/security/status/')
    const data = res.data
    if (data?.result === 'success') {
      securityInfo.value = {
        qq_email: data.qq_email || '',
        masked_qq_email: data.masked_qq_email || '',
        has_qq_email: Boolean(data.has_qq_email),
      }
    } else {
      loadError.value = data?.result || '加载账号状态失败'
    }
  } catch {
    loadError.value = '加载账号状态失败，请稍后重试'
  } finally {
    isLoading.value = false
  }
}

async function handleSendCode() {
  errorMessage.value = ''
  successMessage.value = ''
  devCodeHint.value = ''

  if (!hasBoundEmail.value) {
    errorMessage.value = '请先关联 QQ 邮箱后再修改密码'
    return
  }

  isSendingCode.value = true
  try {
    const res = await api.post('/api/user/security/send_code/', {
      purpose: 'change_password',
    })
    const data = res.data
    if (data?.result === 'success') {
      successMessage.value = `验证码已发送至 ${data.masked_email}，10 分钟内有效`
      if (data.dev_code) {
        devCodeHint.value = `本地开发未配置 SMTP，测试验证码：${data.dev_code}`
      }
      startCooldown(data.cooldown || 60)
    } else {
      errorMessage.value = data?.result || '验证码发送失败'
    }
  } catch (err) {
    errorMessage.value = err?.response?.data?.result || '验证码发送失败，请稍后重试'
  } finally {
    isSendingCode.value = false
  }
}

async function handleSubmit() {
  errorMessage.value = ''
  successMessage.value = ''

  if (!hasBoundEmail.value) {
    errorMessage.value = '请先关联 QQ 邮箱后再修改密码'
    return
  }
  if (!/^\d{6}$/.test(code.value.trim())) {
    errorMessage.value = '请输入 6 位数字验证码'
    return
  }
  if (!newPassword.value.trim()) {
    errorMessage.value = '请输入新密码'
    return
  }
  if (newPassword.value.trim() !== confirmPassword.value.trim()) {
    errorMessage.value = '两次输入的新密码不一致'
    return
  }

  isSubmitting.value = true
  try {
    const res = await api.post('/api/user/security/change_password/', {
      code: code.value.trim(),
      new_password: newPassword.value.trim(),
      confirm_password: confirmPassword.value.trim(),
    })
    const data = res.data
    if (data?.result === 'success') {
      successMessage.value = '密码修改成功，当前登录态已失效，即将跳转登录页...'
      redirectTimer = window.setTimeout(() => {
        user.logout()
        router.replace({ name: 'user-account-login-index' })
      }, 1000)
    } else {
      errorMessage.value = data?.result || '修改密码失败'
    }
  } catch (err) {
    errorMessage.value = err?.response?.data?.result || '修改密码失败，请稍后重试'
  } finally {
    isSubmitting.value = false
  }
}

onMounted(() => {
  fetchSecurityStatus()
})

onBeforeUnmount(() => {
  stopTimer()
  if (redirectTimer !== null) {
    clearTimeout(redirectTimer)
  }
})
</script>

<template>
  <div class="flex flex-col items-center px-4 pb-12">
    <div class="card w-full max-w-xl bg-base-100/95 backdrop-blur-xs border border-base-content/25 shadow-md mt-8 sm:mt-14">
      <div class="card-body gap-5">
        <div class="flex items-center justify-between gap-3 border-b border-base-content/15 pb-4">
          <div class="flex items-center gap-2.5">
            <RouterLink
              :to="{ name: 'user-security-index' }"
              class="btn btn-ghost btn-xs btn-square border border-base-content/20"
              title="返回账号与安全"
              aria-label="返回账号与安全"
            >
              <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="size-4">
                <path stroke-linecap="round" stroke-linejoin="round" d="M15 18l-6-6 6-6" />
              </svg>
            </RouterLink>
            <AccountSecurityIcon class="text-primary" />
            <div>
              <h2 class="text-lg font-bold leading-snug">修改密码</h2>
              <p class="text-xs opacity-70">需验证已关联的 QQ 邮箱验证码</p>
            </div>
          </div>
        </div>

        <div v-if="isLoading" class="py-10 text-center text-sm opacity-70">
          加载安全验证状态中...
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

        <div v-else-if="!hasBoundEmail" class="space-y-4">
          <div class="rounded-xl bg-warning/10 border border-warning/35 px-4 py-3 text-sm text-warning space-y-1">
            <div class="font-bold">当前账号尚未关联 QQ 邮箱</div>
            <p class="text-xs opacity-90">为保障账号安全，修改登录密码前必须先关联 QQ 邮箱并完成验证码校验。</p>
          </div>
          <div class="flex justify-end gap-2">
            <RouterLink :to="{ name: 'user-security-index' }" class="btn btn-outline border-base-content/25">
              返回
            </RouterLink>
            <RouterLink :to="{ name: 'user-security-email' }" class="btn btn-primary">
              前往关联 QQ 邮箱
            </RouterLink>
          </div>
        </div>

        <form v-else @submit.prevent="handleSubmit" class="space-y-4">
          <div class="rounded-xl bg-base-200/80 border border-base-content/20 px-4 py-3 text-xs">
            验证邮箱：<span class="font-bold">{{ securityInfo.masked_qq_email }}</span>
            <span class="opacity-75 ml-1">（修改成功后需使用新密码重新登录）</span>
          </div>

          <fieldset class="fieldset">
            <label class="label text-xs font-medium">QQ 邮箱验证码</label>
            <div class="flex gap-2">
              <input
                v-model="code"
                type="text"
                maxlength="6"
                inputmode="numeric"
                placeholder="请输入 6 位验证码"
                class="input input-bordered border-base-content/25 flex-1"
              >
              <button
                type="button"
                @click="handleSendCode"
                :disabled="isSendingCode || cooldown > 0"
                class="btn btn-outline border-base-content/25 shrink-0"
              >
                {{ cooldown > 0 ? `${cooldown}s 后重试` : (isSendingCode ? '发送中...' : '发送验证码') }}
              </button>
            </div>
          </fieldset>

          <p v-if="devCodeHint" class="text-xs text-warning bg-warning/10 border border-warning/30 rounded-lg px-3 py-2">
            {{ devCodeHint }}
          </p>

          <fieldset class="fieldset">
            <label class="label text-xs font-medium">新密码</label>
            <input
              v-model="newPassword"
              type="password"
              placeholder="请输入新密码（至少 8 位，建议字母+数字）"
              autocomplete="new-password"
              class="input input-bordered border-base-content/25 w-full"
            >
          </fieldset>

          <fieldset class="fieldset">
            <label class="label text-xs font-medium">确认新密码</label>
            <input
              v-model="confirmPassword"
              type="password"
              placeholder="请再次输入新密码"
              autocomplete="new-password"
              class="input input-bordered border-base-content/25 w-full"
            >
          </fieldset>

          <p v-if="successMessage" class="text-xs text-success">{{ successMessage }}</p>
          <p v-if="errorMessage" class="text-xs text-error">{{ errorMessage }}</p>

          <div class="flex justify-end gap-2 pt-2">
            <RouterLink :to="{ name: 'user-security-index' }" class="btn btn-outline border-base-content/25">
              返回
            </RouterLink>
            <button type="submit" :disabled="isSubmitting" class="btn btn-primary">
              {{ isSubmitting ? '提交中...' : '确认修改密码' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>
