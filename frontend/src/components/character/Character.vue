<script setup>
import {nextTick, ref, useTemplateRef} from "vue";
import {useUserStore} from "@/stores/user.js";
import {useDemoStore} from "@/stores/demo.js";
import ChatField from "@/components/character/chat_field/ChatField.vue";
import UpdateIcon from "@/components/character/icons/UpdateIcon.vue";
import RemoveIcon from "@/components/character/icons/RemoveIcon.vue";
import api from "@/js/http/api.js";
import {useRouter} from "vue-router";

const props = defineProps(['character', 'canEdit','canRemoveFriend','friendId']);
const emit = defineEmits(['remove'])
const isHover = ref(false)
const user = useUserStore()
const demoStore = useDemoStore()
const router = useRouter()

async function handleRemoveFriend () {
  try{
    const res = await api.post('/api/friend/remove/',{
      friend_Id:props.friendId,
    })
    if(res.data.result === 'success'){
      emit('remove',props.friendId)
    }
  }catch(err){
    console.log(err)
  }
}

async function handleRemoveCharacter() {
  try {
    const res = await api.post('/api/create/character/remove/', {
      character_id: props.character.id,
    })
    if (res.data.result === 'success') {
      emit('remove', props.character.id)
    }
  } catch (err) {
  }
}

const chatField = useTemplateRef('chat-field-ref')
const friend = ref(null)

async function openChatField() {
  if (!user.isLogin()) {
    if (props.character?.is_demo) {
      try {
        const res = await api.post('/api/demo/start/', {
          character_id: props.character.id,
          guest_session_id: demoStore.guestSessionId || undefined,
        })
        const data = res.data
        if (data.result === 'success') {
          demoStore.setDemoSession(data)
          friend.value = data.friend
          await nextTick()
          chatField.value.showModal()
        }
      } catch (err) {
        console.log(err)
      }
      return
    }
    // 带上当前页面地址，登录成功后跳回这里，而不是丢到首页
    await router.push({
      name: "user-account-login-index",
      query: { redirect: router.currentRoute.value.fullPath },
    })
  } else {
    try {
      const res = await api.post('/api/friend/get_or_create/', {
        character_id: props.character.id,
      })
      const data = res.data
      if (data.result === 'success') {
        friend.value = data.friend
        await nextTick()
        chatField.value.showModal()
      }
    } catch (err) {
      console.log(err)
    }
  }
}
</script>

<template>
  <div>
    <div class="avatar cursor-pointer" @mouseover="isHover=true" @mouseout="isHover=false" @click="openChatField">
      <div class="w-60 h-100 rounded-2xl relative overflow-hidden bg-base-100 ring-1 ring-base-content/22 shadow-md">
        <img :src="character.background_image" class="transition-transform duration-300" :class="{'scale-120': isHover}" alt="">
        <div class="absolute left-0 top-50 w-60 h-50 bg-linear-to-t from-black/70 via-black/25 to-transparent"></div>
        <div v-if="character.is_demo" class="absolute left-3 top-3 right-3 flex flex-wrap gap-1.5">
          <span class="badge badge-primary badge-sm shadow-xs">免登录试玩</span>
          <span v-if="character.kb_doc_count > 0" class="badge badge-neutral badge-sm bg-black/55 border-white/20 text-white">
            {{ character.kb_doc_count }} 份知识库
          </span>
        </div>

        <div v-if="canEdit && character.author.user_id === user.id" class="absolute right-0 top-50">
          <RouterLink @click.stop :to="{name: 'update-character', params: {character_id: character.id}}" class="btn btn-circle btn-ghost bg-transparent">
            <UpdateIcon />
          </RouterLink>
          <button @click.stop="handleRemoveCharacter" class="btn btn-circle btn-ghost bg-transparent">
            <RemoveIcon />
          </button>
        </div>

        <div v-if="canRemoveFriend" class="absolute right-0 top-50">
          <button @click.stop="handleRemoveFriend" class="btn btn-circle btn-ghost bg-transparent">
            <RemoveIcon />
          </button>
        </div>

        <div class="absolute left-4 top-54 avatar">
          <div class="w-16 rounded-full ring-3 ring-white">
            <img :src="character.photo" alt="">
          </div>
        </div>
        <div class="absolute left-24 right-4 top-58 text-white font-bold line-clamp-1 break-all">
          {{ character.name }}
        </div>
        <div class="absolute left-4 right-4 top-72 text-white line-clamp-4 break-all">
          {{ character.profile }}
        </div>
      </div>
    </div>
    <RouterLink :to="{name: 'user-space-index', params: {user_id: character.author.user_id}}" class="flex items-center mt-3.5 gap-2 w-60 text-base-content/85 hover:text-base-content transition-colors">
      <div class="avatar">
        <div class="w-7 rounded-full">
          <img :src="character.author.photo" alt="">
        </div>
      </div>
      <div class="text-sm line-clamp-1 break-all">{{ character.author.username }}</div>
    </RouterLink>
    <ChatField ref="chat-field-ref" :friend="friend"/>
  </div>
</template>

<style scoped>

</style>
