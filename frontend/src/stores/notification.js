import { ref } from 'vue'
import { defineStore } from 'pinia'
import api from '@/js/http/api.js'

export const useNotificationStore = defineStore('notification', () => {
    const unreadCount = ref(0)
    const notifications = ref([])
    const isLoading = ref(false)
    const hasMore = ref(true)
    const activeFilter = ref('all') // 'all' | 'unread'

    async function fetchUnreadCount() {
        try {
            const res = await api.get('/api/notification/unread_count/')
            if (res.data?.result === 'success') {
                unreadCount.value = res.data.unread_count ?? 0
            }
        } catch (err) {
            // 未登录或网络波动时静默，不阻断主流程
        }
    }

    async function fetchList({ reset = false, filter = activeFilter.value } = {}) {
        if (reset) {
            activeFilter.value = filter
            notifications.value = []
            hasMore.value = true
        }
        if (isLoading.value || !hasMore.value) return []

        isLoading.value = true
        let rows = []
        try {
            const res = await api.get('/api/notification/get_list/', {
                params: {
                    items_count: notifications.value.length,
                    filter: activeFilter.value,
                },
            })
            if (res.data?.result === 'success') {
                rows = res.data.notifications || []
                unreadCount.value = res.data.unread_count ?? unreadCount.value
            }
        } catch (err) {
            console.log(err)
        } finally {
            isLoading.value = false
            if (rows.length === 0) {
                hasMore.value = false
            } else {
                notifications.value.push(...rows)
                if (rows.length < 20) {
                    hasMore.value = false
                }
            }
        }
        return rows
    }

    async function markAsRead(notificationId) {
        const target = notifications.value.find(item => item.id === notificationId)
        if (target && target.is_read) return true
        try {
            const res = await api.post('/api/notification/read/', {
                notification_id: notificationId,
            })
            if (res.data?.result === 'success') {
                unreadCount.value = res.data.unread_count ?? Math.max(0, unreadCount.value - 1)
                if (target) {
                    target.is_read = true
                }
                if (activeFilter.value === 'unread') {
                    notifications.value = notifications.value.filter(item => item.id !== notificationId)
                }
                return true
            }
        } catch (err) {
            console.log(err)
        }
        return false
    }

    async function markAllAsRead() {
        if (unreadCount.value === 0) return true
        try {
            const res = await api.post('/api/notification/read/', { all: true })
            if (res.data?.result === 'success') {
                unreadCount.value = 0
                if (activeFilter.value === 'unread') {
                    notifications.value = []
                    hasMore.value = false
                } else {
                    notifications.value.forEach(item => {
                        item.is_read = true
                    })
                }
                return true
            }
        } catch (err) {
            console.log(err)
        }
        return false
    }

    async function removeNotification(notificationId) {
        try {
            const res = await api.post('/api/notification/remove/', {
                notification_id: notificationId,
            })
            if (res.data?.result === 'success') {
                unreadCount.value = res.data.unread_count ?? unreadCount.value
                notifications.value = notifications.value.filter(item => item.id !== notificationId)
                return true
            }
        } catch (err) {
            console.log(err)
        }
        return false
    }

    function reset() {
        unreadCount.value = 0
        notifications.value = []
        isLoading.value = false
        hasMore.value = true
        activeFilter.value = 'all'
    }

    return {
        unreadCount,
        notifications,
        isLoading,
        hasMore,
        activeFilter,
        fetchUnreadCount,
        fetchList,
        markAsRead,
        markAllAsRead,
        removeNotification,
        reset,
    }
})
