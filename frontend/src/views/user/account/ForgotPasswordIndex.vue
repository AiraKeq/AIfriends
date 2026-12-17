<script setup>
import { onBeforeUnmount, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/js/http/api.js'

const router = useRouter()

const qqEmail = ref('')
const code = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const isSendingCode = ref(false)
const isSubmitting = ref(false)
const cooldown = ref(0)
const errorMessage = ref('')
const successMessage = ref('')

let timer = null
let redirectTimer = null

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

function validateQQEmail(raw) {
  return /^[A-Za-z0-9._%+-]+@(?:qq\.com|vip\.qq\.com|foxmail\.com)$/i.test((raw || '').trim())
}

async function handleSendCode() {
  errorMessage.value = ''
  successMessage.value = ''

  const cleanEmail = qqEmail.value.trim().toLowerCase()
  if (!validateQQEmail(cleanEmail)) {
    errorMessage.value = '请输入有效的 QQ 邮箱地址（如 123456@qq.com）'
    return
  }

  isSendingCode.value = true
  try {
    const res = await api.post('/api/user/security/forgot_password/send_code/', {
      qq_email: cleanEmail,
    })
    const data = res.data
    if (data?.result === 'success') {
      successMessage.value = `若该 QQ 邮箱已绑定有效账号，验证码已发送至 ${data.masked_email}，10 分钟内有效（请查收邮箱）`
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

async function handleResetPassword() {
  errorMessage.value = ''
  successMessage.value = ''

  const cleanEmail = qqEmail.value.trim().toLowerCase()
  const cleanCode = code.value.trim()
  if (!validateQQEmail(cleanEmail)) {
    errorMessage.value = '请输入有效的 QQ 邮箱地址（如 123456@qq.com）'
    return
  }
  if (!/^\d{6}$/.test(cleanCode)) {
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
    const res = await api.post('/api/user/security/forgot_password/reset/', {
      qq_email: cleanEmail,
      code: cleanCode,
      new_password: newPassword.value.trim(),
      confirm_password: confirmPassword.value.trim(),
    })
    const data = res.data
    if (data?.result === 'success') {
      successMessage.value = '密码重置成功，即将返回登录页面...'
      redirectTimer = window.setTimeout(() => {
        router.replace({ name: 'user-account-login-index' })
      }, 1000)
    } else {
      errorMessage.value = data?.result || '重置密码失败'
    }
  } catch (err) {
    errorMessage.value = err?.response?.data?.result || '重置密码失败，请稍后重试'
  } finally {
    isSubmitting.value = false
  }
}

onBeforeUnmount(() => {
  stopTimer()
  if (redirectTimer !== null) {
    clearTimeout(redirectTimer)
  }
})
</script>

<template>
  <div class="flex justify-center px-4 pt-16 pb-12">
    <form @submit.prevent="handleResetPassword" class="w-full max-w-sm">
      <fieldset class="fieldset bg-base-100/95 backdrop-blur-xs border-base-content/25 rounded-box w-full border p-5 shadow-md space-y-1">
        <legend class="fieldset-legend text-xl font-semibold">找回密码</legend>
        <p class="text-xs opacity-70 pb-1">输入已关联的 QQ 邮箱接收验证码，验证后重置密码</p>

        <label class="label">已关联的 QQ 邮箱</label>
        <input
          v-model="qqEmail"
          type="email"
          class="input input-bordered border-base-content/25 w-full"
          placeholder="例如 123456@qq.com"
          autocomplete="email"
          required
        />

        <label class="label">邮箱验证码</label>
        <div class="flex gap-2">
          <input
            v-model="code"
            type="text"
            maxlength="6"
            inputmode="numeric"
            class="input input-bordered border-base-content/25 flex-1"
            placeholder="6 位验证码"
            required
          />
          <button
            type="button"
            @click="handleSendCode"
            :disabled="isSendingCode || cooldown > 0"
            class="btn btn-outline border-base-content/25 shrink-0"
          >
            {{ cooldown > 0 ? `${cooldown}s 后重试` : (isSendingCode ? '发送中...' : '发送验证码') }}
          </button>
        </div>

        <label class="label">新密码</label>
        <input
          v-model="newPassword"
          type="password"
          class="input input-bordered border-base-content/25 w-full"
          placeholder="请输入新密码（至少 8 位，建议字母+数字）"
          autocomplete="new-password"
          required
        />

        <label class="label">确认新密码</label>
        <input
          v-model="confirmPassword"
          type="password"
          class="input input-bordered border-base-content/25 w-full"
          placeholder="请再次输入新密码"
          autocomplete="new-password"
          required
        />

        <p v-if="successMessage" class="text-xs text-success pt-1">{{ successMessage }}</p>
        <p v-if="errorMessage" class="text-xs text-error pt-1">{{ errorMessage }}</p>

        <button type="submit" :disabled="isSubmitting" class="btn btn-primary mt-4 w-full">
          {{ isSubmitting ? '提交中...' : '重置密码' }}
        </button>

        <div class="flex justify-end pt-1">
          <RouterLink
            :to="{ name: 'user-account-login-index' }"
            class="btn btn-sm btn-ghost text-base-content/70 hover:text-primary px-1"
          >
            返回登录
          </RouterLink>
        </div>
      </fieldset>
    </form>
  </div>
</template>
