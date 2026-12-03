import { ref } from 'vue'
import { defineStore } from 'pinia'
import api from '@/js/http/api.js'

export const PAGE_LABELS = {
    'homepage-index': '首页',
    'friend-index': '好友',
    'create-index': '创作',
    'notification-index': '通知',
    'message-index': '消息',
    'user-profile-index': '个人资料与设置',
    'user-security-index': '账号与安全',
    'user-security-email': '关联 QQ 邮箱',
    'user-security-password': '修改密码',
    'user-privacy-index': '隐私设置',
    'update-character': '编辑角色',
    'user-space-index': '个人空间',
}

export const useSpaceBgStore = defineStore('spaceBg', () => {
    // 当前正在访问的个人空间主人的空间背景
    const url = ref('')
    const posY = ref(50)
    const opacity = ref(30)
    const visitedIsMe = ref(false)
    const onVisitedSpaceBgUpdated = ref(null)

    // 当前登录用户的全局背景与单页面独立背景字典：{ global: {...}, 'homepage-index': {...} }
    const userBackgrounds = ref({})

    function setSpaceBg(profile, { isMe = false, onUpdate = null } = {}) {
        url.value = profile?.space_background || ''
        posY.value = profile?.space_bg_pos_y ?? 50
        opacity.value = profile?.space_bg_opacity ?? 30
        visitedIsMe.value = Boolean(isMe)
        onVisitedSpaceBgUpdated.value = onUpdate
    }

    function clearSpaceBg() {
        url.value = ''
        posY.value = 50
        opacity.value = 30
        visitedIsMe.value = false
        onVisitedSpaceBgUpdated.value = null
    }

    function setUserBackgrounds(backgrounds) {
        userBackgrounds.value = backgrounds && typeof backgrounds === 'object' ? backgrounds : {}
    }

    function clearUserBackgrounds() {
        userBackgrounds.value = {}
    }

    async function fetchUserBackgrounds() {
        try {
            const res = await api.get('/api/user/backgrounds/')
            if (res.data?.result === 'success') {
                setUserBackgrounds(res.data.backgrounds)
                return true
            }
        } catch {
            // 未配置或加载失败时保持/回退默认背景
        }
        clearUserBackgrounds()
        return false
    }

    async function saveUserBackground({ pageKey = 'global', file = null, posY: nextPosY = 50, opacity: nextOpacity = 30, reset = false }) {
        const formData = new FormData()
        formData.append('page_key', pageKey)
        if (reset) {
            formData.append('reset', 'true')
        } else {
            if (file) {
                formData.append('background_image', file)
            }
            formData.append('pos_y', String(nextPosY))
            formData.append('opacity', String(nextOpacity))
        }
        const res = await api.post('/api/user/backgrounds/', formData)
        if (res.data?.result === 'success') {
            setUserBackgrounds(res.data.backgrounds)
        }
        return res.data
    }

    function resolveForRoute(routeName) {
        if (routeName === 'user-space-index') {
            if (url.value) {
                return {
                    url: url.value,
                    posY: posY.value,
                    opacity: opacity.value,
                }
            }
            const globalBg = userBackgrounds.value.global
            if (globalBg?.image) {
                return {
                    url: globalBg.image,
                    posY: globalBg.pos_y ?? 50,
                    opacity: globalBg.opacity ?? 30,
                }
            }
            return null
        }

        if (routeName && userBackgrounds.value[routeName]?.image) {
            const pageBg = userBackgrounds.value[routeName]
            return {
                url: pageBg.image,
                posY: pageBg.pos_y ?? 50,
                opacity: pageBg.opacity ?? 30,
            }
        }

        const globalBg = userBackgrounds.value.global
        if (globalBg?.image) {
            return {
                url: globalBg.image,
                posY: globalBg.pos_y ?? 50,
                opacity: globalBg.opacity ?? 30,
            }
        }
        return null
    }

    return {
        url,
        posY,
        opacity,
        visitedIsMe,
        onVisitedSpaceBgUpdated,
        userBackgrounds,
        setSpaceBg,
        clearSpaceBg,
        setUserBackgrounds,
        clearUserBackgrounds,
        fetchUserBackgrounds,
        saveUserBackground,
        resolveForRoute,
    }
})
