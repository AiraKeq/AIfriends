<script setup>
import {nextTick, onBeforeUnmount, onMounted, ref, useTemplateRef, watch} from 'vue'
import api from "@/js/http/api.js";

import Character from "@/components/character/Character.vue";
import {useRoute, RouterLink} from "vue-router";
import {useUserStore} from "@/stores/user.js";

const user = useUserStore()
const characters = ref([])
const isLoading = ref(false)
const hasCharacters = ref(true)
const sentinelRef = useTemplateRef('sentinel-ref')
const route = useRoute()

function checkSentinelVisible() {  // 判断哨兵是否能被看到
  if (!sentinelRef.value) return false

  const rect = sentinelRef.value.getBoundingClientRect()
  return rect.top < window.innerHeight && rect.bottom > 0
}

async function loadMore(){
  if(isLoading.value||!hasCharacters.value)return
  isLoading.value= true

  let newCharacters = []
  try{
    const res = await api.get('/api/homepage/index/',{
      params:{
        items_count:characters.value.length,
        search_query: route.query.q || '',
      }
    })
    const data =res.data
    if(data.result === 'success'){
      newCharacters = data.characters
    }
  }catch(err){
    console.log(err)
  }finally{
    isLoading.value=false
    if(newCharacters.length === 0){
      hasCharacters.value
          = false
    }else{
      characters.value.push(...newCharacters)
      await nextTick()

      if(checkSentinelVisible()){
        await loadMore()
      }
    }
  }
}

let observer = null
onMounted(async()=>{
  await loadMore()

  observer = new IntersectionObserver(
      entries=>{
        entries.forEach(entry=>{
          if(entry.isIntersecting){
            loadMore()
          }
        })
      },
      {root:null,rootMargin:'2px',threshold:0}
  )

  observer.observe(sentinelRef.value)
})

function reset(){
  characters.value = []
  isLoading.value = false
  hasCharacters.value = true
  loadMore()
}

watch(() => route.query.q, newQ=>{
  reset()
})

onBeforeUnmount(() => {
  observer?.disconnect()
})

</script>

<template>
  <div class="flex flex-col items-center mb-12">
    <div
      v-if="user.hasPulledUserInfo && !user.isLogin()"
      class="mt-6 w-full max-w-6xl px-9"
    >
      <div class="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-primary/25 bg-base-100/85 px-5 py-3.5 shadow-xs backdrop-blur-xs">
        <div class="space-y-0.5">
          <div class="flex items-center gap-2 text-sm font-semibold text-base-content">
            <span class="badge badge-primary badge-sm">免注册体验</span>
            <span>点击带有「免登录试玩」标记的角色，可直接语音/文字体验并查看检索来源与耗时</span>
          </div>
          <p class="text-xs text-base-content/65">
            每个演示角色可免登录体验 5 轮（含知识库问答、长期记忆确认与语音交互），登录后解锁无限对话与自建知识库。
          </p>
        </div>
        <RouterLink
          :to="{ name: 'user-account-login-index' }"
          class="btn btn-primary btn-sm shrink-0 text-primary-content font-medium shadow-xs"
        >
          登录 / 注册完整版
        </RouterLink>
      </div>
    </div>
    <div class="grid grid-cols-[repeat(auto-fill,minmax(240px,1fr))] gap-9 mt-8 justify-items-center w-full px-9">
      <Character
          v-for="character in characters"
          :key="character.id"
          :character="character"
      />
    </div>
    <!-- 滚动加载哨兵：IntersectionObserver 触发翻页用，本身不可见 -->
    <div ref="sentinel-ref" class="h-2 mt-8 w-100"></div>
    <div v-if="isLoading" class="text-gray-500 mt-4">加载中...</div>
    <div v-else-if="!hasCharacters" class="text-gray-500 mt-4">没有更多角色了</div>
  </div>
</template>

<style scoped>
</style>
