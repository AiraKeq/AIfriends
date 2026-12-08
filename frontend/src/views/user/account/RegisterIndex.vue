<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {useUserStore} from "@/stores/user.js";
import { useSpaceBgStore } from '@/stores/spaceBg.js'
import api from "@/js/http/api.js";

const isSubmitting = ref(false)
const router = useRouter()
const username = ref('')
const password = ref('')
const passwordConfirm = ref('')
const errorMessage = ref('')
const challenge = ref(null)
const captcha = ref('')
async function refreshCaptcha() {
  captcha.value = ''
  try {
    challenge.value = (await api.get('/api/user/account/captcha/')).data
  } catch {
    challenge.value = null
    errorMessage.value = '验证码加载失败，请稍后重试'
  }
}
onMounted(refreshCaptcha)

const user = useUserStore()
const spaceBgStore = useSpaceBgStore()

async function handleRegister() {
  if (isSubmitting.value) return
  errorMessage.value = ''
  if (!username.value.trim()){
    errorMessage.value = '用户名不能为空'
  }else if(!password.value){
    errorMessage.value = '密码不能为空'
  }else if(password.value !==passwordConfirm.value){
    errorMessage.value = '两次输入的密码不一样'
  }else if (!challenge.value || !captcha.value.trim()) {
    errorMessage.value = '请输入图片验证码'
  }else{
    isSubmitting.value = true
    try {
      const res = await api.post('/api/user/account/register/',{
        username: username.value,
        password: password.value,
        challenge_id: challenge.value.challenge_id,
        captcha: captcha.value,
      })
      const data = res.data
      if(data.result==='success'){
        user.setAccessToken(data.access)
        user.setUserInfo(data)
        if (!data.backgrounds || typeof data.backgrounds !== 'object') {
          await spaceBgStore.fetchUserBackgrounds()
        }
        await router.push({
          name: 'homepage-index'
        })
      }else{
        errorMessage.value = data.result
        await refreshCaptcha()
      }
    }catch(error){
      errorMessage.value = error.response?.data?.result || error.response?.data?.detail || '注册请求失败，请稍后重试'
      await refreshCaptcha()
    } finally {
      isSubmitting.value = false
    }
  }
}
</script>

<template>
  <div class="login-index">
    <!-- 把 mt-[100px] 换成 pt-[100px] -->
    <div class="flex justify-center pt-[100px]">
      <form @submit.prevent="handleRegister" novalidate>
        <fieldset class="fieldset bg-base-100/95 backdrop-blur-xs border-base-content/25 rounded-box w-xs border p-5 shadow-md">
          <legend class="fieldset-legend text-xl font-semibold">注册</legend>

          <label class="label">用户名</label>
          <input v-model="username" type="text" class="input" placeholder="用户名" autocomplete="username" required />

          <label class="label">密码</label>
          <input v-model="password" type="password" class="input" placeholder="至少8位，避免常见或纯数字密码" autocomplete="new-password" maxlength="128" required />

          <label class="label">确认密码</label>
          <input v-model="passwordConfirm" type="password" class="input" placeholder="确认密码" autocomplete="new-password" maxlength="128" required />

          <label class="label">图片验证码</label>
          <button type="button" class="btn btn-ghost h-auto p-0" @click="refreshCaptcha" aria-label="刷新验证码">
            <img v-if="challenge" :src="challenge.image" alt="验证码，点击刷新" width="180" height="64" />
            <span v-else>点击加载验证码</span>
          </button>
          <input v-model="captcha" type="text" class="input" placeholder="输入上图字符" maxlength="5" autocomplete="off" required />


          <p v-if="errorMessage" role="alert" class="text-sm text-red-500 mt-1">{{ errorMessage }}</p>
          <button type="submit" class="btn btn-neutral mt-4" :disabled="isSubmitting">
            {{ isSubmitting ? '注册中…' : '注册' }}
          </button>
          <div class="flex justify-end">
            <RouterLink :to="{name:'user-account-login-index'}" class="btn btn-sm btn-ghost text-gray-500">
              登录
            </RouterLink>
          </div>
        </fieldset>
      </form>
    </div>
  </div>
</template>

<style scoped>
</style>
