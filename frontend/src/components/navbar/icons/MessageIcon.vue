<template>
  <!-- 选中态：蓝色实心气泡 + 两个白点 -->
  <svg v-if="active" viewBox="0 0 24 24" fill="none" class="size-5">
    <path
      d="M12 3.5C6.8 3.5 2.75 7.2 2.75 11.75C2.75 16.3 6.8 20 12 20C13.05 20 14.08 19.85 15.05 19.56L18.2 21.15C18.75 21.42 19.35 20.95 19.22 20.34L18.72 17.85C20.32 16.35 21.25 14.18 21.25 11.75C21.25 7.2 17.2 3.5 12 3.5Z"
      fill="#0095ff"
    />
    <circle cx="9.6" cy="11.75" r="1.35" fill="#ffffff" />
    <circle cx="14.4" cy="11.75" r="1.35" fill="#ffffff" />
  </svg>

  <!-- 默认态：线框气泡 -->
  <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="size-5">
    <path d="M12 3.75c-4.97 0-9 3.58-9 8s4.03 8 9 8c1.05 0 2.07-.16 3.02-.46l3.38 1.56a.75.75 0 0 0 1.04-.84l-.56-2.66C20.22 15.93 21 13.94 21 11.75c0-4.42-4.03-8-9-8Z" />
  </svg>
</template>

<script setup>
defineProps({
  active: {
    type: Boolean,
    default: false,
  },
})
</script>
