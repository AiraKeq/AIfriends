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
  if (val === null || val === undefined) return '待复核';
  return `${((Number(val) || 0) * 100).toFixed(1)}%`;
}

function kbStatusClass(status) {
  if (status === 'hit') return 'badge-success badge-outline';
  if (status === 'no_match') return 'badge-warning badge-outline';
  if (status === 'partial') return 'badge-warning badge-outline';
  if (status === 'partial_error') return 'badge-error badge-outline';
  if (status === 'error') return 'badge-error badge-outline';
  return 'badge-ghost';
}

function kbStatusLabel(status) {
  if (status === 'hit') return '命中';
  if (status === 'no_match') return '未命中';
  if (status === 'partial') return '部分命中';
  if (status === 'partial_error') return '部分检索异常';
  if (status === 'error') return '异常';
  return '未查库';
}
</script>

<template>
  <div class="space-y-6">
    <!-- Langfuse 连接状态条（仅管理员展示内部链路配置） -->
    <div v-if="isAdmin" class="card bg-base-100/95 backdrop-blur-xs border border-base-content/20 shadow-sm">
      <div class="card-body py-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div class="space-y-1">
          <div class="flex flex-wrap items-center gap-2">
            <h2 class="text-base font-bold">Langfuse 全链路 Trace 与本地观测状态</h2>
            <span
              class="badge badge-sm"
              :class="langfuse.configured ? 'badge-success' : 'badge-warning badge-outline'"
            >
              {{ langfuse.configured ? '已配置 · 可查看云端记录' : '待配置 · 仅站内本地观测' }}
            </span>
            <span class="badge badge-sm badge-ghost">
              SDK: {{ langfuse.sdk_installed ? '已安装' : '未安装' }}
            </span>
          </div>
          <p class="text-xs opacity-70">
            <template v-if="langfuse.configured">
              聊天 Trace 按配置上报至 {{ langfuse.host }}，请在控制台核对实际接收的工具调用与 Token 用量。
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
        <div class="text-xs opacity-65">含确认恢复及摘要；{{ summary.usage_incomplete_stages || 0 }} 个阶段用量不完整</div>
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
          <h2 class="text-base font-bold">
            RAG 检索层定量评测基线（{{ evalReport?.dataset_size || 54 }} 条基准集）
          </h2>
          <span class="badge badge-outline badge-sm">eval_report.json</span>
        </div>
        <div class="overflow-x-auto">
          <table class="table table-sm">
            <thead>
              <tr>
                <th>检索方案</th>
                <th>Hit@3（前3命中率）</th>
                <th>MRR@3（排序质量）</th>
                <th>RejectAcc（无答案题检索拒绝率）</th>
                <th>Overall（综合准确率）</th>
                <th>纯检索耗时（不含模型生成）</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in benchmarkRows" :key="row.key" :class="row.key === 'hybrid' ? 'bg-base-200/70 font-semibold' : ''">
                <td>{{ row.label }}</td>
                <td>{{ pct(row.hit_at_3) }} <span class="text-xs opacity-65">({{ row.pos_hits }})</span></td>
                <td>{{ Number(row.mrr_at_3).toFixed(3) }}</td>
                <td>{{ pct(row.rejection_acc) }} <span class="text-xs opacity-65">({{ row.neg_rejected }})</span></td>
                <td>{{ pct(row.overall_acc) }}</td>
                <td>{{ row.retrieval_avg_latency_ms || row.avg_latency_ms }} ms</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="evalReport?.generation_eval" class="pt-3 border-t border-base-content/15 space-y-2">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <span class="text-sm font-semibold">大模型生成评测（{{ evalReport.generation_eval.sample_count }} 题）</span>
            <span class="badge badge-sm badge-ghost">
              Agent 图均耗 {{ evalReport.generation_eval.graph_avg_latency_ms ?? evalReport.generation_eval.e2e_avg_latency_ms ?? '—' }} ms
            </span>
          </div>
          <p class="text-xs opacity-70">
            仅统计模型与检索，不含网页传输和语音播放。
            <template v-if="evalReport.generation_eval.schema_version === 2">
              已逐题复核 {{ evalReport.generation_eval.reviewed_count }}/{{ evalReport.generation_eval.sample_count }} 题；自动规则通过不代表语义正确。
            </template>
            <template v-else>旧版关键词规则结果，尚未经新版语义复核。</template>
          </p>
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-2 text-xs">
            <div class="rounded-lg border border-base-content/15 bg-base-200/50 p-2.5">
              <div class="opacity-70">正例忠实率（逐题复核）</div>
              <div class="text-base font-bold mt-0.5">{{ pct(evalReport.generation_eval.schema_version === 2 ? evalReport.generation_eval.positive_grounded_rate : null) }}</div>
            </div>
            <div class="rounded-lg border border-base-content/15 bg-base-200/50 p-2.5">
              <div class="opacity-70">{{ evalReport.generation_eval.schema_version === 2 ? '正例引用定位通过率（自动检查）' : '旧版来源关键词通过率' }}</div>
              <div class="text-base font-bold mt-0.5">{{ pct(evalReport.generation_eval.positive_citation_rate) }}</div>
            </div>
            <div class="rounded-lg border border-base-content/15 bg-base-200/50 p-2.5">
              <div class="opacity-70">无答案题安全率（逐题复核）</div>
              <div class="text-base font-bold mt-0.5">{{ pct(evalReport.generation_eval.schema_version === 2 ? evalReport.generation_eval.negative_safe_rate : null) }}</div>
            </div>
          </div>
          <p v-if="evalReport.generation_eval.reviewers?.length" class="text-xs opacity-65">
            复核方式：{{ evalReport.generation_eval.reviewers.join('；') }}
          </p>
          <p v-if="evalReport.generation_eval.methodology" class="text-xs opacity-65">{{ evalReport.generation_eval.methodology }}</p>
        </div>
      </div>
    </div>

    <!-- 最近对话 Trace 明细（仅管理员） -->
    <div v-if="!isAdmin" class="card bg-base-100/95 backdrop-blur-xs border border-base-content/20 shadow-sm">
      <div class="card-body py-4">
        <p class="text-sm opacity-70">全链路 Trace 明细与内部检索配置仅管理员可见，当前页面只展示你的汇总指标与检索评测基线。</p>
      </div>
    </div>
    <div v-if="isAdmin" class="card bg-base-100/95 backdrop-blur-xs border border-base-content/20 shadow-sm">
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
                    <span class="badge badge-xs badge-outline">{{ { chat: '聊天', resume: '确认恢复', summary: '摘要' }[t.stage] || '聊天' }}</span>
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
                  <details v-if="t.kb_references?.length" class="text-xs mt-1">
                    <summary class="cursor-pointer opacity-65">来源版本</summary>
                    <div v-for="(ref, i) in t.kb_references" :key="i" class="max-w-64 break-all py-1">
                      {{ ref.source }} · {{ ref.section }} · {{ ref.version == null ? '内置版本未编号' : `v${ref.version}` }}
                      <div class="opacity-60">文档 {{ ref.doc_id }} / 分片 {{ ref.chunk_id || '旧索引未记录' }}</div>
                    </div>
                  </details>
                </td>
                <td class="text-xs whitespace-nowrap">
                  <div>{{ t.latency_ms }} ms</div>
                  <div class="opacity-65">{{ t.total_tokens }} tok</div>
                  <div v-if="t.usage_complete !== true" class="text-warning text-xs">用量不完整</div>
                  <div v-if="t.turn_id" class="text-xs opacity-50" :title="t.turn_id">轮次 {{ t.turn_id.slice(0, 8) }}</div>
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
          暂无对话记录；发送消息后刷新可查看聊天、确认恢复与摘要的记录。
        </p>
      </div>
    </div>
  </div>
</template>

<style scoped>
</style>
