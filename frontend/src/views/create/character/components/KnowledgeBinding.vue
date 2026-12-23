<script setup>
import {computed, ref, watch} from "vue";
import api from "@/js/http/api.js";
import KnowledgePreviewModal from "@/components/knowledge/KnowledgePreviewModal.vue";

const props = defineProps({
  characterId: {
    type: [Number, String],
    default: null,
  },
  curScope: {
    type: String,
    default: 'hybrid_global',
  },
});

const myScope = ref(props.curScope || 'hybrid_global');
const docs = ref([]);
const pendingFiles = ref([]);
const loading = ref(false);
const uploading = ref(false);
const statusMsg = ref('');
const errorMsg = ref('');
const fileInputRef = ref(null);
const previewModalRef = ref(null);

const isEditMode = computed(() => Boolean(props.characterId));

watch(
  () => props.curScope,
  newVal => {
    if (newVal) myScope.value = newVal;
  }
);

async function fetchCharacterDocs() {
  if (!props.characterId) return;
  loading.value = true;
  errorMsg.value = '';
  try {
    const res = await api.get('/api/knowledge/documents/', {
      params: { character_id: props.characterId },
    });
    if (res.data.result === 'success') {
      docs.value = res.data.documents || [];
      if (res.data.character?.knowledge_scope) {
        myScope.value = res.data.character.knowledge_scope;
      }
    }
  } catch (err) {
    errorMsg.value = '加载角色知识库失败';
    console.error(err);
  } finally {
    loading.value = false;
  }
}

watch(
  () => props.characterId,
  newId => {
    if (newId) fetchCharacterDocs();
  },
  { immediate: true }
);

function handleFileSelect(e) {
  const files = Array.from(e.target.files || []);
  e.target.value = '';
  if (!files.length) return;
  errorMsg.value = '';
  statusMsg.value = '';

  if (!isEditMode.value) {
    for (const f of files) {
      if (!pendingFiles.value.some(p => p.name === f.name && p.size === f.size)) {
        pendingFiles.value.push(f);
      }
    }
    return;
  }

  uploadFilesNow(files);
}

async function uploadFilesNow(files) {
  uploading.value = true;
  errorMsg.value = '';
  statusMsg.value = '';
  try {
    let okCount = 0;
    for (const file of files) {
      const fd = new FormData();
      fd.append('file', file);
      fd.append('character_id', String(props.characterId));
      const res = await api.post('/api/knowledge/documents/upload/', fd);
      if (res.data.result === 'success') {
        okCount += 1;
      } else {
        errorMsg.value = res.data.result || '上传失败';
      }
    }
    if (okCount > 0) {
      statusMsg.value = `已热入库 ${okCount} 份文档，对话立即生效`;
      await fetchCharacterDocs();
    }
  } catch (err) {
    errorMsg.value = err?.response?.data?.result || '上传失败，请检查文件格式（支持 .md / .txt / .pdf）';
  } finally {
    uploading.value = false;
  }
}

function removePendingFile(idx) {
  pendingFiles.value.splice(idx, 1);
}

function addPendingExampleFile(filename, content) {
  const cleanName = (filename || '说话示例.md').trim();
  const file = new File([String(content || '')], cleanName, { type: 'text/markdown' });
  const existingIdx = pendingFiles.value.findIndex(p => p.name === cleanName);
  if (existingIdx >= 0) {
    pendingFiles.value.splice(existingIdx, 1, file);
  } else {
    pendingFiles.value.push(file);
  }
  statusMsg.value = `已将「${cleanName}」放入待入库列表，点击创建后自动存入角色知识库`;
}

async function uploadTextDocument(filename, content) {
  const cleanName = (filename || '说话示例.md').trim();
  const text = String(content || '').trim();
  if (!text) return false;
  if (!isEditMode.value) {
    addPendingExampleFile(cleanName, text);
    return true;
  }
  const file = new File([text], cleanName, { type: 'text/markdown' });
  await uploadFilesNow([file]);
  return !errorMsg.value;
}

async function deleteDoc(docId) {
  errorMsg.value = '';
  statusMsg.value = '';
  try {
    const res = await api.post('/api/knowledge/documents/delete/', {
      document_id: docId,
    });
    if (res.data.result === 'success') {
      docs.value = docs.value.filter(d => d.id !== docId);
      statusMsg.value = '已删除文档及其向量切片';
    } else {
      errorMsg.value = res.data.result || '删除失败';
    }
  } catch (err) {
    errorMsg.value = err?.response?.data?.result || '删除失败';
  }
}

function resetPending() {
  pendingFiles.value = [];
}

defineExpose({
  myScope,
  pendingFiles,
  resetPending,
  addPendingExampleFile,
  uploadTextDocument,
});
</script>

<template>
  <fieldset class="fieldset">
    <div class="flex items-center justify-between gap-2">
      <label class="label text-base">专属知识库（说话示例与背景档案）</label>
      <RouterLink :to="{ name: 'knowledge-index' }" class="link link-hover text-xs opacity-75">
        知识库与观测台 →
      </RouterLink>
    </div>

    <select v-model="myScope" class="select w-100 max-w-full">
      <option value="hybrid_global">角色专属 + 全局知识库（默认推荐）</option>
      <option value="exclusive">仅角色专属知识库（严格隔离，不串全局资料）</option>
      <option value="global_only">仅全局公共知识库</option>
    </select>

    <div class="mt-2 rounded-box border border-base-content/20 bg-base-200/70 p-3 space-y-2.5 w-100 max-w-full">
      <div class="flex items-center justify-between gap-2">
        <span class="text-xs opacity-80">支持 .md / .txt / .pdf（说话示例、语音档案、百科，≤ 20MB）</span>
        <button
          type="button"
          class="btn btn-xs btn-outline"
          :disabled="uploading"
          @click="fileInputRef?.click()"
        >
          <span v-if="uploading" class="loading loading-spinner loading-xs"></span>
          {{ uploading ? '切片入库中...' : '+ 添加文档' }}
        </button>
        <input
          ref="fileInputRef"
          type="file"
          accept=".md,.markdown,.txt,.pdf"
          multiple
          class="hidden"
          @change="handleFileSelect"
        />
      </div>

      <div v-if="!isEditMode && pendingFiles.length" class="space-y-1.5">
        <div
          v-for="(file, idx) in pendingFiles"
          :key="`${file.name}-${idx}`"
          class="flex items-center justify-between gap-2 rounded-lg border border-base-content/15 bg-base-100 px-2.5 py-1.5 text-xs"
        >
          <span class="truncate">{{ file.name }}</span>
          <div class="flex items-center gap-2 shrink-0">
            <span class="badge badge-xs badge-ghost">创建后入库</span>
            <button type="button" class="btn btn-ghost btn-xs px-1" @click="removePendingFile(idx)">×</button>
          </div>
        </div>
      </div>

      <div v-if="isEditMode && loading" class="text-xs opacity-70">正在读取已绑定文档...</div>

      <div v-else-if="isEditMode && docs.length" class="space-y-1.5">
        <div
          v-for="doc in docs"
          :key="doc.id"
          class="flex items-center justify-between gap-2 rounded-lg border border-base-content/15 bg-base-100 px-2.5 py-1.5 text-xs"
        >
          <div class="min-w-0 flex-1">
            <button
              type="button"
              class="text-left max-w-full truncate font-medium link link-hover block"
              :title="`点击查看：${doc.source_name}`"
              @click="previewModalRef?.open(doc)"
            >
              {{ doc.source_name }}
            </button>
            <p class="opacity-65">{{ doc.file_type.toUpperCase() }} · {{ doc.chunk_count }} 个切片</p>
          </div>
          <div class="flex items-center gap-1 shrink-0">
            <span class="badge badge-xs badge-success badge-outline">{{ doc.status === 'indexed' ? '已生效' : doc.status }}</span>
            <button type="button" class="btn btn-ghost btn-xs text-primary" @click="previewModalRef?.open(doc)">查看</button>
            <button type="button" class="btn btn-ghost btn-xs text-error" @click="deleteDoc(doc.id)">删除</button>
          </div>
        </div>
      </div>

      <p v-else-if="(isEditMode && !loading) || (!isEditMode && !pendingFiles.length)" class="text-xs opacity-60">
        暂未绑定专属文档；上传后该角色在对话中会优先/隔离检索这些资料。
      </p>

      <p v-if="statusMsg" class="text-xs text-success">{{ statusMsg }}</p>
      <p v-if="errorMsg" class="text-xs text-error">{{ errorMsg }}</p>
    </div>
    <KnowledgePreviewModal ref="previewModalRef" />
  </fieldset>
</template>

<style scoped>
</style>
