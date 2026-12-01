<script setup>
import UserInfoField from "@/views/user/space/components/UserInfoField.vue";
import FollowListPanel from "@/views/user/space/components/FollowListPanel.vue";
import {computed, nextTick, onBeforeUnmount, onMounted, ref, useTemplateRef, watch} from "vue";
import {useRoute} from "vue-router";
import {useUserStore} from "@/stores/user.js";
import {useSpaceBgStore} from "@/stores/spaceBg.js";
import api from "@/js/http/api.js";
import Character from "@/components/character/Character.vue";

const userProfile = ref(null)
const characters = ref([])
const isLoading = ref(false)
const hasCharacters = ref(true)
const activeTab = ref('characters') // 'characters' | 'following' | 'followers'
const sentinelRef = useTemplateRef('sentinel-ref')
const followPanelRef = useTemplateRef('follow-panel-ref')
const route = useRoute()
const user = useUserStore()
const spaceBgStore = useSpaceBgStore()

const isMe = computed(() => {
  if (!userProfile.value) return false
  return Boolean(userProfile.value.is_me || user.id === userProfile.value.user_id)
})

function reset(){
  userProfile.value = null
  spaceBgStore.clearSpaceBg()
  characters.value = []
  isLoading.value = false
  hasCharacters.value = true
  activeTab.value = 'characters'
  loadMore()
}

watch(() => route.params.user_id, () => {
  reset()
})

function handleFollowUpdated(payload) {
  if (!userProfile.value) return
  userProfile.value.is_following = payload.is_following
  userProfile.value.following_count = payload.following_count
  userProfile.value.followers_count = payload.followers_count
  if (activeTab.value === 'followers') {
    followPanelRef.value?.refresh()
  }
}

function handleBackgroundUpdated(payload) {
  if (!userProfile.value) return
  userProfile.value.space_background = payload.space_background
  userProfile.value.space_bg_mode = payload.space_bg_mode
  userProfile.value.space_bg_pos_y = payload.space_bg_pos_y
  userProfile.value.space_bg_opacity = payload.space_bg_opacity
  spaceBgStore.setSpaceBg(userProfile.value, {
    isMe: isMe.value,
    onUpdate: handleBackgroundUpdated,
  })
}

function handleListFollowChanged({ isFollowing }) {
  if (!userProfile.value || !isMe.value) return
  if (activeTab.value === 'following' && !isFollowing) {
    userProfile.value.following_count = Math.max(0, (userProfile.value.following_count ?? 1) - 1)
  }
}

function checkSentinelVisible() {  // 判断哨兵是否能被看到
  if (!sentinelRef.value) return false

  const rect = sentinelRef.value.getBoundingClientRect()
  return rect.top < window.innerHeight && rect.bottom > 0
}

async function loadMore() {
  if (isLoading.value || !hasCharacters.value) return
  isLoading.value = true

  let newCharacters = []
  try {
    const res = await api.get('/api/create/character/get_list/', {
      params: {
        items_count: characters.value.length,
        user_id: route.params.user_id,
      }
    })
    const data = res.data
    if (data.result === 'success') {
      userProfile.value = data.user_profile
      spaceBgStore.setSpaceBg(data.user_profile, {
        isMe: Boolean(data.user_profile?.is_me || user.id === data.user_profile?.user_id),
        onUpdate: handleBackgroundUpdated,
      })
      newCharacters = data.characters
    }
  } catch (err) {
    console.log(err)
  } finally {
    isLoading.value = false
    if (newCharacters.length === 0) {
      hasCharacters.value = false
    } else {
      characters.value.push(...newCharacters)
      await nextTick()

      if (checkSentinelVisible()) {
        await loadMore()
      }
    }
  }
}

let observer = null
onMounted(async () => {
  await loadMore()

  observer = new IntersectionObserver(
    entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          loadMore()
        }
      })
    },
    {root: null, rootMargin: '2px', threshold: 0}
  )
  observer.observe(sentinelRef.value)
})

function removeCharacter(characterId) {
  characters.value = characters.value.filter(c => c.id !== characterId)
}

onBeforeUnmount(() => {
  observer?.disconnect()
  spaceBgStore.clearSpaceBg()
})
</script>

<template>
  <div class="relative min-h-full flex flex-col items-center">

    <UserInfoField
      :userProfile="userProfile"
      :activeTab="activeTab"
      @select-tab="tab => activeTab = tab"
      @follow-updated="handleFollowUpdated"
    />

    <div
      v-if="userProfile"
      class="relative z-10 w-full border-t"
      :class="spaceBgStore.resolveForRoute('user-space-index') ? 'border-base-content/15' : 'border-base-300'"
    ></div>

    <div class="relative z-10 flex w-full flex-1 flex-col items-center pb-12">
      <div v-if="userProfile" class="flex items-center justify-center mt-6">
        <button
          type="button"
          @click="activeTab = 'characters'"
          class="btn btn-sm"
          :class="activeTab === 'characters' ? 'btn-neutral' : 'btn-ghost'"
        >
          {{ isMe ? '我的角色' : 'TA 的角色' }}
        </button>
      </div>

      <template v-if="activeTab === 'characters'">
        <div class="grid grid-cols-[repeat(auto-fill,minmax(240px,1fr))] gap-9 mt-8 justify-items-center w-full px-9">
          <Character
            v-for="character in characters"
            :key="character.id"
            :character="character"
            :canEdit="true"
            @remove="removeCharacter"
          />
        </div>
        <div ref="sentinel-ref" class="h-2 mt-8"></div>
        <div v-if="isLoading" class="opacity-70 mt-4">加载中...</div>
        <div v-else-if="!hasCharacters" class="opacity-70 mt-4">没有更多角色了</div>
      </template>

      <FollowListPanel
        v-else-if="userProfile"
        ref="follow-panel-ref"
        :userId="userProfile.user_id"
        :listType="activeTab"
        :isMe="isMe"
        @follow-changed="handleListFollowChanged"
      />
    </div>
  </div>
</template>

<style scoped>

</style>
