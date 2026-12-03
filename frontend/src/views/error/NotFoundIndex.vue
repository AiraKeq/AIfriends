<script setup>
</script>

<template>
  <div class="flex min-h-[60vh] items-center justify-center px-4">
    <div class="rounded-box bg-base-100/95 backdrop-blur-xs border border-base-content/25 px-8 py-10 text-center shadow-md space-y-3">
      <div class="text-2xl font-bold">404</div>
      <p class="text-sm opacity-75">页面不存在</p>
      <RouterLink :to="{ name: 'homepage-index' }" class="btn btn-neutral btn-sm mt-2">
        返回首页
      </RouterLink>
    </div>
  </div>
</template>

<style scoped>
</style>
