<script setup>
import {computed} from "vue";

const props = defineProps({
  isAdmin: {
    type: Boolean,
    default: false,
  },
  scope: {
    type: String,
    default: 'mine',
  },
  langfuse: {
    type: Object,
    default: () => ({ sdk_installed: false, configured: false, host: '' }),
  },
  summary: {
    type: Object,
    default: () => ({
      total_turns: 0,
      kb_calls: 0,
      kb_hits: 0,
      kb_no_match: 0,
      kb_errors: 0,
      kb_hit_rate: 0,
      avg_latency_ms: 0,
      total_tokens: 0,
      interrupted_count: 0,
    }),
  },
  recentTraces: {
    type: Array,
    default: () => [],
  },
  evalReport: {
    type: Object,
    default: null,
  },
  loading: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits(['refresh', 'change-scope']);

const benchmarkRows = computed(() => {
  const modes = props.evalReport?.modes;
  if (!modes) return [];
  const labels = {
    vector: '纯向量检索（Vector）',
    bm25: '纯关键词（BM25）',
    hybrid: '混合检索（BM25 + 向量 + RRF）',
  };
  return ['vector', 'bm25', 'hybrid']
    .filter(k => modes[k])
    .map(k => ({
      key: k,
      label: labels[k] || k,
      ...modes[k],
    }));
});

function pct(val) {
  return `${((Number(val) || 0) * 100).toFixed(1)}%`;
}

function kbStatusClass(status) {
  if (status === 'hit') return 'badge-success badge-outline';
  if (status === 'no_match') return 'badge-warning badge-outline';
  if (status === 'error') return 'badge-error badge-outline';
  return 'badge-ghost';
}

function kbStatusLabel(status) {
  if (status === 'hit') return '命中';
  if (status === 'no_match') return '未命中';
  if (status === 'error') return '异常';
  return '未查库';
}
</script>

<template>
  <div class="space-y-6">
    <!-- Langfuse 连接状态条 -->
    <div class="card bg-base-100/95 backdrop-blur-xs border border-base-content/20 shadow-sm">
      <div class="card-body py-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div class="space-y-1">
          <div class="flex flex-wrap items-center gap-2">
            <h2 class="text-base font-bold">Langfuse 全链路 Trace 与本地观测状态</h2>
            <span
              class="badge badge-sm"
              :class="langfuse.configured ? 'badge-success' : 'badge-warning badge-outline'"
            >
              {{ langfuse.configured ? 'Langfuse 云端同步已开启' : '未配 Key · 仅站内本地观测' }}
            </span>
            <span class="badge badge-sm badge-ghost">
              SDK: {{ langfuse.sdk_installed ? '已安装' : '未安装' }}
            </span>
          </div>
          <p class="text-xs opacity-70">
            <template v-if="langfuse.configured">
              每轮对话的工具调用、知识库命中情况与 Token 用量会同步上报至 {{ langfuse.host }}。
            </template>
            <template v-else>
              在根目录 <code class="px-1 rounded bg-base-200">.env</code> 配置
              <code class="px-1 rounded bg-base-200">LANGFUSE_PUBLIC_KEY</code> 与
              <code class="px-1 rounded bg-base-200">LANGFUSE_SECRET_KEY</code> 后即可自动同步云端 Trace。
            </template>
          </p>
        </div>

        <div class="flex flex-wrap items-center gap-2 shrink-0">
          <div v-if="isAdmin" class="join border border-base-content/20 rounded-btn">
            <button
              type="button"
              class="btn btn-sm join-item"
              :class="scope === 'mine' ? 'btn-neutral' : 'btn-ghost'"
              @click="emit('change-scope', 'mine')"
            >
              仅看本人
            </button>
            <button
              type="button"
              class="btn btn-sm join-item"
              :class="scope === 'all' ? 'btn-neutral' : 'btn-ghost'"
              @click="emit('change-scope', 'all')"
            >
              全站总览
            </button>
          </div>
          <a
            v-if="langfuse.configured && langfuse.host"
            :href="langfuse.host"
            target="_blank"
            rel="noopener noreferrer"
            class="btn btn-sm btn-outline"
          >
            打开 Langfuse 控制台 ↗
          </a>
          <button type="button" class="btn btn-sm btn-ghost" @click="emit('refresh')">刷新数据</button>
        </div>
      </div>
    </div>

    <!-- 核心汇总指标 -->
    <div class="grid grid-cols-2 lg:grid-cols-5 gap-3">
      <div class="rounded-box border border-base-content/20 bg-base-100/95 p-4 shadow-xs">
        <div class="text-xs opacity-70">记录对话轮次</div>
        <div class="text-2xl font-bold mt-1">{{ summary.total_turns }}</div>
      </div>
      <div class="rounded-box border border-base-content/20 bg-base-100/95 p-4 shadow-xs">
        <div class="text-xs opacity-70">知识库命中率</div>
        <div class="text-2xl font-bold mt-1">{{ pct(summary.kb_hit_rate) }}</div>
        <div class="text-xs opacity-60 mt-0.5">{{ summary.kb_hits }}/{{ summary.kb_calls }} 次命中</div>
      </div>
      <div class="rounded-box border border-base-content/20 bg-base-100/95 p-4 shadow-xs">
        <div class="text-xs opacity-70">平均端到端耗时</div>
        <div class="text-2xl font-bold mt-1">{{ summary.avg_latency_ms }} <span class="text-xs font-normal">ms</span></div>
      </div>
      <div class="rounded-box border border-base-content/20 bg-base-100/95 p-4 shadow-xs">
        <div class="text-xs opacity-70">累计 Token 消耗</div>
        <div class="text-2xl font-bold mt-1">{{ summary.total_tokens }}</div>
      </div>
      <div class="rounded-box border border-base-content/20 bg-base-100/95 p-4 shadow-xs">
        <div class="text-xs opacity-70">记忆人工确认拦截</div>
        <div class="text-2xl font-bold mt-1">{{ summary.interrupted_count }}</div>
      </div>
    </div>

    <!-- 检索定量评测基线 -->
    <div v-if="benchmarkRows.length" class="card bg-base-100/95 backdrop-blur-xs border border-base-content/20 shadow-sm">
      <div class="card-body space-y-3">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="text-base font-bold">RAG 混合检索定量评测基线（24 条基准集）</h2>
          <span class="badge badge-outline badge-sm">eval_report.json</span>
        </div>
        <div class="overflow-x-auto">
          <table class="table table-sm">
            <thead>
              <tr>
                <th>检索方案</th>
                <th>Hit@3（前3命中率）</th>
                <th>MRR@3（排序质量）</th>
                <th>RejectAcc（域外拒答）</th>
                <th>Overall（综合准确率）</th>
                <th>AvgMs（平均耗时）</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in benchmarkRows" :key="row.key" :class="row.key === 'hybrid' ? 'bg-base-200/70 font-semibold' : ''">
                <td>{{ row.label }}</td>
                <td>{{ pct(row.hit_at_3) }} <span class="text-xs opacity-65">({{ row.pos_hits }})</span></td>
                <td>{{ Number(row.mrr_at_3).toFixed(3) }}</td>
                <td>{{ pct(row.rejection_acc) }} <span class="text-xs opacity-65">({{ row.neg_rejected }})</span></td>
                <td>{{ pct(row.overall_acc) }}</td>
                <td>{{ row.avg_latency_ms }} ms</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- 最近对话 Trace 明细 -->
    <div class="card bg-base-100/95 backdrop-blur-xs border border-base-content/20 shadow-sm">
      <div class="card-body space-y-3">
        <h2 class="text-base font-bold">近期对话全链路 Trace 明细（最多 30 条）</h2>
        <div v-if="loading" class="py-6 text-center text-sm opacity-70">加载中...</div>
        <div v-else-if="recentTraces.length" class="overflow-x-auto">
          <table class="table table-sm">
            <thead>
              <tr>
                <th>时间</th>
                <th>角色 / 渠道</th>
                <th>用户提问</th>
                <th>工具与检索</th>
                <th>命中来源</th>
                <th>耗时 / Token</th>
                <th>Trace</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="t in recentTraces" :key="t.id">
                <td class="text-xs opacity-70 whitespace-nowrap">{{ t.create_time }}</td>
                <td>
                  <div class="font-medium text-xs">{{ t.character_name }}</div>
                  <div class="flex items-center gap-1 mt-0.5">
                    <span class="badge badge-xs badge-ghost">{{ t.channel }}</span>
                    <span v-if="scope === 'all' && t.username" class="badge badge-xs badge-outline">@{{ t.username }}</span>
                  </div>
                </td>
                <td>
                  <div class="max-w-52 truncate text-xs" :title="t.user_query">{{ t.user_query }}</div>
                </td>
                <td>
                  <div class="flex flex-wrap gap-1 items-center">
                    <span class="badge badge-xs" :class="kbStatusClass(t.kb_status)">
                      {{ kbStatusLabel(t.kb_status) }}
                    </span>
                    <span v-if="t.kb_scope" class="badge badge-xs badge-ghost">{{ t.kb_scope }}</span>
                    <span v-for="(tool, i) in t.tool_calls" :key="i" class="badge badge-xs badge-outline">{{ tool }}</span>
                    <span v-if="t.interrupted" class="badge badge-xs badge-info badge-outline">记忆确认门</span>
                  </div>
                </td>
                <td>
                  <div v-if="t.kb_sources?.length" class="max-w-44 truncate text-xs opacity-80" :title="t.kb_sources.join(' / ')">
                    {{ t.kb_sources.join('、') }}
                  </div>
                  <span v-else class="text-xs opacity-45">—</span>
                </td>
                <td class="text-xs whitespace-nowrap">
                  <div>{{ t.latency_ms }} ms</div>
                  <div class="opacity-65">{{ t.total_tokens }} tok</div>
                </td>
                <td>
                  <a
                    v-if="t.langfuse_url"
                    :href="t.langfuse_url"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="link link-primary text-xs"
                  >
                    云端 ↗
                  </a>
                  <span v-else class="text-xs opacity-50">本地</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="text-sm opacity-65 py-4 text-center">
          暂无对话 Trace 记录；去和任意角色发一条消息后刷新即可看到完整调用链数据。
        </p>
      </div>
    </div>
  </div>
</template>

<style scoped>
</style>
