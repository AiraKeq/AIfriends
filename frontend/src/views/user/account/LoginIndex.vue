<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user.js'
import { useSpaceBgStore } from '@/stores/spaceBg.js'
import api from "@/js/http/api.js";
import PasswordEyeIcon from '@/components/icons/PasswordEyeIcon.vue'

const user = useUserStore()
const spaceBgStore = useSpaceBgStore()


const router = useRouter()
const route = useRoute()
const username = ref('')
const password = ref('')
const showPassword = ref(false)
const errorMessage = ref('')

async function handleLogin(){
  errorMessage.value = ''
  if (!username.value.trim()) {
    errorMessage.value = '用户名不能为空'
  }else if (!password.value.trim()) {
    errorMessage.value = '密码不能为空'
  }else{
    try{
      const res =await api.post('/api/user/account/login/', {
        username: username.value,
        password: password.value,
      })
      const data = res.data
      if(data.result === 'success'){
        user.setAccessToken(data.access)
        user.setUserInfo(data)
        if (!data.backgrounds || typeof data.backgrounds !== 'object') {
          await spaceBgStore.fetchUserBackgrounds()
        }
        // 登录前是「点角色卡片被拦下来的」，就跳回那一页；
        // 直接从导航栏点进来的（没有 redirect）才回首页。
        const redirect = route.query.redirect
        if (typeof redirect === 'string' && redirect.startsWith('/')) {
          await router.replace(redirect)
        } else {
          await router.push({ name: 'homepage-index' })
        }
      }else{
        errorMessage.value = data.result
      }
    }catch{
      errorMessage.value = '登录请求失败，请稍后重试'
    }
  }
}
</script>

<template>
  <div class="login-index">
    <!-- 把 mt-[100px] 换成 pt-[100px] -->
    <div class="flex justify-center pt-[100px]">
        <form @submit.prevent="handleLogin">
          <fieldset class="fieldset bg-base-100/95 backdrop-blur-xs border-base-content/25 rounded-box w-xs border p-5 shadow-md">
            <legend class="fieldset-legend text-xl font-semibold">登录</legend>

            <label class="label">用户名</label>
            <input v-model="username" type="text" class="input" placeholder="用户名" autocomplete="username" required />

            <label class="label">密码</label>
            <div class="relative w-full">
              <input
                v-model="password"
                :type="showPassword ? 'text' : 'password'"
                class="input w-full pr-10"
                placeholder="密码"
                autocomplete="current-password"
                required
              />
              <button
                type="button"
                class="absolute inset-y-0 right-0 z-10 flex items-center px-3 text-base-content/60 hover:text-base-content cursor-pointer"
                :aria-label="showPassword ? '隐藏密码' : '显示密码'"
                :aria-pressed="showPassword"
                :title="showPassword ? '隐藏密码' : '显示密码'"
                @click="showPassword = !showPassword"
              >
                <PasswordEyeIcon class="size-4" :visible="showPassword" />
              </button>
            </div>

            <p v-if="errorMessage" class="text-sm text-red-500 mt-1">{{ errorMessage }}</p>
            <button type="submit" class="btn btn-neutral mt-4">登录</button>
            <div class="flex items-center justify-between mt-1">
              <RouterLink
                :to="{ name: 'user-account-forgot-password' }"
                class="btn btn-sm btn-ghost text-base-content/70 hover:text-primary px-1"
              >
                忘记密码？
              </RouterLink>
              <RouterLink
                :to="{ name: 'user-account-register-index' }"
                class="btn btn-sm btn-ghost text-base-content/70 hover:text-primary px-1"
              >
                注册
              </RouterLink>
            </div>
          </fieldset>
        </form>
    </div>
  </div>
</template>

<style scoped>
</style>
