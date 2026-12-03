<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, useTemplateRef, watch } from 'vue'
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
const showChatInfo = ref(false)
const chatInfoPage = ref('main')
const settingLoading = ref(false)
const confirmingClear = ref(false)
const clearLoading = ref(false)
const reportReasons = ['垃圾广告', '骚扰辱骂', '欺诈信息', '低俗违规', '其他原因']
const reportReason = ref('垃圾广告')
const reportDetail = ref('')
const reportLoading = ref(false)
const infoFeedback = ref('')
const infoFeedbackError = ref('')
const scrollContainerRef = useTemplateRef('scroll-container-ref')

const sidebarConversations = computed(() => {
  const list = messageStore.conversations || []
  const peer = messageStore.activePeer
  if (!peer || list.some(item => item.peer.user_id === peer.user_id)) {
    return list
  }
  return [
    {
      peer,
      last_message: {
        content: '暂无消息 · 发送第一条消息',
      },
      unread_count: 0,
      is_mutual: messageStore.chatMeta.is_mutual,
      is_muted: messageStore.chatMeta.is_muted,
      is_pinned: messageStore.chatMeta.is_pinned,
      is_draft: true,
    },
    ...list,
  ]
})

function resetChatInfoState() {
  showChatInfo.value = false
  chatInfoPage.value = 'main'
  confirmingClear.value = false
  reportDetail.value = ''
  infoFeedback.value = ''
  infoFeedbackError.value = ''
}

function toggleChatInfo() {
  if (showChatInfo.value) {
    resetChatInfoState()
  } else {
    chatInfoPage.value = 'main'
    confirmingClear.value = false
    infoFeedback.value = ''
    infoFeedbackError.value = ''
    showChatInfo.value = true
  }
}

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
  resetChatInfoState()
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
  resetChatInfoState()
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

async function handleToggleMute(checked) {
  if (settingLoading.value) return
  settingLoading.value = true
  infoFeedback.value = ''
  infoFeedbackError.value = ''
  try {
    const ok = await messageStore.updateActiveConversationSetting({ is_muted: checked })
    if (!ok) {
      infoFeedbackError.value = '更新免打扰状态失败'
    }
  } finally {
    settingLoading.value = false
  }
}

async function handleTogglePin(checked) {
  if (settingLoading.value) return
  settingLoading.value = true
  infoFeedback.value = ''
  infoFeedbackError.value = ''
  try {
    const ok = await messageStore.updateActiveConversationSetting({ is_pinned: checked })
    if (!ok) {
      infoFeedbackError.value = '更新置顶状态失败'
    }
  } finally {
    settingLoading.value = false
  }
}

async function handleClearHistory() {
  if (clearLoading.value) return
  clearLoading.value = true
  infoFeedback.value = ''
  infoFeedbackError.value = ''
  try {
    const ok = await messageStore.clearActiveConversation()
    if (ok) {
      confirmingClear.value = false
      infoFeedback.value = '已清空你的本地会话记录'
    } else {
      infoFeedbackError.value = '清空记录失败，请稍后重试'
    }
  } finally {
    clearLoading.value = false
  }
}

function openReportPage() {
  infoFeedback.value = ''
  infoFeedbackError.value = ''
  confirmingClear.value = false
  chatInfoPage.value = 'report'
}

async function handleSubmitReport() {
  if (reportLoading.value) return
  reportLoading.value = true
  infoFeedback.value = ''
  infoFeedbackError.value = ''
  try {
    const res = await messageStore.reportActivePeer(reportReason.value, reportDetail.value)
    if (res.ok) {
      chatInfoPage.value = 'main'
      reportDetail.value = ''
      infoFeedback.value = '举报已提交，感谢你的反馈'
    } else {
      infoFeedbackError.value = res.error || '提交举报失败'
    }
  } finally {
    reportLoading.value = false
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
    <div class="card bg-base-100/95 backdrop-blur-xs border border-base-content/25 shadow-md flex-1 min-h-0 overflow-hidden">
      <div class="flex h-full min-h-0 flex-row">
        <!-- 左侧会话列表（移动端选中会话后自动隐藏） -->
        <aside
          class="flex h-full w-full flex-col border-r border-base-content/20 bg-base-200/55 md:w-76 shrink-0"
          :class="messageStore.activePeer ? 'hidden md:flex' : 'flex'"
        >
          <div class="flex items-center justify-between border-b border-base-content/20 px-4 py-3">
            <div class="flex items-center gap-2">
              <MessageIcon :active="true" />
              <h3 class="font-bold text-base">私信消息</h3>
            </div>
            <span v-if="messageStore.unreadCount > 0" class="badge badge-error badge-xs">
              {{ messageStore.unreadCount }}
            </span>
          </div>

          <div class="flex-1 overflow-y-auto p-2 space-y-1">
            <div v-if="messageStore.isLoadingConversations && sidebarConversations.length === 0" class="py-10 text-center text-sm opacity-60">
              加载会话中...
            </div>
            <div v-else-if="sidebarConversations.length === 0" class="py-12 px-4 text-center text-sm opacity-65 space-y-2">
              <p>暂无私信记录</p>
              <p class="text-xs opacity-75">可以去其他用户的个人主页点击「发消息」发起聊天</p>
            </div>

            <button
              v-for="item in sidebarConversations"
              :key="item.peer.user_id"
              type="button"
              @click="selectConversation(item.peer.user_id)"
              class="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left transition-colors cursor-pointer"
              :class="messageStore.activePeer?.user_id === item.peer.user_id ? 'bg-base-100 border border-base-content/25 shadow-xs' : (item.is_pinned ? 'bg-base-300/50 border border-base-content/15 hover:bg-base-100/80' : 'border border-transparent hover:bg-base-100/75 hover:border-base-content/15')"
            >
              <div class="avatar shrink-0 relative">
                <div class="w-11 rounded-full">
                  <img :src="item.peer.photo" alt="">
                </div>
                <span
                  v-if="item.unread_count > 0 && !item.is_muted"
                  class="absolute -top-0.5 -right-0.5 badge badge-error badge-xs px-1.5"
                >
                  {{ item.unread_count > 99 ? '99+' : item.unread_count }}
                </span>
                <span
                  v-else-if="item.unread_count > 0 && item.is_muted"
                  class="absolute top-0 right-0 size-2.5 rounded-full bg-base-content/45 ring-2 ring-base-200"
                  title="有未读消息（已免打扰）"
                ></span>
              </div>

              <div class="min-w-0 flex-1">
                <div class="flex items-center justify-between gap-1">
                  <span class="font-bold text-sm truncate">{{ item.peer.username }}</span>
                  <div class="flex items-center gap-1 shrink-0">
                    <span v-if="item.is_pinned" class="badge badge-ghost badge-xs">置顶</span>
                    <span v-if="item.is_mutual" class="badge badge-info badge-soft badge-xs">互关</span>
                    <svg
                      v-if="item.is_muted"
                      xmlns="http://www.w3.org/2000/svg"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      stroke-width="2"
                      class="size-3.5 opacity-55"
                      title="已开启消息免打扰"
                    >
                      <path stroke-linecap="round" stroke-linejoin="round" d="M13.73 21a2 2 0 0 1-3.46 0" />
                      <path stroke-linecap="round" stroke-linejoin="round" d="M18.63 13A17.89 17.89 0 0 1 18 8M6.26 6.26A5.86 5.86 0 0 0 6 8c0 7-3 9-3 9h14M18 8a6 6 0 0 0-9.33-5M1 1l22 22" />
                    </svg>
                  </div>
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
          class="relative flex h-full min-w-0 flex-1 flex-col overflow-hidden bg-base-100/80"
          :class="messageStore.activePeer ? 'flex' : 'hidden md:flex'"
        >
          <template v-if="messageStore.activePeer">
            <!-- 聊天顶栏 -->
            <div class="flex items-center justify-between gap-3 border-b border-base-content/20 px-4 py-3">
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
                    <div class="flex items-center gap-1.5 text-xs opacity-65">
                      <span v-if="messageStore.chatMeta.is_mutual" class="text-info font-medium">
                        互相关注
                      </span>
                      <span v-else>
                        未互相关注 · 最多可发送 1 条消息
                      </span>
                      <svg
                        v-if="messageStore.chatMeta.is_muted"
                        xmlns="http://www.w3.org/2000/svg"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="2"
                        class="size-3.5 opacity-70"
                        title="已开启消息免打扰"
                      >
                        <path stroke-linecap="round" stroke-linejoin="round" d="M13.73 21a2 2 0 0 1-3.46 0" />
                        <path stroke-linecap="round" stroke-linejoin="round" d="M18.63 13A17.89 17.89 0 0 1 18 8M6.26 6.26A5.86 5.86 0 0 0 6 8c0 7-3 9-3 9h14M18 8a6 6 0 0 0-9.33-5M1 1l22 22" />
                      </svg>
                    </div>
                  </div>
                </RouterLink>
              </div>

              <button
                type="button"
                @click="toggleChatInfo"
                class="btn btn-ghost btn-sm btn-square shrink-0"
                :class="showChatInfo ? 'bg-base-200' : ''"
                title="聊天信息"
                aria-label="聊天信息"
              >
                <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor" class="size-5 opacity-75">
                  <circle cx="5" cy="12" r="1.75" />
                  <circle cx="12" cy="12" r="1.75" />
                  <circle cx="19" cy="12" r="1.75" />
                </svg>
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
                  :class="msg.is_mine ? 'chat-bubble-neutral' : 'bg-base-200 text-base-content border border-base-content/20'"
                >
                  {{ msg.content }}
                </div>
              </div>
            </div>

            <!-- 底部输入区 / 单条限制提示 -->
            <div class="border-t border-base-content/20 p-3 space-y-2">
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
                    class="textarea textarea-bordered border-base-content/25 w-full resize-none leading-snug"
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
                class="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-base-200/85 border border-base-content/20 px-4 py-3 text-xs sm:text-sm"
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

            <!-- 单个聊天会话管理抽屉（聊天信息） -->
            <div
              v-if="showChatInfo"
              class="absolute inset-0 z-20 flex flex-col bg-base-200/98 backdrop-blur-xs md:left-auto md:w-80 md:border-l md:border-base-content/25 shadow-lg"
            >
              <div class="flex items-center justify-between border-b border-base-content/20 px-3 py-3">
                <button
                  type="button"
                  @click="chatInfoPage === 'report' ? (chatInfoPage = 'main') : resetChatInfoState()"
                  class="btn btn-ghost btn-xs btn-square"
                  title="返回"
                  aria-label="返回"
                >
                  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="size-4">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M15 18l-6-6 6-6" />
                  </svg>
                </button>
                <span class="font-bold text-sm">{{ chatInfoPage === 'report' ? '举报用户' : '聊天信息' }}</span>
                <button
                  type="button"
                  @click="resetChatInfoState"
                  class="btn btn-ghost btn-xs btn-square"
                  title="关闭"
                  aria-label="关闭"
                >
                  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="size-4">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M18 6L6 18M6 6l12 12" />
                  </svg>
                </button>
              </div>

              <div v-if="chatInfoPage === 'main'" class="flex-1 overflow-y-auto p-3 space-y-3">
                <!-- 对方名片与关注管理 -->
                <div class="flex items-center justify-between gap-2.5 rounded-xl bg-base-100 p-3 border border-base-content/20">
                  <RouterLink
                    :to="{ name: 'user-space-index', params: { user_id: messageStore.activePeer.user_id } }"
                    class="flex items-center gap-2.5 min-w-0 flex-1"
                  >
                    <div class="avatar shrink-0">
                      <div class="w-10 rounded-full">
                        <img :src="messageStore.activePeer.photo" alt="">
                      </div>
                    </div>
                    <div class="min-w-0">
                      <div class="font-bold text-sm truncate">{{ messageStore.activePeer.username }}</div>
                      <div class="text-xs opacity-60 truncate">查看个人主页</div>
                    </div>
                  </RouterLink>
                  <button
                    type="button"
                    @click="handleToggleFollow"
                    :disabled="followLoading"
                    class="btn btn-xs shrink-0"
                    :class="messageStore.chatMeta.i_follow_peer ? 'btn-outline' : 'btn-neutral'"
                  >
                    {{ messageStore.chatMeta.is_mutual ? '互相关注' : (messageStore.chatMeta.i_follow_peer ? '已关注' : '关注对方') }}
                  </button>
                </div>

                <!-- 免打扰与置顶聊天 -->
                <div class="rounded-xl bg-base-100 border border-base-content/20 divide-y divide-base-content/15">
                  <label class="flex items-center justify-between px-3.5 py-3 cursor-pointer">
                    <span class="text-sm">消息免打扰</span>
                    <input
                      type="checkbox"
                      class="toggle toggle-sm toggle-primary border border-base-content/35 bg-base-content/20 checked:border-primary checked:bg-primary"
                      :checked="messageStore.chatMeta.is_muted"
                      :disabled="settingLoading"
                      @change="handleToggleMute($event.target.checked)"
                    >
                  </label>
                  <label class="flex items-center justify-between px-3.5 py-3 cursor-pointer">
                    <span class="text-sm">置顶聊天</span>
                    <input
                      type="checkbox"
                      class="toggle toggle-sm toggle-primary border border-base-content/35 bg-base-content/20 checked:border-primary checked:bg-primary"
                      :checked="messageStore.chatMeta.is_pinned"
                      :disabled="settingLoading"
                      @change="handleTogglePin($event.target.checked)"
                    >
                  </label>
                </div>

                <!-- 清空记录与举报 -->
                <div class="rounded-xl bg-base-100 border border-base-content/20 divide-y divide-base-content/15">
                  <div class="px-3.5 py-3">
                    <button
                      v-if="!confirmingClear"
                      type="button"
                      @click="confirmingClear = true"
                      class="flex w-full items-center justify-between text-sm text-left cursor-pointer"
                    >
                      <span>清空聊天记录</span>
                      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="size-4 opacity-50">
                        <path stroke-linecap="round" stroke-linejoin="round" d="M9 18l6-6-6-6" />
                      </svg>
                    </button>
                    <div v-else class="space-y-2">
                      <p class="text-xs opacity-75">仅清空你自己的本地会话视图，对方仍保留消息。确认清空吗？</p>
                      <div class="flex justify-end gap-2">
                        <button type="button" @click="confirmingClear = false" class="btn btn-ghost btn-xs">取消</button>
                        <button
                          type="button"
                          @click="handleClearHistory"
                          :disabled="clearLoading"
                          class="btn btn-error btn-xs"
                        >
                          {{ clearLoading ? '清空中' : '确认清空' }}
                        </button>
                      </div>
                    </div>
                  </div>

                  <button
                    type="button"
                    @click="openReportPage"
                    class="flex w-full items-center justify-between px-3.5 py-3 text-sm text-left cursor-pointer hover:bg-base-200/40 rounded-b-xl"
                  >
                    <span>举报</span>
                    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" class="size-4 opacity-50">
                      <path stroke-linecap="round" stroke-linejoin="round" d="M9 18l6-6-6-6" />
                    </svg>
                  </button>
                </div>

                <p v-if="infoFeedback" class="text-xs text-success px-1">{{ infoFeedback }}</p>
                <p v-if="infoFeedbackError" class="text-xs text-error px-1">{{ infoFeedbackError }}</p>
              </div>

              <!-- 举报子页面 -->
              <form v-else @submit.prevent="handleSubmitReport" class="flex-1 overflow-y-auto p-3 space-y-3">
                <div class="rounded-xl bg-base-100 border border-base-content/20 p-3 space-y-2">
                  <div class="text-xs font-medium opacity-75">选择举报原因</div>
                  <div class="flex flex-wrap gap-1.5">
                    <button
                      v-for="item in reportReasons"
                      :key="item"
                      type="button"
                      @click="reportReason = item"
                      class="btn btn-xs"
                      :class="reportReason === item ? 'btn-neutral' : 'btn-outline'"
                    >
                      {{ item }}
                    </button>
                  </div>
                </div>

                <div class="rounded-xl bg-base-100 border border-base-content/20 p-3 space-y-1.5">
                  <div class="text-xs font-medium opacity-75">补充说明（可选）</div>
                  <textarea
                    v-model="reportDetail"
                    rows="4"
                    maxlength="500"
                    placeholder="请简要说明对方存在的问题..."
                    class="textarea textarea-bordered textarea-sm w-full resize-none"
                  ></textarea>
                </div>

                <p v-if="infoFeedbackError" class="text-xs text-error px-1">{{ infoFeedbackError }}</p>

                <button
                  type="submit"
                  :disabled="reportLoading"
                  class="btn btn-neutral btn-sm w-full"
                >
                  {{ reportLoading ? '提交中...' : '提交举报' }}
                </button>
              </form>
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
