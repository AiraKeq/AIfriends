<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user.js'
import { useSpaceBgStore } from '@/stores/spaceBg.js'
import api from '@/js/http/api.js'

const props = defineProps(['userProfile', 'activeTab'])
const emit = defineEmits(['select-tab', 'follow-updated'])

const user = useUserStore()
const spaceBgStore = useSpaceBgStore()
const router = useRouter()
const route = useRoute()

const followLoading = ref(false)
const hasActiveBg = computed(() => Boolean(spaceBgStore.resolveForRoute('user-space-index')))

const isMe = computed(() => {
  if (!props.userProfile) return false
  return Boolean(props.userProfile.is_me || user.id === props.userProfile.user_id)
})

async function handleToggleFollow() {
  if (!props.userProfile || followLoading.value) return
  if (!user.isLogin()) {
    await router.push({
      name: 'user-account-login-index',
      query: { redirect: route.fullPath },
    })
    return
  }

  followLoading.value = true
  try {
    const res = await api.post('/api/user/follow/toggle/', {
      target_user_id: props.userProfile.user_id,
    })
    if (res.data?.result === 'success') {
      emit('follow-updated', {
        is_following: res.data.is_following,
        following_count: res.data.following_count,
        followers_count: res.data.followers_count,
      })
    }
  } catch (err) {
    console.log(err)
  } finally {
    followLoading.value = false
  }
}
async function handleGoMessage() {
  if (!props.userProfile) return
  if (!user.isLogin()) {
    await router.push({
      name: 'user-account-login-index',
      query: { redirect: `/messages/?user_id=${props.userProfile.user_id}` },
    })
    return
  }
  await router.push({
    name: 'message-index',
    query: { user_id: String(props.userProfile.user_id) },
  })
}
</script>

<template>
  <div v-if="userProfile" class="relative z-10 w-full">
    <div
      class="relative w-full px-6 sm:px-10 py-10 sm:py-12 flex items-center"
      :class="hasActiveBg ? 'min-h-60 sm:min-h-68' : 'bg-base-100 border-b border-base-content/20 shadow-xs min-h-56'"
    >
      <!-- 个人信息主体 -->
      <div class="relative z-10 mx-auto flex w-full max-w-5xl flex-col sm:flex-row items-center justify-center sm:justify-start gap-6 sm:gap-8">
        <div class="avatar shrink-0">
          <div class="w-36 sm:w-40 rounded-full shadow-md ring-3 ring-base-100/80">
            <img :src="userProfile.photo" alt="">
          </div>
        </div>

        <div class="flex flex-col justify-center w-full max-w-xl min-h-36 text-center sm:text-left">
          <div class="flex flex-wrap items-center justify-center sm:justify-start gap-2.5">
            <div class="text-2xl sm:text-3xl font-bold line-clamp-1 break-all">{{ userProfile.username }}</div>
            <button
              v-if="!isMe"
              type="button"
              @click="handleToggleFollow"
              :disabled="followLoading"
              class="btn btn-sm shrink-0"
              :class="userProfile.is_following ? 'btn-outline' : 'btn-neutral'"
            >
              {{ userProfile.is_following ? '已关注' : '关注' }}
            </button>
            <button
              v-if="!isMe"
              type="button"
              @click="handleGoMessage"
              class="btn btn-sm btn-outline shrink-0"
            >
              发消息
            </button>
          </div>

          <div class="text-sm opacity-75 mt-1.5">
            AIFriends号：{{ userProfile.user_id }}
          </div>

          <div class="flex items-center justify-center sm:justify-start gap-5 mt-2 text-sm">
            <button
              type="button"
              @click="emit('select-tab', activeTab === 'following' ? 'characters' : 'following')"
              class="cursor-pointer hover:text-primary transition-colors"
              :class="{ 'text-primary font-semibold': activeTab === 'following' }"
            >
              <span class="font-bold">{{ userProfile.following_count ?? 0 }}</span>
              <span class="ml-1 opacity-75">关注</span>
            </button>
            <button
              type="button"
              @click="emit('select-tab', activeTab === 'followers' ? 'characters' : 'followers')"
              class="cursor-pointer hover:text-primary transition-colors"
              :class="{ 'text-primary font-semibold': activeTab === 'followers' }"
            >
              <span class="font-bold">{{ userProfile.followers_count ?? 0 }}</span>
              <span class="ml-1 opacity-75">粉丝</span>
            </button>
          </div>

          <div class="text-sm mt-3 line-clamp-4 break-all opacity-90">
            {{ userProfile.profile }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>

</style>
