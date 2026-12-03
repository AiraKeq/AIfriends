<script setup>
import { nextTick, onBeforeUnmount, onMounted, useTemplateRef } from 'vue'
import { useRouter } from 'vue-router'
import { useNotificationStore } from '@/stores/notification.js'
import NotificationIcon from '@/components/navbar/icons/NotificationIcon.vue'

const router = useRouter()
const notificationStore = useNotificationStore()
const sentinelRef = useTemplateRef('sentinel-ref')

function checkSentinelVisible() {
  if (!sentinelRef.value) return false
  const rect = sentinelRef.value.getBoundingClientRect()
  return rect.top < window.innerHeight && rect.bottom > 0
}

async function loadMore() {
  if (notificationStore.isLoading || !notificationStore.hasMore) return
  const rows = await notificationStore.fetchList()
  if (rows.length > 0) {
    await nextTick()
    if (checkSentinelVisible()) {
      await loadMore()
    }
  }
}

async function switchFilter(filter) {
  if (notificationStore.activeFilter === filter && notificationStore.notifications.length > 0) {
    return
  }
  await notificationStore.fetchList({ reset: true, filter })
  await nextTick()
  if (checkSentinelVisible()) {
    await loadMore()
  }
}

async function handleItemAction(item) {
  if (!item.is_read) {
    await notificationStore.markAsRead(item.id)
  }
  if (item.link) {
    await router.push(item.link)
  }
}

let observer = null
onMounted(async () => {
  await notificationStore.fetchList({ reset: true, filter: notificationStore.activeFilter })
  await nextTick()
  if (checkSentinelVisible()) {
    await loadMore()
  }

  observer = new IntersectionObserver(
    entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          loadMore()
        }
      })
    },
    { root: null, rootMargin: '2px', threshold: 0 }
  )

  if (sentinelRef.value) {
    observer.observe(sentinelRef.value)
  }
})

onBeforeUnmount(() => {
  observer?.disconnect()
})
</script>

<template>
  <div class="flex flex-col items-center px-4 pb-12">
    <div class="card w-full max-w-2xl bg-base-100/95 backdrop-blur-xs border border-base-content/25 shadow-md mt-8 sm:mt-10">
      <div class="card-body gap-4">
        <!-- 头部：标题 + 未读数 + 全部标为已读 -->
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div class="flex items-center gap-2">
            <NotificationIcon />
            <h3 class="text-lg font-bold">消息通知</h3>
            <span v-if="notificationStore.unreadCount > 0" class="badge badge-error badge-sm">
              {{ notificationStore.unreadCount }} 未读
            </span>
          </div>

          <button
            @click="notificationStore.markAllAsRead()"
            :disabled="notificationStore.unreadCount === 0"
            class="btn btn-ghost btn-sm"
          >
            全部标为已读
          </button>
        </div>

        <!-- 筛选切换：全部 / 未读 -->
        <div class="flex items-center gap-2">
          <button
            @click="switchFilter('all')"
            class="btn btn-sm"
            :class="notificationStore.activeFilter === 'all' ? 'btn-neutral' : 'btn-ghost'"
          >
            全部
          </button>
          <button
            @click="switchFilter('unread')"
            class="btn btn-sm"
            :class="notificationStore.activeFilter === 'unread' ? 'btn-neutral' : 'btn-ghost'"
          >
            未读
          </button>
        </div>

        <!-- 通知列表 -->
        <div v-if="notificationStore.notifications.length > 0" class="flex flex-col gap-3">
          <div
            v-for="item in notificationStore.notifications"
            :key="item.id"
            class="rounded-box p-4 border transition-colors"
            :class="item.is_read ? 'bg-base-200/75 border-base-content/20 opacity-75' : 'bg-base-200 border-primary/55 shadow-xs'"
          >
            <div class="flex items-start justify-between gap-3">
              <div class="min-w-0 flex-1 space-y-1.5">
                <div class="flex flex-wrap items-center gap-2">
                  <span
                    v-if="!item.is_read"
                    class="inline-block size-2 rounded-full bg-error shrink-0"
                    title="未读"
                  ></span>
                  <span
                    class="badge badge-xs"
                    :class="item.category === 'qq_bind' ? 'badge-info' : 'badge-neutral'"
                  >
                    {{ item.category_display }}
                  </span>
                  <span class="font-bold text-sm sm:text-base wrap-break-word">{{ item.title }}</span>
                </div>

                <p v-if="item.content" class="text-sm opacity-80 whitespace-pre-line wrap-break-word">
                  {{ item.content }}
                </p>

                <div class="text-xs opacity-55">{{ item.create_time }}</div>
              </div>

              <div class="flex shrink-0 flex-col items-end gap-1.5 sm:flex-row sm:items-center">
                <button
                  v-if="item.link"
                  @click="handleItemAction(item)"
                  class="btn btn-neutral btn-xs"
                >
                  查看
                </button>
                <button
                  v-if="!item.is_read"
                  @click="notificationStore.markAsRead(item.id)"
                  class="btn btn-ghost btn-xs"
                >
                  标为已读
                </button>
                <button
                  @click="notificationStore.removeNotification(item.id)"
                  class="btn btn-ghost btn-xs text-error"
                >
                  删除
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- 空状态 -->
        <div
          v-else-if="!notificationStore.isLoading"
          class="flex flex-col items-center justify-center rounded-box bg-base-200/75 border border-base-content/20 py-14 text-center opacity-70"
        >
          <NotificationIcon class="size-8 mb-2 opacity-60" />
          <p class="text-sm">
            {{ notificationStore.activeFilter === 'unread' ? '暂无未读通知' : '暂无通知消息' }}
          </p>
        </div>

        <div ref="sentinel-ref" class="h-1"></div>
        <div v-if="notificationStore.isLoading" class="text-center text-sm opacity-60">加载中...</div>
        <div
          v-else-if="notificationStore.notifications.length > 0 && !notificationStore.hasMore"
          class="text-center text-xs opacity-50"
        >
          没有更多通知了
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>

</style>
