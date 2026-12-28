<script setup>
import Message from "@/components/character/chat_field/chat_history/message/Message.vue";
import {nextTick, onBeforeUnmount, onMounted, ref, useTemplateRef} from "vue";
import api from "@/js/http/api.js";
import {generateUuid} from "@/js/utils/uuid.js";

const props = defineProps(['history', 'friendId', 'character'])
const emit = defineEmits(['pushFrontMessage', 'selectPrompt', 'retryPrompt'])
const scrollRef = useTemplateRef('scroll-ref')
const sentinelRef = useTemplateRef('sentinel-ref')
const isLoading = ref(false)
let hasMessages = true
let lastMessageId = 0

function checkSentinelVisible() {  // 判断哨兵能否被看到（以聊天滚动区为视窗）
  if (!sentinelRef.value || !scrollRef.value) return false

  const sentinelRect = sentinelRef.value.getBoundingClientRect()
  const scrollRect = scrollRef.value.getBoundingClientRect()
  return sentinelRect.top < scrollRect.bottom && sentinelRect.bottom > scrollRect.top
}

async function loadMore() {
  if (isLoading.value || !hasMessages) return
  isLoading.value = true

  let newMessages = []
  try {
    const res = await api.get('/api/friend/message/get_history/', {
      params: {
        last_message_id: lastMessageId,
        friend_id: props.friendId,
      }
    })
    const data = res.data
    if (data.result === 'success') {
      newMessages = data.messages
    }
  } catch (err) {
    console.log(err)
  } finally {
    isLoading.value = false

    if (newMessages.length === 0) {
      hasMessages = false
    } else {
      // 记录插入前的高度，插完把滚动位置补回去，否则会「跳」一下
      const oldHeight = scrollRef.value.scrollHeight
      const oldTop = scrollRef.value.scrollTop

      for (const m of newMessages) {
        emit('pushFrontMessage', {
          role: 'ai',
          content: m.output,
          trace: m.trace || null,
          statusText: '',
          memoryStatus: '',
          id: generateUuid(),
        })
        emit('pushFrontMessage', {
          role: 'user',
          content: m.user_message,
          id: generateUuid(),
        })
        lastMessageId = m.id
      }

      await nextTick()

      const newHeight = scrollRef.value.scrollHeight
      scrollRef.value.scrollTop = oldTop + newHeight - oldHeight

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

  if (sentinelRef.value) {
    observer.observe(sentinelRef.value)
  }
})

onBeforeUnmount(() => {
  observer?.disconnect()
})

async function scrollToBottom() {
  await nextTick()
  if (scrollRef.value) {
    scrollRef.value.scrollTop = scrollRef.value.scrollHeight
  }
}

defineExpose({
  scrollToBottom
})
</script>

<template>
  <div ref="scroll-ref" class="h-full overflow-y-auto no-scrollbar pr-1">
    <div ref="sentinel-ref" class="h-2"></div>
    <div
      v-if="history.length === 0 && !isLoading && character"
      class="mx-1 mt-2 rounded-2xl border border-white/15 bg-black/45 p-3.5 text-white/90 backdrop-blur-xs"
    >
      <div class="text-xs font-semibold text-white/75">角色设定</div>
      <p class="mt-1 text-xs leading-relaxed text-white/90">{{ character.profile }}</p>
      <div v-if="character.demo_prompts?.length" class="mt-3 space-y-1.5">
        <div class="text-[11px] font-medium text-white/70">试试一键提问（可查看检索依据与耗时）：</div>
        <div class="flex flex-wrap gap-1.5">
          <button
            v-for="(prompt, idx) in character.demo_prompts"
            :key="idx"
            type="button"
            class="rounded-xl border border-white/25 bg-white/10 px-2.5 py-1 text-left text-xs text-white transition hover:bg-white/20 cursor-pointer"
            @click="emit('selectPrompt', prompt)"
          >
            {{ prompt }}
          </button>
        </div>
      </div>
    </div>
    <Message
        v-for="message in history"
        :key="message.id"
        :message="message"
        :character="character"
        @retry="(txt) => emit('retryPrompt', txt)"
    />
  </div>
</template>

<style scoped>
/* 隐藏 Chrome, Safari 和 Opera 的滚动条 */
.no-scrollbar::-webkit-scrollbar {
  display: none;
}

/* 隐藏 IE, Edge 和 Firefox 的滚动条 */
.no-scrollbar {
  -ms-overflow-style: none; /* IE and Edge */
  scrollbar-width: none; /* Firefox */
}
</style>
