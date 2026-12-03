<script setup>
import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user.js'
import api from '@/js/http/api.js'

const props = defineProps({
  userId: { type: [String, Number], required: true },
  listType: { type: String, required: true }, // 'following' | 'followers'
  isMe: { type: Boolean, default: false },
})

const emit = defineEmits(['follow-changed'])

const user = useUserStore()
const router = useRouter()
const route = useRoute()

const users = ref([])
const canView = ref(true)
const deniedMessage = ref('')
const isLoading = ref(false)
const hasMore = ref(true)
const togglingUserId = ref(null)

async function loadUsers({ reset = false } = {}) {
  if (reset) {
    users.value = []
    canView.value = true
    deniedMessage.value = ''
    hasMore.value = true
  }
  if (isLoading.value || !hasMore.value) return

  isLoading.value = true
  let rows = []
  try {
    const res = await api.get('/api/user/follow/list/', {
      params: {
        user_id: props.userId,
        type: props.listType,
        items_count: users.value.length,
      },
    })
    const data = res.data
    if (data?.result === 'forbidden' || data?.can_view === false) {
      canView.value = false
      deniedMessage.value = data?.message || '对方已开启隐私保护，暂不可查看'
      hasMore.value = false
      return
    }
    if (data?.result === 'success') {
      canView.value = true
      rows = data.users || []
    }
  } catch (err) {
    console.log(err)
  } finally {
    isLoading.value = false
    if (rows.length === 0) {
      hasMore.value = false
    } else {
      users.value.push(...rows)
      if (rows.length < 20) {
        hasMore.value = false
      }
    }
  }
}

async function handleToggleUserFollow(item) {
  if (togglingUserId.value === item.user_id) return
  if (!user.isLogin()) {
    await router.push({
      name: 'user-account-login-index',
      query: { redirect: route.fullPath },
    })
    return
  }

  togglingUserId.value = item.user_id
  try {
    const res = await api.post('/api/user/follow/toggle/', {
      target_user_id: item.user_id,
    })
    if (res.data?.result === 'success') {
      item.is_following = res.data.is_following
      if (props.isMe && props.listType === 'following' && !item.is_following) {
        users.value = users.value.filter(u => u.user_id !== item.user_id)
      }
      emit('follow-changed', {
        targetUserId: item.user_id,
        isFollowing: res.data.is_following,
      })
    }
  } catch (err) {
    console.log(err)
  } finally {
    togglingUserId.value = null
  }
}

watch(
  () => [props.userId, props.listType],
  () => {
    loadUsers({ reset: true })
  },
  { immediate: true }
)

defineExpose({
  refresh: () => loadUsers({ reset: true }),
})
</script>

<template>
  <div class="w-full max-w-2xl mx-auto px-4 mt-6">
    <div class="card bg-base-100/95 backdrop-blur-xs border border-base-content/25 shadow-md">
      <div class="card-body gap-3">
        <div class="flex items-center justify-between gap-2">
          <h4 class="font-bold text-base">
            {{ listType === 'following' ? '关注列表' : '粉丝列表' }}
          </h4>
          <RouterLink
            v-if="isMe"
            :to="{ name: 'user-privacy-index' }"
            class="btn btn-ghost btn-xs"
          >
            隐私设置
          </RouterLink>
        </div>

        <!-- 隐私限制提示 -->
        <div
          v-if="!canView"
          class="rounded-box bg-base-200/75 border border-base-content/20 py-12 px-4 text-center text-sm opacity-75"
        >
          {{ deniedMessage }}
        </div>

        <!-- 用户列表 -->
        <div v-else-if="users.length > 0" class="flex flex-col gap-2.5">
          <div
            v-for="item in users"
            :key="item.user_id"
            class="flex items-center justify-between gap-3 rounded-box bg-base-200/75 border border-base-content/20 p-3 shadow-xs"
          >
            <RouterLink
              :to="{ name: 'user-space-index', params: { user_id: item.user_id } }"
              class="flex items-center gap-3 min-w-0 flex-1"
            >
              <div class="avatar shrink-0">
                <div class="w-11 rounded-full">
                  <img :src="item.photo" alt="">
                </div>
              </div>
              <div class="min-w-0 flex-1">
                <div class="font-bold text-sm truncate">{{ item.username }}</div>
                <div class="text-xs opacity-65 truncate">{{ item.profile }}</div>
              </div>
            </RouterLink>

            <div v-if="!item.is_me && user.id !== item.user_id" class="flex items-center gap-1.5 shrink-0">
              <button
                type="button"
                @click="router.push(user.isLogin() ? { name: 'message-index', query: { user_id: String(item.user_id) } } : { name: 'user-account-login-index', query: { redirect: `/messages/?user_id=${item.user_id}` } })"
                class="btn btn-xs btn-ghost"
              >
                私信
              </button>
              <button
                type="button"
                @click="handleToggleUserFollow(item)"
                :disabled="togglingUserId === item.user_id"
                class="btn btn-xs"
                :class="item.is_following ? 'btn-outline' : 'btn-neutral'"
              >
                {{ item.is_following ? '已关注' : '关注' }}
              </button>
            </div>
          </div>
        </div>

        <!-- 空状态 -->
        <div
          v-else-if="!isLoading"
          class="rounded-box bg-base-200/75 border border-base-content/20 py-12 text-center text-sm opacity-65"
        >
          {{ listType === 'following' ? '还没有关注任何人' : '还没有粉丝' }}
        </div>

        <div v-if="isLoading" class="text-center text-sm opacity-60 py-2">加载中...</div>
        <div v-else-if="canView && hasMore && users.length > 0" class="flex justify-center pt-1">
          <button type="button" @click="loadUsers()" class="btn btn-ghost btn-sm">
            加载更多
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
