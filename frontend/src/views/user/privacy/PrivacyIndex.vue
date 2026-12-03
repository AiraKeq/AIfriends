<script setup>
import PrivacySettingsPanel from '@/views/user/security/components/PrivacySettingsPanel.vue'
</script>

<template>
  <div class="flex flex-col items-center px-4 pb-12">
    <div class="card w-full max-w-2xl bg-base-100/95 backdrop-blur-xs border border-base-content/25 shadow-md mt-8 sm:mt-14">
      <div class="card-body">
        <PrivacySettingsPanel />
      </div>
    </div>
  </div>
</template>
