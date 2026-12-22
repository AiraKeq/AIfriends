/*
 * 功能：在每个请求头里自动添加`access token`。
 * 然后拦截请求结果，如果返回结果是身份认证失败（401），
 * 则说明`access_token`过期了，
 * 那么先用`cookie`中的`refresh_token`刷新`access_token`。
 * 如果刷新失败则说明`refreh_token`也过期了，
 * 则调用`user.logout()`在浏览器内存中删除登录状态；
 * 如果刷新成功，则重新发送原请求。
*/

import axios from "axios"
import {useUserStore} from "@/stores/user.js";
import {useDemoStore} from "@/stores/demo.js";

// 开发时沿用页面主机名，避免 localhost 与 127.0.0.1 跨站；构建后与 Django 同源。
const BASE_URL = import.meta.env.DEV
    ? `${window.location.protocol}//${window.location.hostname}:8000`
    : window.location.origin

const api = axios.create({
    baseURL: BASE_URL,
    withCredentials: true,
})

api.interceptors.request.use(config => {
    const user = useUserStore()
    const demo = useDemoStore()
    if (user.accessToken) {
        config.headers.Authorization = `Bearer ${user.accessToken}`
    } else if (
        !config.headers.Authorization &&
        demo.guestToken &&
        typeof config.url === 'string' &&
        config.url.startsWith('/api/friend/')
    ) {
        config.headers.Authorization = `Bearer ${demo.guestToken}`
        config._isGuestDemo = true
    }
    return config
})

let refreshPromise = null

export function refreshAccessToken() {
    if (!refreshPromise) {
        const user = useUserStore()
        refreshPromise = axios.post(
            `${BASE_URL}/api/user/account/refresh_token/`,
            {},
            {withCredentials: true, timeout: 5000}
        ).then(res => {
            const access = res?.data?.access
            if (!access) {
                throw new Error(res?.data?.result || '刷新登录状态失败')
            }
            user.setAccessToken(access)
            // ★ 补拉一次用户信息 ★
            // 刷新成功只拿到 access，id/username/photo 都还是空的。
            // Navbar 的 UserMenu 要用 user.id 生成个人空间链接，
            // 少了这一步会有一段「有 token 没资料」的空窗。
            api.get('/api/user/account/get_user_info/')
                .then(info => {
                    if (info.data?.result === 'success') {
                        user.setUserInfo(info.data)
                    }
                })
                .catch(() => {})
            return access
        }).catch(error => {
            user.logout()
            throw error
        }).finally(() => {
            refreshPromise = null
        })
    }
    return refreshPromise
}

api.interceptors.response.use(
    response => response,
    async error => {
        const originalRequest = error?.config
        if (!originalRequest) {
            return Promise.reject(error)
        }

        if (
            error.response?.status === 401
            && !originalRequest._retry
            && !originalRequest._isGuestDemo
            && !originalRequest.url?.includes('/api/user/account/refresh_token/')
        ) {
            originalRequest._retry = true
            try {
                const token = await refreshAccessToken()
                originalRequest.headers = originalRequest.headers || {}
                originalRequest.headers.Authorization = `Bearer ${token}`
                return await api(originalRequest)
            } catch (refreshErr) {
                return Promise.reject(refreshErr)
            }
        }

        return Promise.reject(error)
    }
)

export default api