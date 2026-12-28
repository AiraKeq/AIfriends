<script setup>
import {computed, ref} from "vue";
import api from "@/js/http/api.js";
import KnowledgePreviewModal from "@/components/knowledge/KnowledgePreviewModal.vue";

const props = defineProps({
  documents: {
    type: Array,
    default: () => [],
  },
  publishLogs: {
    type: Array,
    default: () => [],
  },
  builtinDocuments: {
    type: Array,
    default: () => [],
  },
  characters: {
    type: Array,
    default: () => [],
  },
  isAdmin: {
    type: Boolean,
    default: false,
  },
  loading: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits(['refresh']);

const selectedScopeTarget = ref('');
const selectedFile = ref(null);
const customTitle = ref('');
const filterCharId = ref('all');
const uploading = ref(false);
const statusMsg = ref('');
const errorMsg = ref('');
const fileInputRef = ref(null);
const previewModalRef = ref(null);

const effectiveTarget = computed(() => {
  if (selectedScopeTarget.value) return selectedScopeTarget.value;
  if (props.characters.length) return String(props.characters[0].id);
  return props.isAdmin ? 'global' : '';
});

const filteredDocs = computed(() => {
  if (filterCharId.value === 'all') return props.documents;
  if (filterCharId.value === 'global') return props.documents.filter(d => d.is_global);
  return props.documents.filter(d => String(d.character_id) === String(filterCharId.value));
});

function onFileChange(e) {
  const f = e.target.files?.[0] || null;
  selectedFile.value = f;
  if (f && !customTitle.value.trim()) {
    customTitle.value = f.name.replace(/\.[^.]+$/, '');
  }
  errorMsg.value = '';
  statusMsg.value = '';
}

async function handleUpload() {
  errorMsg.value = '';
  statusMsg.value = '';
  if (!selectedFile.value) {
    errorMsg.value = '请先选择要上传的 .md / .txt / .pdf 文档';
    return;
  }
  if (!effectiveTarget.value) {
    errorMsg.value = '请先创建一个 AI 角色后再绑定专属文档';
    return;
  }

  uploading.value = true;
  try {
    const fd = new FormData();
    fd.append('file', selectedFile.value);
    fd.append('async', '1');
    if (customTitle.value.trim()) {
      fd.append('title', customTitle.value.trim());
    }
    if (effectiveTarget.value !== 'global') {
      fd.append('character_id', effectiveTarget.value);
    }
    const res = await api.post('/api/knowledge/documents/upload/', fd);
    if (res.data.result === 'pending') {
      const doc = res.data.document;
      statusMsg.value = `《${doc.source_name}》已提交后台解析与索引，列表将自动刷新状态`;
      selectedFile.value = null;
      customTitle.value = '';
      if (fileInputRef.value) fileInputRef.value.value = '';
      emit('refresh');
    } else if (res.data.result === 'success') {
      const doc = res.data.document;
      statusMsg.value = `《${doc.source_name}》已切片入库（${doc.chunk_count} 个片段），即刻可用于混合检索`;
      selectedFile.value = null;
      customTitle.value = '';
      if (fileInputRef.value) fileInputRef.value.value = '';
      emit('refresh');
    } else {
      errorMsg.value = res.data.result || '入库失败';
    }
  } catch (err) {
    errorMsg.value = err?.response?.data?.result || '上传或解析失败，请稍后重试';
  } finally {
    uploading.value = false;
  }
}

async function handleDelete(docId) {
  errorMsg.value = '';
  statusMsg.value = '';
  try {
    const res = await api.post('/api/knowledge/documents/delete/', { document_id: docId });
    if (res.data.result === 'success') {
      statusMsg.value = '已从知识库及向量索引中删除';
      emit('refresh');
    } else {
      errorMsg.value = res.data.result || '删除失败';
    }
  } catch (err) {
    errorMsg.value = err?.response?.data?.result || '删除失败';
  }
}

async function handleRollback(docId) {
  errorMsg.value = '';
  statusMsg.value = '';
  try {
    const res = await api.post('/api/knowledge/documents/rollback/', { document_id: docId });
    if (res.data.result === 'success') {
      const doc = res.data.document;
      statusMsg.value = `已回滚启用《${doc.source_name}》v${doc.version}（${doc.chunk_count} 个片段）`;
      emit('refresh');
    } else {
      errorMsg.value = res.data.result || '回滚失败';
    }
  } catch (err) {
    errorMsg.value = err?.response?.data?.result || '回滚失败';
  }
}

async function updateCharScope(charId, newScope) {
  errorMsg.value = '';
  statusMsg.value = '';
  try {
    const res = await api.post('/api/knowledge/characters/scope/', {
      character_id: charId,
      knowledge_scope: newScope,
    });
    if (res.data.result === 'success') {
      statusMsg.value = '已更新角色知识库隔离策略';
      emit('refresh');
    } else {
      errorMsg.value = res.data.result || '更新失败';
    }
  } catch (err) {
    errorMsg.value = err?.response?.data?.result || '更新失败';
  }
}

function formatSize(bytes) {
  if (!bytes) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}
</script>

<template>
  <div class="space-y-6">
    <!-- 上传与热入库区 -->
    <div class="card bg-base-100/95 backdrop-blur-xs border border-base-content/20 shadow-sm">
      <div class="card-body space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 class="text-base font-bold">上传文档并热入库（Markdown / TXT / PDF）</h2>
            <p class="text-xs opacity-70 mt-0.5">
              上传后自动按标题/页码切分并写入本地 BGE 向量库与 BM25 索引，无需重启服务即可生效。
            </p>
          </div>
          <span class="badge badge-outline">单文件 ≤ 20MB</span>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
          <fieldset class="fieldset">
            <label class="label text-xs font-medium">归属范围（角色隔离）</label>
            <select
              :value="effectiveTarget"
              @change="selectedScopeTarget = $event.target.value"
              class="select select-bordered w-full"
            >
              <option v-if="isAdmin" value="global">全局公共知识库（管理员）</option>
              <option v-for="c in characters" :key="c.id" :value="String(c.id)">
                角色专属：{{ c.name }}
              </option>
              <option v-if="!characters.length && !isAdmin" value="" disabled>请先创建一个角色</option>
            </select>
          </fieldset>

          <fieldset class="fieldset">
            <label class="label text-xs font-medium">文档名称（可选）</label>
            <input
              v-model="customTitle"
              type="text"
              placeholder="默认使用原文件名"
              class="input input-bordered w-full"
            />
          </fieldset>

          <fieldset class="fieldset">
            <label class="label text-xs font-medium">选择文件（.md / .txt / .pdf）</label>
            <input
              ref="fileInputRef"
              type="file"
              accept=".md,.markdown,.txt,.pdf"
              @change="onFileChange"
              class="file-input file-input-bordered w-full"
            />
          </fieldset>
        </div>

        <div class="flex flex-wrap items-center justify-between gap-3">
          <div class="text-xs">
            <span v-if="statusMsg" class="text-success font-medium">{{ statusMsg }}</span>
            <span v-else-if="errorMsg" class="text-error font-medium">{{ errorMsg }}</span>
            <span v-else class="opacity-65">PDF 需为可选中文本型文档，系统会按页码自动标记来源。</span>
          </div>
          <button
            type="button"
            class="btn btn-neutral btn-sm"
            :disabled="uploading || !effectiveTarget"
            @click="handleUpload"
          >
            <span v-if="uploading" class="loading loading-spinner loading-xs"></span>
            {{ uploading ? '解析与索引中...' : '上传并立即入库' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 角色知识隔离策略 -->
    <div v-if="characters.length" class="card bg-base-100/95 backdrop-blur-xs border border-base-content/20 shadow-sm">
      <div class="card-body space-y-3">
        <h2 class="text-base font-bold">我的角色知识隔离策略</h2>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
          <div
            v-for="char in characters"
            :key="char.id"
            class="flex items-center justify-between gap-3 rounded-box border border-base-content/15 bg-base-200/60 p-3"
          >
            <div class="min-w-0">
              <p class="font-semibold text-sm truncate">{{ char.name }}</p>
              <p class="text-xs opacity-70">专属文档：{{ char.doc_count }} 份</p>
            </div>
            <select
              :value="char.knowledge_scope"
              @change="updateCharScope(char.id, $event.target.value)"
              class="select select-bordered select-sm max-w-52"
            >
              <option value="hybrid_global">专属 + 全局知识库</option>
              <option value="exclusive">仅角色专属（严格隔离）</option>
              <option value="global_only">仅全局公共知识库</option>
            </select>
          </div>
        </div>
      </div>
    </div>

    <!-- 已上传文档清单 -->
    <div class="card bg-base-100/95 backdrop-blur-xs border border-base-content/20 shadow-sm">
      <div class="card-body space-y-3">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="text-base font-bold">已入库文档清单</h2>
          <div class="flex items-center gap-2">
            <select v-model="filterCharId" class="select select-bordered select-sm">
              <option value="all">全部范围</option>
              <option value="global">全局公共</option>
              <option v-for="c in characters" :key="c.id" :value="String(c.id)">{{ c.name }}</option>
            </select>
            <button type="button" class="btn btn-ghost btn-sm" @click="emit('refresh')">刷新</button>
          </div>
        </div>

        <div v-if="loading" class="py-6 text-center text-sm opacity-70">加载中...</div>

        <div v-else-if="filteredDocs.length" class="overflow-x-auto">
          <table class="table table-sm">
            <thead>
              <tr>
                <th>文档名称</th>
                <th>归属角色</th>
                <th>版本</th>
                <th>格式</th>
                <th>切片数</th>
                <th>大小</th>
                <th>状态</th>
                <th>更新时间</th>
                <th class="text-right">操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="doc in filteredDocs" :key="doc.id" :class="{ 'opacity-65': !doc.is_active }">
                <td>
                  <button
                    type="button"
                    class="font-medium max-w-52 truncate link link-hover block text-left"
                    :title="`点击查看：${doc.source_name}`"
                    @click="previewModalRef?.open(doc)"
                  >
                    {{ doc.title }}
                  </button>
                  <div class="text-xs opacity-60 max-w-52 truncate">{{ doc.source_name }}</div>
                </td>
                <td>
                  <span class="badge badge-sm" :class="doc.is_global ? 'badge-neutral' : 'badge-outline'">
                    {{ doc.character_name }}
                  </span>
                </td>
                <td>
                  <span class="badge badge-xs" :class="doc.is_active ? 'badge-info badge-outline' : 'badge-ghost'">
                    v{{ doc.version || 1 }}
                  </span>
                </td>
                <td class="uppercase text-xs">{{ doc.file_type }}</td>
                <td>{{ doc.chunk_count }}</td>
                <td class="text-xs opacity-75">{{ formatSize(doc.file_size) }}</td>
                <td>
                  <span
                    v-if="doc.status === 'pending'"
                    class="badge badge-xs badge-warning badge-outline gap-1"
                  >
                    <span class="loading loading-spinner loading-xs"></span>
                    索引中
                  </span>
                  <span
                    v-else-if="doc.status === 'failed'"
                    class="badge badge-xs badge-error badge-outline"
                    :title="doc.error_message || '解析或入库失败'"
                  >
                    入库失败
                  </span>
                  <span
                    v-else
                    class="badge badge-xs"
                    :class="doc.is_active ? 'badge-success badge-outline' : 'badge-ghost'"
                  >
                    {{ doc.is_active ? '当前生效' : '历史快照' }}
                  </span>
                  <div v-if="doc.status === 'failed' && doc.error_message" class="text-[11px] text-error max-w-44 truncate mt-0.5">
                    {{ doc.error_message }}
                  </div>
                </td>
                <td class="text-xs opacity-70 whitespace-nowrap">{{ doc.update_time }}</td>
                <td class="text-right whitespace-nowrap">
                  <button
                    type="button"
                    class="btn btn-ghost btn-xs"
                    @click="previewModalRef?.open(doc)"
                  >
                    查看
                  </button>
                  <button
                    v-if="doc.status === 'indexed' && !doc.is_active && (!doc.is_global || isAdmin)"
                    type="button"
                    class="btn btn-ghost btn-xs text-primary"
                    @click="handleRollback(doc.id)"
                  >
                    回滚启用
                  </button>
                  <button
                    v-if="!doc.is_global || isAdmin"
                    type="button"
                    class="btn btn-ghost btn-xs text-error"
                    @click="handleDelete(doc.id)"
                  >
                    删除
                  </button>
                  <span v-else class="text-xs opacity-50">只读</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <p v-else class="text-sm opacity-65 py-4 text-center">
          当前筛选下暂无上传文档；可在上方选择角色上传 .md / .txt / .pdf 文件。
        </p>

        <div v-if="builtinDocuments.length" class="pt-3 border-t border-base-content/15">
          <p class="text-xs font-medium opacity-75 mb-2">系统内置全局基础文档（位于 raw/ 目录）：</p>
          <div class="flex flex-wrap gap-2">
            <span
              v-for="b in builtinDocuments"
              :key="b.source_name"
              class="badge badge-sm badge-ghost border border-base-content/15"
            >
              {{ b.source_name }} · {{ formatSize(b.file_size) }}
            </span>
          </div>
        </div>

        <div v-if="publishLogs.length" class="pt-3 border-t border-base-content/15 space-y-2">
          <p class="text-xs font-medium opacity-75">最近发布与版本回滚记录：</p>
          <div class="space-y-1 max-h-40 overflow-y-auto">
            <div
              v-for="lg in publishLogs"
              :key="lg.id"
              class="flex flex-wrap items-center justify-between gap-2 text-xs rounded-lg bg-base-200/50 px-2.5 py-1.5"
            >
              <div class="flex items-center gap-1.5 min-w-0">
                <span class="badge badge-xs badge-outline">{{ lg.action_label }}</span>
                <span class="font-medium truncate">{{ lg.source_name }}</span>
                <span class="opacity-65">v{{ lg.version }} · {{ lg.detail || lg.character_name }}</span>
              </div>
              <span class="opacity-60 whitespace-nowrap">{{ lg.operator }} · {{ lg.create_time }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
    <KnowledgePreviewModal ref="previewModalRef" />
  </div>
</template>

<style scoped>
</style>
