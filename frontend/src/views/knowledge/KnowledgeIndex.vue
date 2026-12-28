<script setup>
import {onBeforeUnmount, onMounted, ref} from "vue";
import api from "@/js/http/api.js";
import KnowledgeDocPanel from "@/views/knowledge/components/KnowledgeDocPanel.vue";
import ObservabilityPanel from "@/views/knowledge/components/ObservabilityPanel.vue";

const activeTab = ref('docs');

const docsLoading = ref(false);
const documents = ref([]);
const publishLogs = ref([]);
const builtinDocuments = ref([]);
const characters = ref([]);
const isAdmin = ref(false);

const obsLoading = ref(false);
const obsScope = ref('mine');
const langfuse = ref({ sdk_installed: false, configured: false, host: '' });
const summary = ref({});
const recentTraces = ref([]);
const evalReport = ref(null);

let pollTimer = null;

function schedulePendingPoll() {
  if (pollTimer) {
    clearTimeout(pollTimer);
    pollTimer = null;
  }
  if (documents.value.some((d) => d.status === 'pending')) {
    pollTimer = setTimeout(() => {
      pollTimer = null;
      fetchKnowledgeData(true);
    }, 1500);
  }
}

async function fetchKnowledgeData(silent = false) {
  if (!silent) docsLoading.value = true;
  try {
    const res = await api.get('/api/knowledge/documents/');
    if (res.data.result === 'success') {
      documents.value = res.data.documents || [];
      publishLogs.value = res.data.publish_logs || [];
      builtinDocuments.value = res.data.builtin_documents || [];
      characters.value = res.data.characters || [];
      isAdmin.value = Boolean(res.data.is_admin);
      schedulePendingPoll();
    }
  } catch (err) {
    console.error(err);
  } finally {
    if (!silent) docsLoading.value = false;
  }
}

async function fetchObservabilityData() {
  obsLoading.value = true;
  try {
    const res = await api.get('/api/observability/overview/', {
      params: { scope: obsScope.value },
    });
    if (res.data.result === 'success') {
      isAdmin.value = Boolean(res.data.is_admin);
      obsScope.value = res.data.scope || obsScope.value;
      langfuse.value = res.data.langfuse || {};
      summary.value = res.data.summary || {};
      recentTraces.value = res.data.recent_traces || [];
      evalReport.value = res.data.eval_report || null;
    }
  } catch (err) {
    console.error(err);
  } finally {
    obsLoading.value = false;
  }
}

function handleScopeChange(newScope) {
  obsScope.value = newScope;
  fetchObservabilityData();
}

function refreshAll() {
  fetchKnowledgeData();
  fetchObservabilityData();
}

onMounted(() => {
  refreshAll();
});

onBeforeUnmount(() => {
  if (pollTimer) {
    clearTimeout(pollTimer);
    pollTimer = null;
  }
});
</script>

<template>
  <div class="max-w-6xl mx-auto px-4 py-6 sm:py-8 space-y-5">
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
      <div>
        <h1 class="text-xl font-bold">知识库与 AI 链路观测工作台</h1>
        <p class="text-sm opacity-75 mt-0.5">
          统一管理角色专属文档（Markdown / TXT / PDF）、隔离检索策略与对话 Trace 追踪面板。
        </p>
      </div>
      <div role="tablist" class="tabs tabs-box bg-base-200/80 border border-base-content/15 self-start">
        <button
          type="button"
          role="tab"
          class="tab"
          :class="{ 'tab-active font-bold': activeTab === 'docs' }"
          @click="activeTab = 'docs'"
        >
          知识库管理 ({{ documents.length }})
        </button>
        <button
          type="button"
          role="tab"
          class="tab"
          :class="{ 'tab-active font-bold': activeTab === 'obs' }"
          @click="activeTab = 'obs'; fetchObservabilityData()"
        >
          可观测看板 ({{ summary.total_turns || 0 }})
        </button>
      </div>
    </div>

    <KnowledgeDocPanel
      v-show="activeTab === 'docs'"
      :documents="documents"
      :publish-logs="publishLogs"
      :builtin-documents="builtinDocuments"
      :characters="characters"
      :is-admin="isAdmin"
      :loading="docsLoading"
      @refresh="fetchKnowledgeData"
    />

    <ObservabilityPanel
      v-show="activeTab === 'obs'"
      :is-admin="isAdmin"
      :scope="obsScope"
      :langfuse="langfuse"
      :summary="summary"
      :recent-traces="recentTraces"
      :eval-report="evalReport"
      :loading="obsLoading"
      @refresh="fetchObservabilityData"
      @change-scope="handleScopeChange"
    />
  </div>
</template>

<style scoped>
</style>
