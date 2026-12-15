<script setup>
import { useThemeStore } from '@/stores/theme.js'
import MoonIcon from '@/components/navbar/icons/MoonIcon.vue'
import SunIcon from '@/components/navbar/icons/SunIcon.vue'

const themeStore = useThemeStore()
</script>

<template>
  <button
    type="button"
    @click="themeStore.toggleTheme()"
    :aria-label="themeStore.isDark ? '切换到日间模式' : '切换到夜间模式'"
    :title="themeStore.isDark ? '切换到日间模式' : '切换到夜间模式'"
    class="btn btn-ghost btn-circle shrink-0 overflow-visible bg-base-200/70 border border-base-content/20 hover:border-[var(--aifriends-default-link)]/50 hover:text-[var(--aifriends-default-link)]"
  >
    <span class="swap swap-rotate" :class="{ 'swap-active': themeStore.isDark }">
      <SunIcon class="swap-on" />
      <MoonIcon class="swap-off" />
    </span>
  </button>
</template>
