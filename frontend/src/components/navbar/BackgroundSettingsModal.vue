<script setup>
import { computed, onBeforeUnmount, ref, useTemplateRef } from 'vue'
import { useRoute } from 'vue-router'
import { PAGE_LABELS, useSpaceBgStore } from '@/stores/spaceBg.js'
import BackgroundIcon from '@/components/navbar/icons/BackgroundIcon.vue'
import api from '@/js/http/api.js'

const route = useRoute()
const spaceBgStore = useSpaceBgStore()

const modalRef = useTemplateRef('modal-ref')
const fileInputRef = useTemplateRef('file-input-ref')

const applyToAllPages = ref(false)
const pendingFile = ref(null)
const previewObjectUrl = ref('')
const draftPosY = ref(50)
const draftFade = ref(70)
const isSaving = ref(false)
const errorMessage = ref('')

const routeName = computed(() => String(route.name || 'homepage-index'))
const isOtherUserSpace = computed(
  () => routeName.value === 'user-space-index' && !spaceBgStore.visitedIsMe
)
const currentPageLabel = computed(() => PAGE_LABELS[routeName.value] || '当前页面')

function getScopeBg(allPages) {
  if (allPages) {
    const g = spaceBgStore.userBackgrounds.global
    return g?.image ? { url: g.image, posY: g.pos_y ?? 50, opacity: g.opacity ?? 30 } : null
  }
  if (routeName.value === 'user-space-index') {
    if (!spaceBgStore.visitedIsMe) return null
    return spaceBgStore.url
      ? { url: spaceBgStore.url, posY: spaceBgStore.posY, opacity: spaceBgStore.opacity }
      : null
  }
  const p = spaceBgStore.userBackgrounds[routeName.value]
  return p?.image ? { url: p.image, posY: p.pos_y ?? 50, opacity: p.opacity ?? 30 } : null
}

const currentConfiguredBg = computed(() => getScopeBg(applyToAllPages.value))
const effectiveActiveBg = computed(() => spaceBgStore.resolveForRoute(routeName.value))

const previewSrc = computed(
  () => previewObjectUrl.value || currentConfiguredBg.value?.url || effectiveActiveBg.value?.url || ''
)

const customPageList = computed(() => {
  return Object.entries(spaceBgStore.userBackgrounds)
    .filter(([key, val]) => key !== 'global' && val?.image)
    .map(([key, val]) => ({
      key,
      label: PAGE_LABELS[key] || key,
      ...val,
    }))
})

function clearPreviewObjectUrl() {
  if (previewObjectUrl.value) {
    URL.revokeObjectURL(previewObjectUrl.value)
    previewObjectUrl.value = ''
  }
}

function syncDraftValues({ keepPendingFile = false } = {}) {
  if (!keepPendingFile) {
    pendingFile.value = null
    clearPreviewObjectUrl()
  }
  errorMessage.value = ''
  const targetBg = currentConfiguredBg.value || effectiveActiveBg.value
  draftPosY.value = targetBg?.posY ?? 50
  draftFade.value = targetBg ? Math.max(0, Math.min(90, 100 - targetBg.opacity)) : 70
}

function open() {
  if (isOtherUserSpace.value) {
    applyToAllPages.value = true
  } else {
    const hasPageSpecific = Boolean(getScopeBg(false))
    const hasGlobal = Boolean(getScopeBg(true))
    applyToAllPages.value = !hasPageSpecific && hasGlobal
  }
  syncDraftValues()
  modalRef.value.showModal()
}

function handleToggleAllPages() {
  if (isOtherUserSpace.value) {
    applyToAllPages.value = true
    return
  }
  syncDraftValues({ keepPendingFile: true })
}

function close() {
  modalRef.value?.close()
  pendingFile.value = null
  clearPreviewObjectUrl()
  errorMessage.value = ''
}

function onFileChange(e) {
  const file = e.target.files[0]
  e.target.value = ''
  if (!file) return

  clearPreviewObjectUrl()
  pendingFile.value = file
  previewObjectUrl.value = URL.createObjectURL(file)
  errorMessage.value = ''
}

async function handleSave() {
  if (isSaving.value) return
  if (!applyToAllPages.value && isOtherUserSpace.value) {
    errorMessage.value = '当前正在访问他人个人空间，请开启「应用于所有页面」设置全局背景。'
    return
  }

  const fileToSend = pendingFile.value
  const existingSourceUrl = currentConfiguredBg.value?.url || effectiveActiveBg.value?.url
  if (!fileToSend && !currentConfiguredBg.value && !existingSourceUrl) {
    errorMessage.value = '请先选择一张本地图片'
    return
  }

  isSaving.value = true
  errorMessage.value = ''
  const nextOpacity = Math.max(10, Math.min(100, 100 - draftFade.value))

  try {
    // 若用户只切换了「应用于所有页面」开关但未重新选图，则从当前可见背景抓取一份文件同步过去
    let uploadFile = fileToSend
    if (!uploadFile && !currentConfiguredBg.value && existingSourceUrl) {
      const resp = await fetch(existingSourceUrl)
      const blob = await resp.blob()
      uploadFile = new File([blob], 'background.png', { type: blob.type || 'image/png' })
    }

    if (!applyToAllPages.value && routeName.value === 'user-space-index') {
      const formData = new FormData()
      if (uploadFile) {
        formData.append('background_image', uploadFile)
      }
      formData.append('pos_y', String(draftPosY.value))
      formData.append('opacity', String(nextOpacity))
      const res = await api.post('/api/user/profile/space_background/', formData)
      if (res.data?.result === 'success') {
        if (typeof spaceBgStore.onVisitedSpaceBgUpdated === 'function') {
          spaceBgStore.onVisitedSpaceBgUpdated(res.data)
        } else {
          spaceBgStore.setSpaceBg(res.data, { isMe: true })
        }
        close()
      } else {
        errorMessage.value = res.data?.result || '保存失败'
      }
    } else {
      const targetKey = applyToAllPages.value ? 'global' : routeName.value
      const data = await spaceBgStore.saveUserBackground({
        pageKey: targetKey,
        file: uploadFile,
        posY: draftPosY.value,
        opacity: nextOpacity,
      })
      if (data?.result === 'success') {
        close()
      } else {
        errorMessage.value = data?.result || '保存失败'
      }
    }
  } catch (err) {
    errorMessage.value = '保存背景失败，请稍后重试'
    console.log(err)
  } finally {
    isSaving.value = false
  }
}

async function handleResetCurrent() {
  if (isSaving.value) return
  isSaving.value = true
  errorMessage.value = ''
  try {
    if (!applyToAllPages.value && routeName.value === 'user-space-index') {
      const res = await api.post('/api/user/profile/space_background/', { reset: true })
      if (res.data?.result === 'success') {
        if (typeof spaceBgStore.onVisitedSpaceBgUpdated === 'function') {
          spaceBgStore.onVisitedSpaceBgUpdated(res.data)
        } else {
          spaceBgStore.setSpaceBg(res.data, { isMe: true })
        }
        syncDraftValues()
      }
    } else {
      const targetKey = applyToAllPages.value ? 'global' : routeName.value
      await spaceBgStore.saveUserBackground({ pageKey: targetKey, reset: true })
      syncDraftValues()
    }
  } catch (err) {
    errorMessage.value = '清除失败，请稍后重试'
    console.log(err)
  } finally {
    isSaving.value = false
  }
}

async function handleRemovePageKey(pageKey) {
  if (isSaving.value) return
  isSaving.value = true
  try {
    await spaceBgStore.saveUserBackground({ pageKey, reset: true })
    if (!applyToAllPages.value && routeName.value === pageKey) {
      syncDraftValues()
    }
  } catch (err) {
    console.log(err)
  } finally {
    isSaving.value = false
  }
}

onBeforeUnmount(() => {
  clearPreviewObjectUrl()
})

defineExpose({
  open,
})
</script>

<template>
  <dialog ref="modal-ref" class="modal" @close="pendingFile = null; clearPreviewObjectUrl()">
    <div class="modal-box max-w-2xl space-y-4 border border-base-content/25 shadow-xl">
      <button type="button" @click="close" class="btn btn-sm btn-circle btn-ghost border border-base-content/15 absolute right-2 top-2">✕</button>
      <div class="flex items-center gap-2 pr-8">
        <BackgroundIcon class="text-primary" />
        <h3 class="text-base font-bold">个性化背景</h3>
      </div>

      <!-- 实时预览区 -->
      <div class="relative h-52 w-full overflow-hidden rounded-xl bg-base-200/70 border border-base-content/25 flex items-center justify-center">
        <img
          v-if="previewSrc"
          :src="previewSrc"
          alt="背景预览"
          class="absolute inset-0 h-full w-full object-cover"
          :style="{
            objectPosition: `center ${draftPosY}%`,
            opacity: (100 - draftFade) / 100,
          }"
        >
        <div class="relative z-10 text-center px-6 space-y-2">
          <div v-if="!previewSrc" class="text-sm opacity-75">
            {{ applyToAllPages ? '尚未设置全局背景图' : `「${currentPageLabel}」尚未设置独立背景` }}
          </div>
          <button
            type="button"
            @click="fileInputRef.click()"
            class="btn btn-sm bg-base-100/90 text-base-content border border-base-content/30 hover:bg-base-100 shadow-md backdrop-blur-xs"
          >
            {{ previewSrc ? '选择 / 更换本地图片' : '选择本地图片' }}
          </button>
        </div>
      </div>

      <!-- 是否应用于所有页面开关 -->
      <label class="label cursor-pointer justify-between rounded-xl bg-base-200/80 border border-base-content/20 px-4 py-3">
        <div class="space-y-0.5">
          <div class="text-sm font-bold text-base-content">应用于所有页面</div>
          <div class="text-xs opacity-75 whitespace-normal">
            <template v-if="isOtherUserSpace">
              正在浏览他人空间，目前仅可调整全局背景（所有页面通用）。
            </template>
            <template v-else-if="applyToAllPages">
              开启后将作为全局背景，应用于所有未单独设置背景的页面。
            </template>
            <template v-else>
              关闭时仅应用于当前页面「{{ currentPageLabel }}」。
            </template>
          </div>
        </div>
        <input
          v-model="applyToAllPages"
          type="checkbox"
          class="toggle toggle-primary border border-base-content/35 bg-base-content/20 checked:border-primary checked:bg-primary"
          :disabled="isOtherUserSpace"
          @change="handleToggleAllPages"
        >
      </label>

      <!-- 淡化比例调节 -->
      <div class="space-y-1.5">
        <div class="flex justify-between text-xs">
          <span class="font-medium">背景淡化比例 <span class="opacity-65">（0% 原图最清晰 · 90% 最淡）</span></span>
          <span class="font-bold">{{ draftFade }}%</span>
        </div>
        <input
          v-model.number="draftFade"
          type="range"
          min="0"
          max="90"
          step="5"
          class="range range-sm range-primary w-full rounded-full bg-base-content/15"
        >
      </div>

      <!-- 上下位置调节 -->
      <div class="space-y-1.5">
        <div class="flex justify-between text-xs">
          <span class="font-medium">上下位置调节</span>
          <span class="font-bold">{{ draftPosY }}%</span>
        </div>
        <input
          v-model.number="draftPosY"
          type="range"
          min="0"
          max="100"
          class="range range-sm range-primary w-full rounded-full bg-base-content/15"
        >
      </div>

      <!-- 已设置的各页面独立背景快捷管理 -->
      <div v-if="customPageList.length > 0" class="pt-2 border-t border-base-content/20 space-y-2">
        <div class="text-xs font-medium opacity-75">已单独设置背景的页面（优先级高于全局）：</div>
        <div class="flex flex-wrap gap-2">
          <span
            v-for="item in customPageList"
            :key="item.key"
            class="badge badge-outline border-base-content/30 text-base-content gap-1.5 py-2.5"
          >
            {{ item.label }}
            <button
              type="button"
              @click="handleRemovePageKey(item.key)"
              class="cursor-pointer hover:text-error font-bold"
              title="清除该页面背景"
            >
              ✕
            </button>
          </span>
        </div>
      </div>

      <p v-if="errorMessage" class="text-sm text-error">{{ errorMessage }}</p>

      <div class="modal-action">
        <button
          v-if="currentConfiguredBg"
          type="button"
          @click="handleResetCurrent"
          :disabled="isSaving"
          class="btn btn-outline btn-error mr-auto"
        >
          {{ applyToAllPages ? '清除全局背景' : '清除当前页背景' }}
        </button>
        <button type="button" @click="close" class="btn btn-outline border-base-content/25">关闭</button>
        <button
          type="button"
          @click="handleSave"
          :disabled="isSaving"
          class="btn btn-primary text-primary-content"
        >
          {{ isSaving ? '保存中...' : '保存应用' }}
        </button>
      </div>
    </div>

    <input ref="file-input-ref" type="file" accept="image/*" class="hidden" @change="onFileChange">
  </dialog>
</template>
