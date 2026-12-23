<script setup>
import { computed, ref } from "vue";

const props = defineProps({
  report: {
    type: Object,
    required: true,
  },
  spec: {
    type: Object,
    required: true,
  },
  awaitingConfirm: {
    type: Boolean,
    default: false,
  },
  submitting: {
    type: Boolean,
    default: false,
  },
  generating: {
    type: Boolean,
    default: false,
  },
  savingExamples: {
    type: Boolean,
    default: false,
  },
  examplesSavedMsg: {
    type: String,
    default: "",
  },
});

const emit = defineEmits([
  "apply-suggested-profile",
  "apply-suggested-prompt",
  "confirm-submit",
  "dismiss-confirm",
  "update-research-habits",
  "regenerate-from-research",
  "save-kb-examples",
]);

const showResearchSection = computed(() =>
  Boolean(props.report?.research?.searched || props.report?.research?.found || props.report?.action === "draft")
);

function applyAllSuggested() {
  if (props.report?.suggestedProfile) {
    emit("apply-suggested-profile", props.report.suggestedProfile);
  }
  if (props.report?.suggestedPrompt) {
    emit("apply-suggested-prompt", props.report.suggestedPrompt);
  }
}

const editingHabits = ref(false);

const habits = computed(() => props.report?.research?.habits || {});
const hasStructuredHabits = computed(() => {
  const h = habits.value;
  return Boolean(
    h.identity ||
    h.self_reference ||
    (Array.isArray(h.speech_habits) && h.speech_habits.length) ||
    (Array.isArray(h.catchphrases) && h.catchphrases.length) ||
    (Array.isArray(h.taboos) && h.taboos.length) ||
    (Array.isArray(h.sample_quotes) && h.sample_quotes.length)
  );
});

function splitListInput(raw) {
  return String(raw || "")
    .split(/[，,、；;\n]+/)
    .map(item => item.trim())
    .filter(Boolean);
}

function updateHabitField(field, value, asList = false) {
  const nextHabits = {
    ...habits.value,
    [field]: asList ? splitListInput(value) : String(value || "").trim(),
  };
  emit("update-research-habits", nextHabits);
}

const complianceBadgeClass = {
  pass: "badge-success",
  adjusted: "badge-warning",
  blocked: "badge-error",
};

const complianceBadgeText = {
  pass: "合规 · 已融入",
  adjusted: "已适配改写",
  blocked: "存在违规项",
};
</script>

<template>
  <div class="rounded-lg border border-base-content/15 bg-base-100/90 p-3 space-y-3 text-xs">
    <!-- 1. 联网调研结果（仅联网起草/调研时展示） -->
    <div v-if="showResearchSection" class="space-y-1.5">
      <div class="flex items-center justify-between gap-2">
        <span class="font-semibold text-base-content">1. 网络公开背景与说话习惯核查</span>
        <div class="flex items-center gap-1.5">
          <button
            v-if="report.research?.found"
            type="button"
            class="btn btn-xs btn-ghost text-primary px-1.5"
            @click="editingHabits = !editingHabits"
          >
            {{ editingHabits ? "收起习惯修订" : "核对 / 修订习惯" }}
          </button>
          <span
            class="badge badge-xs"
            :class="report.research?.found ? 'badge-info' : 'badge-ghost'"
          >
            {{ report.research?.found ? "已查到公开资料" : "按原创角色处理" }}
          </span>
        </div>
      </div>
      <p class="text-base-content/80 leading-relaxed whitespace-pre-line break-words">
        {{ report.research?.summary || "暂无联网资料摘要。" }}
      </p>

      <div
        v-if="hasStructuredHabits || editingHabits"
        class="rounded-md border border-base-content/10 bg-base-200/50 p-2 space-y-1.5"
      >
        <template v-if="!editingHabits">
          <div v-if="habits.identity" class="text-base-content/80">
            <span class="font-medium text-base-content">出处身份：</span>{{ habits.identity }}
          </div>
          <div v-if="habits.self_reference" class="text-base-content/80">
            <span class="font-medium text-base-content">自称习惯：</span>{{ habits.self_reference }}
          </div>
          <div v-if="habits.speech_habits?.length" class="text-base-content/80">
            <span class="font-medium text-base-content">说话方式：</span>{{ habits.speech_habits.join("；") }}
          </div>
          <div v-if="habits.catchphrases?.length" class="text-base-content/80">
            <span class="font-medium text-base-content">口癖 / 梗：</span>{{ habits.catchphrases.join("、") }}
          </div>
          <div v-if="habits.taboos?.length" class="text-base-content/80">
            <span class="font-medium text-base-content">避讳雷区：</span>{{ habits.taboos.join("；") }}
          </div>
          <div v-if="habits.sample_quotes?.length" class="text-base-content/75">
            <span class="font-medium text-base-content">参考原话：</span>{{ habits.sample_quotes.join(" / ") }}
          </div>
        </template>

        <div v-else class="space-y-1.5">
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
            <input
              :value="habits.self_reference || ''"
              type="text"
              placeholder="自称习惯（如：我 / 本鱼 / 咱）"
              class="input input-xs input-bordered w-full bg-base-100"
              @input="updateHabitField('self_reference', $event.target.value, false)"
            />
            <input
              :value="(habits.catchphrases || []).join('、')"
              type="text"
              placeholder="口癖/梗（顿号分隔）"
              class="input input-xs input-bordered w-full bg-base-100"
              @input="updateHabitField('catchphrases', $event.target.value, true)"
            />
          </div>
          <input
            :value="(habits.speech_habits || []).join('、')"
            type="text"
            placeholder="说话习惯与语气（顿号分隔）"
            class="input input-xs input-bordered w-full bg-base-100"
            @input="updateHabitField('speech_habits', $event.target.value, true)"
          />
          <div class="flex justify-end">
            <button
              type="button"
              class="btn btn-xs btn-primary"
              :disabled="generating"
              @click="emit('regenerate-from-research')"
            >
              按核定习惯重新生成草案
            </button>
          </div>
        </div>
      </div>

      <div v-if="report.research?.sources?.length" class="flex flex-wrap gap-1.5 pt-0.5">
        <template v-for="(src, idx) in report.research.sources" :key="idx">
          <a
            v-if="src.url"
            :href="src.url"
            target="_blank"
            rel="noopener noreferrer"
            class="link link-primary text-[11px] break-all"
          >
            [{{ src.title }}]
          </a>
          <span v-else class="badge badge-xs badge-ghost text-[11px]">
            {{ src.title }}
          </span>
        </template>
      </div>
    </div>

    <div v-if="showResearchSection" class="border-t border-base-content/10"></div>

    <!-- 2. Agent 理解、合规与同步说明 -->
    <div class="space-y-1.5">
      <div class="flex items-center justify-between gap-2">
        <span class="font-semibold text-base-content">
          {{ report.action === "sync_from_spec" ? "已按调整后的设定同步提示词" : report.action === "summarize" ? "Agent 对提示词的理解总结" : "提示词合规与架构融入说明" }}
        </span>
        <span
          class="badge badge-xs"
          :class="complianceBadgeClass[report.compliance?.status] || 'badge-ghost'"
        >
          {{ complianceBadgeText[report.compliance?.status] || "已审查" }}
        </span>
      </div>
      <p v-if="report.assistantSummary" class="text-base-content leading-relaxed font-medium">
        {{ report.assistantSummary }}
      </p>
      <p class="text-base-content/80 leading-relaxed">
        {{ report.compliance?.reason }}
      </p>
      <p v-if="report.integrationNotes" class="text-base-content/75 leading-relaxed">
        {{ report.integrationNotes }}
      </p>

      <div
        v-if="report.modifications?.length"
        class="rounded-md border border-warning/35 bg-warning/10 p-2 space-y-1.5 mt-1"
      >
        <div class="font-medium text-base-content">
          本次对原提示词做的改动清单（供核对）：
        </div>
        <div
          v-for="(mod, mIdx) in report.modifications"
          :key="mIdx"
          class="rounded bg-base-100/80 p-2 space-y-0.5 border border-base-content/10"
        >
          <div v-if="mod.original" class="text-base-content/70">
            <span class="font-medium text-base-content/90">原写法：</span>{{ mod.original }}
          </div>
          <div v-if="mod.adjusted" class="text-base-content/90">
            <span class="font-medium text-success">调整为：</span>{{ mod.adjusted }}
          </div>
          <div v-if="mod.reason" class="text-base-content/70">
            <span class="font-medium">原因：</span>{{ mod.reason }}
          </div>
        </div>
      </div>
    </div>

    <!-- 3. 生成草案与知识库示例预览 -->
    <div
      v-if="report.suggestedProfile || (report.suggestedPrompt && report.action === 'draft') || report.suggestedKbExamples"
      class="space-y-1.5 pt-2 border-t border-base-content/10"
    >
      <div class="flex flex-wrap items-center justify-between gap-2">
        <span class="font-semibold text-base-content">生成草案预览（确认后填入主表单）</span>
        <div class="flex flex-wrap items-center gap-1">
          <button
            v-if="report.suggestedProfile && report.suggestedPrompt && report.action === 'draft'"
            type="button"
            class="btn btn-xs btn-primary btn-outline"
            @click="applyAllSuggested"
          >
            一键填入简介与提示词
          </button>
          <button
            v-if="report.suggestedProfile"
            type="button"
            class="btn btn-xs btn-ghost text-primary"
            @click="emit('apply-suggested-profile', report.suggestedProfile)"
          >
            填入「角色介绍」
          </button>
          <button
            v-if="report.suggestedPrompt && report.action === 'draft'"
            type="button"
            class="btn btn-xs btn-ghost text-primary"
            @click="emit('apply-suggested-prompt', report.suggestedPrompt)"
          >
            填入「角色提示词」
          </button>
        </div>
      </div>
      <div
        v-if="report.suggestedProfile"
        class="rounded border border-base-content/10 bg-base-200/60 p-2 text-base-content/80"
      >
        <span class="font-medium text-base-content">建议主页简介：</span>{{ report.suggestedProfile }}
      </div>
      <div
        v-if="report.suggestedPrompt && report.action === 'draft'"
        class="rounded border border-base-content/10 bg-base-200/60 p-2 text-base-content/80 max-h-40 overflow-y-auto whitespace-pre-line"
      >
        <span class="font-medium text-base-content">建议详细提示词：</span>{{ report.suggestedPrompt }}
      </div>

      <div
        v-if="report.suggestedKbExamples"
        class="rounded-md border border-info/35 bg-info/10 p-2.5 space-y-2"
      >
        <div class="flex flex-wrap items-center justify-between gap-2">
          <span class="font-semibold text-base-content">建议存入「角色知识库」的说话示例</span>
          <button
            type="button"
            class="btn btn-xs btn-primary"
            :disabled="savingExamples"
            @click="emit('save-kb-examples', report.suggestedKbExamples)"
          >
            <span v-if="savingExamples" class="loading loading-spinner loading-xs"></span>
            {{ savingExamples ? "存入中..." : "一键存入角色知识库" }}
          </button>
        </div>
        <div class="text-base-content/80 max-h-36 overflow-y-auto whitespace-pre-line leading-relaxed">
          {{ report.suggestedKbExamples }}
        </div>
        <p v-if="examplesSavedMsg" class="text-success font-medium">{{ examplesSavedMsg }}</p>
      </div>
    </div>

    <!-- 提交前看一眼确认条 -->
    <div
      v-if="awaitingConfirm && report.compliance?.status !== 'blocked'"
      class="rounded-md border border-primary/35 bg-primary/10 p-2.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
    >
      <span class="text-base-content leading-relaxed">
        请确认以上联网资料与角色说话草案；如需调整可直接在上方改要求或展开下方细节修改。
      </span>
      <div class="flex items-center gap-1.5 shrink-0">
        <button
          type="button"
          class="btn btn-xs btn-ghost"
          @click="emit('dismiss-confirm')"
        >
          先改改
        </button>
        <button
          type="button"
          class="btn btn-xs btn-primary"
          :disabled="submitting"
          @click="emit('confirm-submit')"
        >
          {{ submitting ? "提交中..." : "确认采用并保存" }}
        </button>
      </div>
    </div>
  </div>
</template>
