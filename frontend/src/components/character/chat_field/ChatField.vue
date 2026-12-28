<script setup>
import {computed, nextTick, ref, useTemplateRef} from "vue";
import InputField from "@/components/character/chat_field/input_field/InputField.vue";
import ChatHistory from "@/components/character/chat_field/chat_history/ChatHistory.vue";
import MemoryModal from "@/components/character/chat_field/MemoryModal.vue";
import {useUserStore} from "@/stores/user.js";
import {useDemoStore} from "@/stores/demo.js";
import {useRouter} from "vue-router";

const props = defineProps(['friend'])
const modalRef = useTemplateRef('modal-ref')
const inputRef = useTemplateRef('input-ref')
const chatHistoryRef = useTemplateRef('chat-history-ref')
const memoryModalRef = useTemplateRef('memory-modal-ref')
const history = ref([])
const user = useUserStore()
const demoStore = useDemoStore()
const router = useRouter()
const ttsMuted = ref(typeof localStorage !== 'undefined' && localStorage.getItem('aifriends_tts_muted') === '1')

function toggleMute() {
  ttsMuted.value = !ttsMuted.value
  try {
    localStorage.setItem('aifriends_tts_muted', ttsMuted.value ? '1' : '0')
  } catch {
    // 隐私模式或存储受限时忽略持久化，仅内存切换
  }
}

const isGuestDemo = computed(() => !user.isLogin() && !!demoStore.guestToken)
const remainingTurns = computed(() => {
  if (!isGuestDemo.value || !props.friend?.id) return null
  const val = demoStore.remainingTurnsByFriend[props.friend.id]
  return typeof val === 'number' ? val : demoStore.maxTurns
})

async function showModal() {
  modalRef.value.showModal()

  // 打开后让输入框拿到焦点，用户可以直接打字
  await nextTick()
  inputRef.value?.focus()
}

const modalStyle = computed(() => {
  if (props.friend) {
    return {
      backgroundImage: `url(${props.friend.character.background_image})`,
      backgroundSize: 'cover',
      backgroundPosition: 'center',
      backgroundRepeat: 'no-repeat',
    }
  }
  return {}
})

function handlePushBackMessage(msg) {
  history.value.push(msg)
  chatHistoryRef.value?.scrollToBottom()
}

function handleAddToLastMessage(delta) {
  const last = history.value.at(-1)
  if (last) {
    last.content += delta
    chatHistoryRef.value?.scrollToBottom()
  }
}

function handleSetLastMessageStatus(label) {
  const last = history.value.at(-1)
  if (last) {
    last.statusText = label || ''
    chatHistoryRef.value?.scrollToBottom()
  }
}

function handleSetLastMessageTrace(trace) {
  const last = history.value.at(-1)
  if (last) {
    last.statusText = ''
    last.trace = trace || null
    chatHistoryRef.value?.scrollToBottom()
  }
}

function handleSetLastMessageMemory(memoryStatus) {
  const last = history.value.at(-1)
  if (last) {
    last.memoryStatus = memoryStatus || ''
    chatHistoryRef.value?.scrollToBottom()
  }
}

function handleSetLastMessageError(payload) {
  const last = history.value.at(-1)
  if (last) {
    last.statusText = ''
    last.failed = true
    last.retryText = payload?.retryText || ''
    chatHistoryRef.value?.scrollToBottom()
  }
}

function handlePushFrontMessage(msg) {
  history.value.unshift(msg)
}

function handleSelectPrompt(promptText) {
  if (!promptText) return
  inputRef.value?.sendPrompt(promptText)
}

function handleGoLogin() {
  modalRef.value?.close()
  router.push({
    name: 'user-account-login-index',
    query: { redirect: router.currentRoute.value.fullPath },
  })
}

function handleClose() {
  inputRef.value?.close()
}

defineExpose({
  showModal,
})
</script>

<template>
  <dialog ref="modal-ref" class="modal" @close="handleClose">
    <div class="modal-box relative flex h-[640px] max-h-[88dvh] w-[440px] max-w-[95vw] flex-col overflow-hidden p-3" :style="modalStyle">
      <!-- 暗色蒙版提升气泡与来源卡片可读性 -->
      <div class="pointer-events-none absolute inset-0 bg-black/35"></div>

      <!-- 顶部栏 -->
      <div class="relative z-10 flex shrink-0 items-center justify-between gap-2 pb-2">
        <div v-if="friend" class="flex min-w-0 items-center gap-2 rounded-full bg-black/50 px-2 py-1">
          <div class="avatar shrink-0">
            <div class="w-8 rounded-full">
              <img :src="friend.character.photo" alt="">
            </div>
          </div>
          <span class="truncate text-sm font-medium text-white">
            {{ friend.character.name }}
          </span>
          <span v-if="isGuestDemo" class="badge badge-primary badge-xs shrink-0">
            试玩 剩 {{ remainingTurns }} 轮
          </span>
        </div>
        <div class="flex shrink-0 items-center gap-1">
          <button
            v-if="friend"
            type="button"
            class="btn btn-xs btn-ghost border border-white/25 bg-black/45 text-white hover:bg-black/65"
            :title="ttsMuted ? '当前已静音，点击开启语音自动播报' : '当前语音自动播报，点击静音'"
            @click="toggleMute"
          >
            {{ ttsMuted ? '已静音' : '语音开' }}
          </button>
          <button
            v-if="friend"
            type="button"
            class="btn btn-xs btn-ghost border border-white/25 bg-black/45 text-white hover:bg-black/65"
            @click="memoryModalRef?.openModal()"
          >
            记忆
          </button>
          <button @click="modalRef.close()" class="btn btn-sm btn-circle btn-ghost text-white hover:bg-black/45">✕</button>
        </div>
      </div>

      <!-- 中部对话与过程区 -->
      <div class="relative z-10 min-h-0 flex-1">
        <ChatHistory
          ref="chat-history-ref"
          v-if="friend"
          :history="history"
          :friendId="friend.id"
          :character="friend.character"
          @pushFrontMessage="handlePushFrontMessage"
          @selectPrompt="handleSelectPrompt"
          @retryPrompt="handleSelectPrompt"
        />
      </div>

      <!-- 底部输入 / 游客上限提示 -->
      <div class="relative z-10 shrink-0 pt-2">
        <div
          v-if="isGuestDemo && remainingTurns === 0"
          class="flex items-center justify-between gap-2 rounded-2xl border border-warning/40 bg-black/75 px-3 py-2.5 text-xs text-white backdrop-blur-sm"
        >
          <span>当前角色 {{ demoStore.maxTurns }} 轮游客试玩已结束，登录即可无限畅聊与上传文档</span>
          <button type="button" class="btn btn-primary btn-xs shrink-0" @click="handleGoLogin">
            去登录
          </button>
        </div>
        <InputField
          v-else-if="friend"
          ref="input-ref"
          :friendId="friend.id"
          :demoPrompts="friend.character.demo_prompts"
          :hasHistory="history.length > 0"
          :muted="ttsMuted"
          @pushBackMessage="handlePushBackMessage"
          @addToLastMessage="handleAddToLastMessage"
          @setLastMessageStatus="handleSetLastMessageStatus"
          @setLastMessageTrace="handleSetLastMessageTrace"
          @setLastMessageMemory="handleSetLastMessageMemory"
          @setLastMessageError="handleSetLastMessageError"
        />
      </div>
    </div>
  </dialog>
  <MemoryModal v-if="friend" ref="memory-modal-ref" :friendId="friend.id" />
</template>

<style scoped>

</style>
