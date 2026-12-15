import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

const STORAGE_KEY = 'aifriends_theme'

function resolveInitialTheme() {
    try {
        const saved = localStorage.getItem(STORAGE_KEY)
        if (saved === 'dark' || saved === 'light') {
            return saved
        }
    } catch {
        // 忽略存储读取异常
    }
    if (typeof window !== 'undefined' && window.matchMedia?.('(prefers-color-scheme: dark)').matches) {
        return 'dark'
    }
    return 'light'
}

function applyThemeToDom(theme) {
    if (typeof document === 'undefined') return
    const root = document.documentElement
    root.setAttribute('data-theme', theme)
    root.classList.toggle('dark', theme === 'dark')
    root.style.colorScheme = theme
    // 清理此前自定义字色残留的样式属性与存储，恢复各模式默认
    root.style.removeProperty('--color-base-content')
    root.style.removeProperty('--aifriends-link-color')
    try {
        localStorage.removeItem('aifriends_font_colors')
    } catch {
        // 忽略存储清理异常
    }
}

export const useThemeStore = defineStore('theme', () => {
    const theme = ref(resolveInitialTheme())
    applyThemeToDom(theme.value)

    const isDark = computed(() => theme.value === 'dark')

    function setTheme(nextTheme) {
        const normalized = nextTheme === 'dark' ? 'dark' : 'light'
        theme.value = normalized
        applyThemeToDom(normalized)
        try {
            localStorage.setItem(STORAGE_KEY, normalized)
        } catch {
            // 忽略存储写入异常
        }
    }

    function toggleTheme() {
        setTheme(isDark.value ? 'light' : 'dark')
    }

    return {
        theme,
        isDark,
        setTheme,
        toggleTheme,
    }
})
