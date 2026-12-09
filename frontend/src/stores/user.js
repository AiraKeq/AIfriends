import {ref} from 'vue'
import { defineStore } from 'pinia'
import { useSpaceBgStore } from '@/stores/spaceBg.js'
import { useDemoStore } from '@/stores/demo.js'

export const useUserStore = defineStore('user', () => {
    const id = ref()
    const username = ref('')
    const photo = ref('http://127.0.0.1:8000/media/user/photos/default.png')
    const profile = ref('')
    const showFollowing = ref(true)
    const showFollowers = ref(true)
    const accessToken = ref('')
    const hasPulledUserInfo = ref(false)

    function isLogin(){
        return !!accessToken.value  //必须带value
    }

    function setAccessToken(token){
        accessToken.value = token
        if (token) {
            useDemoStore().clear()
        }
    }

    function setUserInfo(data){
        id.value = data.user_id
        username.value = data.username
        photo.value = data.photo
        profile.value = data.profile
        if (typeof data.show_following === 'boolean') {
            showFollowing.value = data.show_following
        }
        if (typeof data.show_followers === 'boolean') {
            showFollowers.value = data.show_followers
        }
        if (data.backgrounds && typeof data.backgrounds === 'object') {
            useSpaceBgStore().setUserBackgrounds(data.backgrounds)
        }
    }

    function logout(){
        id.value = 0
        username.value = ''
        photo.value = ''
        profile.value = ''
        showFollowing.value = true
        showFollowers.value = true
        accessToken.value = ''
        useSpaceBgStore().clearUserBackgrounds()
    }

    function setHasPulledUserInfo(newStatus){
        hasPulledUserInfo.value = newStatus
    }

    return {
        id,
        username,
        photo,
        profile,
        showFollowing,
        showFollowers,
        accessToken,
        setAccessToken,
        setUserInfo,
        logout,
        isLogin,
        setHasPulledUserInfo,
        hasPulledUserInfo,
    }
})


