<script setup>
import { onMounted, ref } from 'vue'
import api from '@/js/http/api.js'
import { useUserStore } from '@/stores/user.js'
import PrivacyLockIcon from '@/components/icons/PrivacyLockIcon.vue'

const user = useUserStore()

const showFollowing = ref(user.showFollowing)
const showFollowers = ref(user.showFollowers)
const privacyLoading = ref(false)
const successMessage = ref('')
const errorMessage = ref('')

async function loadPrivacySettings() {
  try {
    const res = await api.get('/api/user/privacy/')
    if (res.data?.result === 'success') {
      showFollowing.value = Boolean(res.data.show_following)
      showFollowers.value = Boolean(res.data.show_followers)
      user.showFollowing = showFollowing.value
      user.showFollowers = showFollowers.value
    }
  } catch (err) {
    console.log(err)
  }
}

async function handlePrivacyChange() {
  successMessage.value = ''
  errorMessage.value = ''
  privacyLoading.value = true
  try {
    const res = await api.post('/api/user/privacy/', {
      show_following: showFollowing.value,
      show_followers: showFollowers.value,
    })
    if (res.data?.result === 'success') {
      showFollowing.value = Boolean(res.data.show_following)
      showFollowers.value = Boolean(res.data.show_followers)
      user.showFollowing = showFollowing.value
      user.showFollowers = showFollowers.value
      successMessage.value = '隐私设置已保存'
    } else {
      errorMessage.value = res.data?.result || '保存失败'
    }
  } catch {
    errorMessage.value = '保存隐私设置失败，请稍后重试'
  } finally {
    privacyLoading.value = false
  }
}

onMounted(() => {
  loadPrivacySettings()
})
</script>

<template>
  <section id="privacy" class="space-y-4">
    <div class="border-b border-base-content/15 pb-4">
      <div class="flex items-center gap-2.5">
        <PrivacyLockIcon class="text-primary" />
        <h2 class="text-lg font-bold leading-snug">隐私设置</h2>
      </div>
      <p class="text-xs opacity-70 mt-1">
        控制其他用户查看你的个人主页时，是否允许查看具体关注了谁或有哪些粉丝（关注与粉丝数量始终展示）。
      </p>
    </div>

    <div class="space-y-2.5">
      <label class="label cursor-pointer justify-between rounded-xl bg-base-200/80 border border-base-content/20 px-4 py-3">
        <span class="text-sm font-medium text-base-content">允许他人查看我的关注列表</span>
        <input
          v-model="showFollowing"
          type="checkbox"
          class="toggle toggle-primary toggle-sm border border-base-content/35 bg-base-content/20 checked:border-primary checked:bg-primary"
          :disabled="privacyLoading"
          @change="handlePrivacyChange"
        />
      </label>

      <label class="label cursor-pointer justify-between rounded-xl bg-base-200/80 border border-base-content/20 px-4 py-3">
        <span class="text-sm font-medium text-base-content">允许他人查看我的粉丝列表</span>
        <input
          v-model="showFollowers"
          type="checkbox"
          class="toggle toggle-primary toggle-sm border border-base-content/35 bg-base-content/20 checked:border-primary checked:bg-primary"
          :disabled="privacyLoading"
          @change="handlePrivacyChange"
        />
      </label>
    </div>

    <p v-if="successMessage" class="text-xs text-success">{{ successMessage }}</p>
    <p v-if="errorMessage" class="text-xs text-error">{{ errorMessage }}</p>
  </section>
</template>
