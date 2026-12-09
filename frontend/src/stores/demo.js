import { ref } from 'vue'
import { defineStore } from 'pinia'

const SESSION_KEY = 'aifriends_demo_session_id'
const TOKEN_KEY = 'aifriends_demo_token'

export const useDemoStore = defineStore('demo', () => {
    const guestSessionId = ref(sessionStorage.getItem(SESSION_KEY) || '')
    const guestToken = ref(sessionStorage.getItem(TOKEN_KEY) || '')
    const maxTurns = ref(5)
    const remainingTurnsByFriend = ref({})

    function setDemoSession(payload = {}) {
        if (payload.guest_session_id) {
            guestSessionId.value = payload.guest_session_id
            sessionStorage.setItem(SESSION_KEY, payload.guest_session_id)
        }
        if (payload.guest_token) {
            guestToken.value = payload.guest_token
            sessionStorage.setItem(TOKEN_KEY, payload.guest_token)
        }
        if (typeof payload.max_turns === 'number') {
            maxTurns.value = payload.max_turns
        }
        const friendId = payload.friend?.id
        if (friendId && typeof payload.remaining_turns === 'number') {
            remainingTurnsByFriend.value = {
                ...remainingTurnsByFriend.value,
                [friendId]: payload.remaining_turns,
            }
        }
    }

    function setRemainingTurns(friendId, remaining) {
        if (!friendId || typeof remaining !== 'number') return
        remainingTurnsByFriend.value = {
            ...remainingTurnsByFriend.value,
            [friendId]: remaining,
        }
    }

    function clear() {
        guestSessionId.value = ''
        guestToken.value = ''
        remainingTurnsByFriend.value = {}
        sessionStorage.removeItem(SESSION_KEY)
        sessionStorage.removeItem(TOKEN_KEY)
    }

    return {
        guestSessionId,
        guestToken,
        maxTurns,
        remainingTurnsByFriend,
        setDemoSession,
        setRemainingTurns,
        clear,
    }
})
