<script setup>
import {ref, useTemplateRef} from "vue";
import api from "@/js/http/api.js";

const props = defineProps(['friendId']);

const modalRef = useTemplateRef('memory-modal-ref');
const loading = ref(false);
const saving = ref(false);
const facts = ref([]);
const newFact = ref('');
const sessionSummary = ref('');
const characterName = ref('');
const statusMsg = ref('');
const errorMsg = ref('');

async function loadMemory() {
  if (!props.friendId) return;
  loading.value = true;
  errorMsg.value = '';
  statusMsg.value = '';
  try {
    const res = await api.get('/api/friend/memory/', {
      params: { friend_id: props.friendId },
    });
    if (res.data.result === 'success') {
      characterName.value = res.data.character_name || '';
      facts.value = [...(res.data.facts || [])];
      sessionSummary.value = res.data.session_summary || '';
    } else {
      errorMsg.value = res.data.result || '加载失败';
    }
  } catch (err) {
    errorMsg.value = '加载记忆失败';
    console.error(err);
  } finally {
    loading.value = false;
  }
}

async function openModal() {
  modalRef.value?.showModal();
  await loadMemory();
}

async function persistFacts(nextFacts, okTip) {
  saving.value = true;
  errorMsg.value = '';
  statusMsg.value = '';
  try {
    const res = await api.post('/api/friend/memory/', {
      friend_id: props.friendId,
      action: 'save_facts',
      facts: nextFacts,
    });
    if (res.data.result === 'success') {
      facts.value = [...(res.data.facts || [])];
      statusMsg.value = okTip;
    } else {
      errorMsg.value = res.data.result || '保存失败';
    }
  } catch (err) {
    errorMsg.value = '保存失败，请稍后重试';
  } finally {
    saving.value = false;
  }
}

async function addFact() {
  const val = newFact.value.trim();
  if (!val) return;
  if (facts.value.includes(val)) {
    errorMsg.value = '该条事实已存在';
    return;
  }
  const next = [...facts.value, val];
  newFact.value = '';
  await persistFacts(next, '已添加并同步至后续对话');
}

async function removeFact(idx) {
  const next = facts.value.filter((_, i) => i !== idx);
  await persistFacts(next, '已删除该条授权事实');
}

async function clearSection(action) {
  saving.value = true;
  errorMsg.value = '';
  statusMsg.value = '';
  try {
    const res = await api.post('/api/friend/memory/', {
      friend_id: props.friendId,
      action,
    });
    if (res.data.result === 'success') {
      facts.value = [...(res.data.facts || [])];
      sessionSummary.value = res.data.session_summary || '';
      statusMsg.value = action === 'clear_memory' ? '已清空授权事实记忆' : '已清空对话自动摘要';
    }
  } catch (err) {
    errorMsg.value = '清空失败';
  } finally {
    saving.value = false;
  }
}

defineExpose({
  openModal,
});
</script>

<template>
  <dialog ref="memory-modal-ref" class="modal">
    <div class="modal-box max-w-lg bg-base-100 border border-base-content/20 space-y-4">
      <div class="flex items-center justify-between gap-2">
        <div>
          <h3 class="font-bold text-base">长期记忆与对话摘要管理</h3>
          <p class="text-xs opacity-70 mt-0.5">
            授权事实仅在您确认后保存；10 轮对话摘要独立维护，互不覆盖。
          </p>
        </div>
        <button type="button" class="btn btn-sm btn-circle btn-ghost" @click="modalRef?.close()">✕</button>
      </div>

      <div v-if="loading" class="py-6 text-center text-sm opacity-70">加载中...</div>

      <template v-else>
        <!-- 已授权长期事实 -->
        <div class="rounded-box border border-base-content/15 bg-base-200/60 p-3 space-y-2.5">
          <div class="flex items-center justify-between gap-2">
            <span class="text-sm font-semibold">用户授权事实（已确认保存）</span>
            <button
              v-if="facts.length"
              type="button"
              class="btn btn-ghost btn-xs text-error"
              :disabled="saving"
              @click="clearSection('clear_memory')"
            >
              清空事实
            </button>
          </div>

          <div v-if="facts.length" class="space-y-1.5 max-h-40 overflow-y-auto">
            <div
              v-for="(fact, idx) in facts"
              :key="idx"
              class="flex items-start justify-between gap-2 rounded-lg border border-base-content/10 bg-base-100 px-2.5 py-1.5 text-xs"
            >
              <span class="break-words flex-1">{{ fact }}</span>
              <button
                type="button"
                class="btn btn-ghost btn-xs text-error shrink-0 px-1"
                :disabled="saving"
                @click="removeFact(idx)"
              >
                删除
              </button>
            </div>
          </div>
          <p v-else class="text-xs opacity-60">暂无已授权保存的个人事实。</p>

          <div class="flex gap-2">
            <input
              v-model="newFact"
              type="text"
              placeholder="手动补充一条记忆（如：用户偏好简短回复）"
              class="input input-bordered input-xs flex-1"
              @keyup.enter="addFact"
            />
            <button type="button" class="btn btn-neutral btn-xs" :disabled="saving || !newFact.trim()" @click="addFact">
              保存
            </button>
          </div>
        </div>

        <!-- 周期自动摘要 -->
        <div class="rounded-box border border-base-content/15 bg-base-200/60 p-3 space-y-2">
          <div class="flex items-center justify-between gap-2">
            <span class="text-sm font-semibold">近期对话摘要（每 10 轮自动更新）</span>
            <button
              v-if="sessionSummary"
              type="button"
              class="btn btn-ghost btn-xs text-error"
              :disabled="saving"
              @click="clearSection('clear_summary')"
            >
              清空摘要
            </button>
          </div>
          <p v-if="sessionSummary" class="text-xs whitespace-pre-wrap break-words bg-base-100 rounded-lg p-2.5 border border-base-content/10 max-h-36 overflow-y-auto">
            {{ sessionSummary }}
          </p>
          <p v-else class="text-xs opacity-60">暂无自动摘要（累计对话满 10 轮后后台自动整理）。</p>
        </div>
      </template>

      <p v-if="statusMsg" class="text-xs text-success">{{ statusMsg }}</p>
      <p v-if="errorMsg" class="text-xs text-error">{{ errorMsg }}</p>
    </div>
  </dialog>
</template>

<style scoped>
</style>
