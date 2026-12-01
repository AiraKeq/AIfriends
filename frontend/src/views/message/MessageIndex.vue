<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, useTemplateRef, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user.js'
import { useMessageStore } from '@/stores/message.js'
import MessageIcon from '@/components/navbar/icons/MessageIcon.vue'

const route = useRoute()
const router = useRouter()
const user = useUserStore()
const messageStore = useMessageStore()

const draftText = ref('')
const sendError = ref('')
const followLoading = ref(false)
const scrollContainerRef = useTemplateRef('scroll-container-ref')

function scrollToBottom() {
  nextTick(() => {
    const el = scrollContainerRef.value
    if (el) {
      el.scrollTop = el.scrollHeight
    }
  })
}

async function selectConversation(peerUserId) {
  sendError.value = ''
  if (Number(route.query.user_id) !== Number(peerUserId)) {
    await router.replace({
      name: 'message-index',
      query: { user_id: String(peerUserId) },
    })
  }
  const ok = await messageStore.openConversation(peerUserId)
  if (ok) {
    scrollToBottom()
  }
}

async function clearActiveSelection() {
  messageStore.activePeer = null
  if (route.query.user_id) {
    await router.replace({ name: 'message-index' })
  }
}

async function handleSend() {
  if (!draftText.value.trim() || messageStore.isSending) return
  sendError.value = ''
  const text = draftText.value
  const res = await messageStore.sendMessage(text)
  if (res.ok) {
    draftText.value = ''
    scrollToBottom()
  } else {
    sendError.value = res.error || '发送失败'
  }
}

async function handleToggleFollow() {
  if (followLoading.value) return
  followLoading.value = true
  try {
    await messageStore.toggleFollowActivePeer()
  } finally {
    followLoading.value = false
  }
}

watch(
  () => route.query.user_id,
  async newUserId => {
    if (newUserId && Number(newUserId) !== user.id) {
      const ok = await messageStore.openConversation(newUserId)
      if (ok) {
        scrollToBottom()
      }
    }
  }
)

let pollTimer = null
onMounted(async () => {
  await messageStore.fetchConversations()

  const queryUserId = route.query.user_id
  if (queryUserId && Number(queryUserId) !== user.id) {
    const ok = await messageStore.openConversation(queryUserId)
    if (ok) scrollToBottom()
  } else if (messageStore.conversations.length > 0 && window.innerWidth >= 768) {
    const firstPeerId = messageStore.conversations[0].peer.user_id
    const ok = await messageStore.openConversation(firstPeerId)
    if (ok) scrollToBottom()
  }

  pollTimer = window.setInterval(async () => {
    if (document.visibilityState !== 'visible') return
    await messageStore.fetchConversations()
    if (messageStore.activePeer) {
      const prevLen = messageStore.messages.length
      await messageStore.openConversation(messageStore.activePeer.user_id, { silent: true })
      if (messageStore.messages.length > prevLen) {
        scrollToBottom()
      }
    }
  }, 4000)
})

onBeforeUnmount(() => {
  if (pollTimer !== null) {
    clearInterval(pollTimer)
  }
})
</script>

<template>
  <div class="mx-auto flex h-full w-full max-w-5xl flex-col px-3 py-4 sm:px-6 sm:py-6">
    <div class="card bg-base-200/90 shadow-sm flex-1 min-h-0 overflow-hidden">
      <div class="flex h-full min-h-0 flex-row">
        <!-- 左侧会话列表（移动端选中会话后自动隐藏） -->
        <aside
          class="flex h-full w-full flex-col border-r border-base-300 md:w-76 shrink-0"
          :class="messageStore.activePeer ? 'hidden md:flex' : 'flex'"
        >
          <div class="flex items-center justify-between border-b border-base-300 px-4 py-3">
            <div class="flex items-center gap-2">
              <MessageIcon :active="true" />
              <h3 class="font-bold text-base">私信消息</h3>
            </div>
            <span v-if="messageStore.unreadCount > 0" class="badge badge-error badge-xs">
              {{ messageStore.unreadCount }}
            </span>
          </div>

          <div class="flex-1 overflow-y-auto p-2 space-y-1">
            <div v-if="messageStore.isLoadingConversations && messageStore.conversations.length === 0" class="py-10 text-center text-sm opacity-60">
              加载会话中...
            </div>
            <div v-else-if="messageStore.conversations.length === 0" class="py-12 px-4 text-center text-sm opacity-65 space-y-2">
              <p>暂无私信记录</p>
              <p class="text-xs opacity-75">可以去其他用户的个人主页点击「发消息」发起聊天</p>
            </div>

            <button
              v-for="item in messageStore.conversations"
              :key="item.peer.user_id"
              type="button"
              @click="selectConversation(item.peer.user_id)"
              class="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left transition-colors cursor-pointer"
              :class="messageStore.activePeer?.user_id === item.peer.user_id ? 'bg-base-100 shadow-xs' : 'hover:bg-base-100/60'"
            >
              <div class="avatar shrink-0 relative">
                <div class="w-11 rounded-full">
                  <img :src="item.peer.photo" alt="">
                </div>
                <span
                  v-if="item.unread_count > 0"
                  class="absolute -top-0.5 -right-0.5 badge badge-error badge-xs px-1.5"
                >
                  {{ item.unread_count > 99 ? '99+' : item.unread_count }}
                </span>
              </div>

              <div class="min-w-0 flex-1">
                <div class="flex items-center justify-between gap-1">
                  <span class="font-bold text-sm truncate">{{ item.peer.username }}</span>
                  <span v-if="item.is_mutual" class="badge badge-info badge-soft badge-xs shrink-0">互关</span>
                </div>
                <div class="text-xs opacity-65 truncate mt-0.5">
                  {{ item.last_message.content }}
                </div>
              </div>
            </button>
          </div>
        </aside>

        <!-- 右侧聊天区 -->
        <section
          class="flex h-full min-w-0 flex-1 flex-col bg-base-100/75"
          :class="messageStore.activePeer ? 'flex' : 'hidden md:flex'"
        >
          <template v-if="messageStore.activePeer">
            <!-- 聊天顶栏 -->
            <div class="flex items-center justify-between gap-3 border-b border-base-300 px-4 py-3">
              <div class="flex items-center gap-2.5 min-w-0">
                <button
                  type="button"
                  @click="clearActiveSelection"
                  class="btn btn-ghost btn-xs md:hidden"
                >
                  ← 返回
                </button>
                <RouterLink
                  :to="{ name: 'user-space-index', params: { user_id: messageStore.activePeer.user_id } }"
                  class="flex items-center gap-2.5 min-w-0"
                >
                  <div class="avatar shrink-0">
                    <div class="w-9 rounded-full">
                      <img :src="messageStore.activePeer.photo" alt="">
                    </div>
                  </div>
                  <div class="min-w-0">
                    <div class="font-bold text-sm truncate">{{ messageStore.activePeer.username }}</div>
                    <div class="text-xs opacity-65">
                      <span v-if="messageStore.chatMeta.is_mutual" class="text-info font-medium">
                        互相关注 · 可无限畅聊
                      </span>
                      <span v-else>
                        未互相关注 · 最多可发送 1 条消息
                      </span>
                    </div>
                  </div>
                </RouterLink>
              </div>

              <button
                type="button"
                @click="handleToggleFollow"
                :disabled="followLoading"
                class="btn btn-xs shrink-0"
                :class="messageStore.chatMeta.i_follow_peer ? 'btn-outline' : 'btn-neutral'"
              >
                {{ messageStore.chatMeta.i_follow_peer ? '已关注' : '关注对方' }}
              </button>
            </div>

            <!-- 消息历史记录 -->
            <div ref="scroll-container-ref" class="flex-1 overflow-y-auto px-4 py-4 space-y-3">
              <div v-if="messageStore.isLoadingMessages && messageStore.messages.length === 0" class="py-10 text-center text-sm opacity-60">
                加载聊天记录中...
              </div>
              <div v-else-if="messageStore.messages.length === 0" class="py-12 text-center text-sm opacity-60">
                <p v-if="messageStore.chatMeta.is_mutual">你们已互相关注，发句招呼开始畅聊吧！</p>
                <p v-else>你们尚未互相关注，当前最多可先向对方发送 1 条打招呼消息。</p>
              </div>

              <div
                v-for="msg in messageStore.messages"
                :key="msg.id"
                class="chat"
                :class="msg.is_mine ? 'chat-end' : 'chat-start'"
              >
                <div class="chat-image avatar">
                  <div class="w-8 rounded-full">
                    <img :src="msg.is_mine ? user.photo : messageStore.activePeer.photo" alt="">
                  </div>
                </div>
                <div class="chat-header text-xs opacity-50 mb-0.5">
                  {{ msg.create_time }}
                </div>
                <div
                  class="chat-bubble text-sm whitespace-pre-wrap break-all"
                  :class="msg.is_mine ? 'chat-bubble-neutral' : ''"
                >
                  {{ msg.content }}
                </div>
              </div>
            </div>

            <!-- 底部输入区 / 单条限制提示 -->
            <div class="border-t border-base-300 p-3 space-y-2">
              <template v-if="messageStore.chatMeta.can_send">
                <div
                  v-if="!messageStore.chatMeta.is_mutual"
                  class="text-xs opacity-70 px-1"
                >
                  提示：未互相关注时仅可发送 1 条消息，对方回关后即可无限畅聊。
                </div>
                <form @submit.prevent="handleSend" class="flex items-end gap-2">
                  <textarea
                    v-model="draftText"
                    rows="2"
                    maxlength="2000"
                    placeholder="输入消息内容（Enter 发送，Shift+Enter 换行）"
                    class="textarea textarea-bordered w-full resize-none leading-snug"
                    @keydown.enter.exact.prevent="handleSend"
                  ></textarea>
                  <button
                    type="submit"
                    :disabled="messageStore.isSending || !draftText.trim()"
                    class="btn btn-neutral shrink-0"
                  >
                    {{ messageStore.isSending ? '发送中' : '发送' }}
                  </button>
                </form>
              </template>

              <div
                v-else
                class="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-base-200 px-4 py-3 text-xs sm:text-sm"
              >
                <span class="opacity-80">
                  未互相关注，你已发送 1 条消息。对方回关并成为互相关注后即可无限畅聊。
                </span>
                <button
                  v-if="!messageStore.chatMeta.i_follow_peer"
                  type="button"
                  @click="handleToggleFollow"
                  :disabled="followLoading"
                  class="btn btn-xs btn-neutral shrink-0"
                >
                  关注对方
                </button>
              </div>

              <p v-if="sendError" class="text-xs text-error px-1">{{ sendError }}</p>
            </div>
          </template>

          <div v-else class="flex flex-1 flex-col items-center justify-center p-8 text-center opacity-65">
            <MessageIcon class="size-10 mb-2 opacity-60" />
            <p class="text-sm">选择左侧会话开始私信，或前往用户主页发起聊天</p>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>
