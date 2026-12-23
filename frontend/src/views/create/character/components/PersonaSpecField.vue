<script setup>
import { computed, ref, watch } from "vue";
import api from "@/js/http/api.js";
import PersonaAuditPanel from "./PersonaAuditPanel.vue";
import PersonaAdvancedFields from "./PersonaAdvancedFields.vue";

const props = defineProps({
  curSpec: {
    type: Object,
    default: null,
  },
  resolveMeta: {
    type: Function,
    default: null,
  },
  strictPreviewOnCreate: {
    type: Boolean,
    default: false,
  },
  submitting: {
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
  "save-kb-examples",
  "generating-change",
]);

const advancedExpanded = ref(false);
const userPrompt = ref("");
const styleMode = ref("");
const address = ref("");
const relationship = ref("");
const toneText = ref("");
const catchphrasesText = ref("");
const emotionStyle = ref("");
const forbiddenText = ref("");
const legacyExamples = ref([]);
const baselineSpec = ref(null);
const lastSyncedPrompt = ref("");

const generating = ref(false);
const genError = ref("");
const auditReport = ref(null);
const awaitingConfirm = ref(false);
const reviewedSignature = ref("");
const bypassedSignature = ref("");
const researchedName = ref("");

watch(generating, val => {
  emit("generating-change", val);
});

function splitTags(raw) {
  return String(raw || "")
    .split(/[，,、；;\n]+/)
    .map(item => item.trim())
    .filter(Boolean);
}

function buildNormalizedSpec(spec) {
  const s = spec && typeof spec === "object" ? spec : {};
  return {
    style_mode: s.style_mode || "",
    address: (s.address || "").trim(),
    relationship: (s.relationship || "").trim(),
    tone: Array.isArray(s.tone) ? s.tone.slice(0, 5) : [],
    catchphrases: Array.isArray(s.catchphrases) ? s.catchphrases.slice(0, 5) : [],
    emotion_style: (s.emotion_style || "").trim(),
    forbidden: Array.isArray(s.forbidden) ? s.forbidden.slice(0, 6) : [],
  };
}

function applySpec(spec, { resetBaseline = false } = {}) {
  if (!spec || typeof spec !== "object") return;
  styleMode.value = spec.style_mode || "";
  address.value = spec.address || "";
  relationship.value = spec.relationship || "";
  toneText.value = Array.isArray(spec.tone) ? spec.tone.join("、") : "";
  catchphrasesText.value = Array.isArray(spec.catchphrases) ? spec.catchphrases.join("、") : "";
  emotionStyle.value = spec.emotion_style || "";
  forbiddenText.value = Array.isArray(spec.forbidden) ? spec.forbidden.join("、") : "";
  legacyExamples.value = Array.isArray(spec.examples)
    ? spec.examples.slice(0, 3).map(ex => ({
        user: String(ex?.user || ""),
        assistant: String(ex?.assistant || ex?.character || ""),
      }))
    : [];
  if (resetBaseline) {
    baselineSpec.value = buildNormalizedSpec(getSpecPayload());
  }
}

watch(
  () => props.curSpec,
  newVal => {
    if (newVal && typeof newVal === "object") {
      applySpec(newVal, { resetBaseline: true });
      const metaPrompt = (props.resolveMeta?.()?.personaPrompt || "").trim();
      if (metaPrompt) lastSyncedPrompt.value = metaPrompt;
    }
  },
  { immediate: true, deep: true }
);

const configuredCount = computed(() => {
  let count = 0;
  if (styleMode.value) count += 1;
  if (address.value.trim()) count += 1;
  if (relationship.value.trim()) count += 1;
  if (splitTags(toneText.value).length) count += 1;
  if (splitTags(catchphrasesText.value).length) count += 1;
  if (emotionStyle.value.trim()) count += 1;
  if (splitTags(forbiddenText.value).length) count += 1;
  return count;
});

watch(
  configuredCount,
  val => {
    if (val > 0) advancedExpanded.value = true;
  },
  { immediate: true }
);

const hasPersonaPrompt = computed(() => Boolean((props.resolveMeta?.()?.personaPrompt || "").trim()));

const specModified = computed(() => {
  if (!baselineSpec.value) return false;
  return JSON.stringify(buildNormalizedSpec(getSpecPayload())) !== JSON.stringify(baselineSpec.value);
});

function currentSignature(meta) {
  return JSON.stringify({
    name: (meta?.name || "").trim(),
    profile: (meta?.profile || "").trim(),
    personaPrompt: (meta?.personaPrompt || "").trim(),
    userPrompt: userPrompt.value.trim(),
  });
}

async function handleGeneratePreview({ forSubmit = false, action = "auto" } = {}) {
  genError.value = "";
  const meta = props.resolveMeta ? props.resolveMeta() : {};
  const name = (meta?.name || "").trim();
  const profile = (meta?.profile || "").trim();
  const personaPrompt = (meta?.personaPrompt || "").trim();
  if (!name) {
    genError.value = "请先填写角色名字";
    return false;
  }

  let resolvedAction = action;
  if (resolvedAction === "auto") {
    if (personaPrompt && !userPrompt.value.trim() && specModified.value) {
      resolvedAction = "sync_from_spec";
    } else if (personaPrompt && !userPrompt.value.trim()) {
      resolvedAction = "summarize";
    } else {
      resolvedAction = "draft";
    }
  }
  if (resolvedAction === "summarize" && !personaPrompt) {
    genError.value = "请先在上方填写角色详细提示词，再让 Agent 总结理解";
    return false;
  }

  generating.value = true;
  const sig = currentSignature(meta);
  const canReuseResearch = Boolean(auditReport.value?.research?.searched && researchedName.value === name);
  const currentSpecPayload = configuredCount.value > 0 ? getSpecPayload() : null;
  try {
    const res = await api.post("/api/create/character/persona_preview/", {
      name,
      profile,
      persona_prompt: personaPrompt,
      user_prompt: userPrompt.value.trim(),
      style_mode: styleMode.value,
      action: resolvedAction,
      current_spec: currentSpecPayload,
      base_spec: resolvedAction === "sync_from_spec" ? baselineSpec.value : null,
      prior_research: canReuseResearch ? auditReport.value.research : null,
    });
    const data = res.data;
    if (data.result === "success" && data.persona_spec) {
      if (data.compliance?.status !== "blocked") {
        applySpec(data.persona_spec, { resetBaseline: true });
        if (resolvedAction === "sync_from_spec" && data.suggested_prompt) {
          emit("apply-suggested-prompt", data.suggested_prompt);
          lastSyncedPrompt.value = data.suggested_prompt.trim();
        } else if (resolvedAction === "summarize") {
          lastSyncedPrompt.value = personaPrompt;
        } else if (resolvedAction === "draft" && data.suggested_prompt && !personaPrompt) {
          lastSyncedPrompt.value = data.suggested_prompt.trim();
        }
        advancedExpanded.value = true;
      }
      auditReport.value = {
        action: data.action || resolvedAction,
        research: data.research || {},
        compliance: data.compliance || {},
        integrationNotes: data.integration_notes || "",
        modifications: Array.isArray(data.modifications) ? data.modifications : [],
        suggestedProfile: data.suggested_profile || "",
        suggestedPrompt: data.suggested_prompt || "",
        suggestedKbExamples: data.suggested_kb_examples || "",
        assistantSummary: data.assistant_summary || "",
      };
      researchedName.value = name;
      reviewedSignature.value = sig;
      awaitingConfirm.value = forSubmit && data.compliance?.status !== "blocked";
      if (!data.generated && data.compliance?.status !== "blocked") {
        bypassedSignature.value = sig;
      }
      return data.compliance?.status !== "blocked";
    }
    genError.value = data.result || "设定规划失败，请稍后重试";
    bypassedSignature.value = sig;
    return false;
  } catch (err) {
    genError.value = err?.response?.data?.result || "角色设定助手请求失败，可直接调整后继续";
    bypassedSignature.value = sig;
    return false;
  } finally {
    generating.value = false;
  }
}

async function prepareForSubmit() {
  const meta = props.resolveMeta ? props.resolveMeta() : {};
  const sig = currentSignature(meta);
  if (auditReport.value?.compliance?.status === "blocked" && reviewedSignature.value === sig) {
    genError.value = "自定义提示词未通过合规审核，请先删改后再保存。";
    return false;
  }
  if (awaitingConfirm.value && reviewedSignature.value === sig) {
    awaitingConfirm.value = false;
    return true;
  }

  const hasCustomPromptPending = Boolean(userPrompt.value.trim()) && reviewedSignature.value !== sig;
  const needsCreatePreview =
    props.strictPreviewOnCreate &&
    !hasPersonaPrompt.value &&
    reviewedSignature.value !== sig &&
    bypassedSignature.value !== sig &&
    configuredCount.value <= 1;

  if (hasCustomPromptPending || needsCreatePreview) {
    const ok = await handleGeneratePreview({ forSubmit: true, action: "draft" });
    if (!ok) {
      return bypassedSignature.value === sig && !hasCustomPromptPending;
    }
    return false;
  }
  return true;
}

function handleApplySuggestedProfile(text) {
  emit("apply-suggested-profile", text);
}

function handleApplySuggestedPrompt(text) {
  emit("apply-suggested-prompt", text);
  if (text) lastSyncedPrompt.value = text.trim();
}

function handleSaveKbExamples(text) {
  emit("save-kb-examples", text);
}

function handleConfirmSubmit() {
  awaitingConfirm.value = false;
  emit("confirm-submit");
}

function handleUpdateResearchHabits(nextHabits) {
  if (!auditReport.value?.research) return;
  auditReport.value = {
    ...auditReport.value,
    research: {
      ...auditReport.value.research,
      habits: nextHabits,
    },
  };
}

function getSpecPayload() {
  const cleanLegacyExamples = legacyExamples.value
    .map(ex => ({
      user: ex.user.trim(),
      assistant: ex.assistant.trim(),
    }))
    .filter(ex => ex.user && ex.assistant)
    .slice(0, 3);

  return {
    style_mode: styleMode.value,
    address: address.value.trim(),
    relationship: relationship.value.trim(),
    tone: splitTags(toneText.value).slice(0, 5),
    catchphrases: splitTags(catchphrasesText.value).slice(0, 5),
    emotion_style: emotionStyle.value.trim(),
    forbidden: splitTags(forbiddenText.value).slice(0, 6),
    examples: cleanLegacyExamples,
  };
}

defineExpose({
  getSpecPayload,
  prepareForSubmit,
  summarizePromptNow: () => handleGeneratePreview({ forSubmit: false, action: "summarize" }),
  isSpecModifiedFromBaseline: () => specModified.value,
  wasPromptAlreadySynced: currentPrompt => (currentPrompt || "").trim() === lastSyncedPrompt.value,
});
</script>

<template>
  <fieldset class="fieldset w-full mt-2">
    <div class="rounded-box border border-base-content/15 bg-base-200/55 p-3.5 space-y-3">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div class="flex items-center gap-2 min-w-0">
          <span class="text-sm font-semibold text-base-content">角色设定（Agent 理解）</span>
          <span
            class="badge badge-xs shrink-0"
            :class="auditReport?.compliance?.status === 'blocked' ? 'badge-error' : (specModified ? 'badge-warning' : (auditReport || configuredCount > 0 ? 'badge-success' : 'badge-ghost'))"
          >
            {{
              auditReport?.compliance?.status === "blocked"
                ? "存在违规项"
                : specModified && hasPersonaPrompt
                  ? "设定已调改 · 待同步回写"
                  : auditReport
                    ? "已与提示词对齐"
                    : configuredCount > 0
                      ? `已提炼 ${configuredCount} 项`
                      : "等待从提示词总结"
            }}
          </span>
        </div>

        <div class="flex flex-wrap items-center gap-1.5 shrink-0">
          <button
            v-if="hasPersonaPrompt"
            type="button"
            class="btn btn-xs btn-outline"
            :disabled="generating"
            @click="handleGeneratePreview({ forSubmit: false, action: 'summarize' })"
          >
            <span v-if="generating" class="loading loading-spinner loading-xs"></span>
            从提示词总结理解
          </button>
          <button
            type="button"
            class="btn btn-xs btn-neutral"
            :disabled="generating"
            @click="handleGeneratePreview({ forSubmit: false, action: 'draft' })"
          >
            <span v-if="generating" class="loading loading-spinner loading-xs"></span>
            {{ generating ? "处理中..." : (userPrompt.trim() ? "按要求改写提示词与示例" : "联网查资料起草") }}
          </button>
        </div>
      </div>

      <div>
        <button
          type="button"
          class="btn btn-xs btn-ghost px-1 text-base-content/70"
          @click="advancedExpanded = !advancedExpanded"
        >
          {{ advancedExpanded ? "收起 Agent 理解的设定条目 ▲" : "查看 / 调改 Agent 理解的设定条目 ▼" }}
        </button>

        <PersonaAdvancedFields
          v-show="advancedExpanded"
          v-model:styleMode="styleMode"
          v-model:address="address"
          v-model:relationship="relationship"
          v-model:toneText="toneText"
          v-model:catchphrasesText="catchphrasesText"
          v-model:emotionStyle="emotionStyle"
          v-model:forbiddenText="forbiddenText"
          v-model:legacyExamples="legacyExamples"
        />

        <div
          v-if="specModified && hasPersonaPrompt"
          class="mt-2.5 rounded-lg border border-primary/35 bg-primary/10 px-3 py-2 flex flex-wrap items-center justify-between gap-2 text-xs"
        >
          <span class="text-base-content leading-relaxed">
            你调改了上方的「角色设定」，点右侧按钮让 Agent 按你的修改同步改写「角色详细提示词」：
          </span>
          <button
            type="button"
            class="btn btn-xs btn-primary shrink-0"
            :disabled="generating"
            @click="handleGeneratePreview({ forSubmit: false, action: 'sync_from_spec' })"
          >
            <span v-if="generating" class="loading loading-spinner loading-xs"></span>
            按新设定同步提示词
          </button>
        </div>
      </div>

      <div>
        <textarea
          v-model="userPrompt"
          rows="2"
          placeholder="可选：给 AI 助手额外指令（例如：按萌娘百科和 HoYoWiki 语气起草，或把风格调得更幽默护短）。"
          class="textarea textarea-sm textarea-bordered w-full bg-base-100 text-xs leading-relaxed"
        ></textarea>
      </div>

      <div v-if="genError" class="text-xs text-error">{{ genError }}</div>

      <PersonaAuditPanel
        v-if="auditReport"
        :report="auditReport"
        :spec="getSpecPayload()"
        :awaitingConfirm="awaitingConfirm"
        :submitting="submitting"
        :generating="generating"
        :savingExamples="savingExamples"
        :examplesSavedMsg="examplesSavedMsg"
        @apply-suggested-profile="handleApplySuggestedProfile"
        @apply-suggested-prompt="handleApplySuggestedPrompt"
        @confirm-submit="handleConfirmSubmit"
        @dismiss-confirm="awaitingConfirm = false"
        @update-research-habits="handleUpdateResearchHabits"
        @regenerate-from-research="handleGeneratePreview({ forSubmit: false, action: 'draft' })"
        @save-kb-examples="handleSaveKbExamples"
      />
    </div>
  </fieldset>
</template>
