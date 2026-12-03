import { ref } from 'vue'
import { defineStore } from 'pinia'
import api from '@/js/http/api.js'

export const useMessageStore = defineStore('message', () => {
    const unreadCount = ref(0)
    const conversations = ref([])
    const activePeer = ref(null)
    const messages = ref([])
    const chatMeta = ref({
        is_mutual: false,
        i_follow_peer: false,
        peer_follows_me: false,
        is_muted: false,
        is_pinned: false,
        sent_by_me_count: 0,
        can_send: true,
    })
    const isLoadingConversations = ref(false)
    const isLoadingMessages = ref(false)
    const isSending = ref(false)

    async function fetchUnreadCount() {
        try {
            const res = await api.get('/api/message/unread_count/')
            if (res.data?.result === 'success') {
                unreadCount.value = res.data.unread_count ?? 0
            }
        } catch {
            // 未登录或网络波动时静默
        }
    }

    async function fetchConversations() {
        isLoadingConversations.value = true
        try {
            const res = await api.get('/api/message/conversations/')
            if (res.data?.result === 'success') {
                conversations.value = res.data.conversations || []
                unreadCount.value = res.data.unread_count ?? unreadCount.value
            }
        } catch (err) {
            console.log(err)
        } finally {
            isLoadingConversations.value = false
        }
    }

    async function openConversation(peerUserId, { silent = false } = {}) {
        if (!peerUserId) return false
        if (!silent) {
            isLoadingMessages.value = true
        }
        try {
            const res = await api.get('/api/message/history/', {
                params: { peer_user_id: peerUserId },
            })
            if (res.data?.result === 'success') {
                activePeer.value = res.data.peer
                messages.value = res.data.messages || []
                chatMeta.value = {
                    is_mutual: Boolean(res.data.is_mutual),
                    i_follow_peer: Boolean(res.data.i_follow_peer),
                    peer_follows_me: Boolean(res.data.peer_follows_me),
                    is_muted: Boolean(res.data.is_muted),
                    is_pinned: Boolean(res.data.is_pinned),
                    sent_by_me_count: res.data.sent_by_me_count ?? 0,
                    can_send: Boolean(res.data.can_send),
                }
                unreadCount.value = res.data.unread_count ?? unreadCount.value

                const conv = conversations.value.find(c => c.peer.user_id === Number(peerUserId))
                if (conv) {
                    conv.unread_count = 0
                    conv.is_mutual = chatMeta.value.is_mutual
                    conv.is_muted = chatMeta.value.is_muted
                    conv.is_pinned = chatMeta.value.is_pinned
                    conv.can_send = chatMeta.value.can_send
                    conv.sent_by_me_count = chatMeta.value.sent_by_me_count
                }
                return true
            }
        } catch (err) {
            console.log(err)
        } finally {
            if (!silent) {
                isLoadingMessages.value = false
            }
        }
        return false
    }

    async function sendMessage(content) {
        if (!activePeer.value || isSending.value) return { ok: false, error: '未选择对话用户' }
        const text = (content || '').trim()
        if (!text) return { ok: false, error: '消息内容不能为空' }

        isSending.value = true
        try {
            const res = await api.post('/api/message/send/', {
                peer_user_id: activePeer.value.user_id,
                content: text,
            })
            if (res.data?.result === 'success') {
                messages.value.push(res.data.message)
                chatMeta.value.is_mutual = Boolean(res.data.is_mutual)
                chatMeta.value.sent_by_me_count = res.data.sent_by_me_count ?? chatMeta.value.sent_by_me_count + 1
                chatMeta.value.can_send = Boolean(res.data.can_send)
                await fetchConversations()
                return { ok: true }
            }
            return { ok: false, error: res.data?.message || res.data?.result || '发送失败' }
        } catch (err) {
            const data = err?.response?.data
            if (data && data.result === 'forbidden') {
                chatMeta.value.is_mutual = false
                chatMeta.value.can_send = false
                chatMeta.value.sent_by_me_count = data.sent_by_me_count ?? chatMeta.value.sent_by_me_count
                return { ok: false, error: data.message }
            }
            return { ok: false, error: data?.result || '发送失败，请稍后重试' }
        } finally {
            isSending.value = false
        }
    }

    async function toggleFollowActivePeer() {
        if (!activePeer.value) return false
        try {
            const res = await api.post('/api/user/follow/toggle/', {
                target_user_id: activePeer.value.user_id,
            })
            if (res.data?.result === 'success') {
                await openConversation(activePeer.value.user_id, { silent: true })
                await fetchConversations()
                return true
            }
        } catch (err) {
            console.log(err)
        }
        return false
    }

    async function updateActiveConversationSetting(patch) {
        if (!activePeer.value) return false
        try {
            const res = await api.post('/api/message/setting/', {
                peer_user_id: activePeer.value.user_id,
                ...patch,
            })
            if (res.data?.result === 'success') {
                chatMeta.value.is_muted = Boolean(res.data.is_muted)
                chatMeta.value.is_pinned = Boolean(res.data.is_pinned)
                unreadCount.value = res.data.unread_count ?? unreadCount.value
                await fetchConversations()
                return true
            }
        } catch (err) {
            console.log(err)
        }
        return false
    }

    async function clearActiveConversation() {
        if (!activePeer.value) return false
        try {
            const res = await api.post('/api/message/clear/', {
                peer_user_id: activePeer.value.user_id,
            })
            if (res.data?.result === 'success') {
                messages.value = []
                unreadCount.value = res.data.unread_count ?? unreadCount.value
                await fetchConversations()
                return true
            }
        } catch (err) {
            console.log(err)
        }
        return false
    }

    async function reportActivePeer(reason, detail = '') {
        if (!activePeer.value) return { ok: false, error: '未选择对话用户' }
        try {
            const res = await api.post('/api/message/report/', {
                peer_user_id: activePeer.value.user_id,
                reason,
                detail,
            })
            if (res.data?.result === 'success') {
                return { ok: true }
            }
            return { ok: false, error: res.data?.result || '举报失败' }
        } catch (err) {
            return { ok: false, error: err?.response?.data?.result || '举报提交失败，请稍后重试' }
        }
    }

    function reset() {
        unreadCount.value = 0
        conversations.value = []
        activePeer.value = null
        messages.value = []
        chatMeta.value = {
            is_mutual: false,
            i_follow_peer: false,
            peer_follows_me: false,
            is_muted: false,
            is_pinned: false,
            sent_by_me_count: 0,
            can_send: true,
        }
        isLoadingConversations.value = false
        isLoadingMessages.value = false
        isSending.value = false
    }

    return {
        unreadCount,
        conversations,
        activePeer,
        messages,
        chatMeta,
        isLoadingConversations,
        isLoadingMessages,
        isSending,
        fetchUnreadCount,
        fetchConversations,
        openConversation,
        sendMessage,
        toggleFollowActivePeer,
        updateActiveConversationSetting,
        clearActiveConversation,
        reportActivePeer,
        reset,
    }
})
