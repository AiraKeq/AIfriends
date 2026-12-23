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
});

const emit = defineEmits(["apply-suggested-profile", "apply-suggested-prompt", "confirm-submit"]);

const advancedExpanded = ref(false);
const userPrompt = ref("");
const styleMode = ref("");
const address = ref("");
const relationship = ref("");
const toneText = ref("");
const catchphrasesText = ref("");
const emotionStyle = ref("");
const forbiddenText = ref("");
const examples = ref([]);

const generating = ref(false);
const genError = ref("");
const auditReport = ref(null);
const awaitingConfirm = ref(false);
const reviewedSignature = ref("");
const bypassedSignature = ref("");
const researchedName = ref("");

function splitTags(raw) {
  return String(raw || "")
    .split(/[，,、；;\n]+/)
    .map(item => item.trim())
    .filter(Boolean);
}

function applySpec(spec) {
  if (!spec || typeof spec !== "object") return;
  styleMode.value = spec.style_mode || "";
  address.value = spec.address || "";
  relationship.value = spec.relationship || "";
  toneText.value = Array.isArray(spec.tone) ? spec.tone.join("、") : "";
  catchphrasesText.value = Array.isArray(spec.catchphrases) ? spec.catchphrases.join("、") : "";
  emotionStyle.value = spec.emotion_style || "";
  forbiddenText.value = Array.isArray(spec.forbidden) ? spec.forbidden.join("、") : "";
  examples.value = Array.isArray(spec.examples)
    ? spec.examples.slice(0, 3).map(ex => ({
        user: String(ex?.user || ""),
        assistant: String(ex?.assistant || ex?.character || ""),
      }))
    : [];
}

watch(
  () => props.curSpec,
  newVal => {
    if (newVal && typeof newVal === "object") {
      applySpec(newVal);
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
  if (examples.value.some(ex => ex.user.trim() && ex.assistant.trim())) count += 1;
  return count;
});

function currentSignature(meta) {
  return JSON.stringify({
    name: (meta?.name || "").trim(),
    profile: (meta?.profile || "").trim(),
    personaPrompt: (meta?.personaPrompt || "").trim(),
    userPrompt: userPrompt.value.trim(),
  });
}

async function handleGeneratePreview({ forSubmit = false } = {}) {
  genError.value = "";
  const meta = props.resolveMeta ? props.resolveMeta() : {};
  const name = (meta?.name || "").trim();
  const profile = (meta?.profile || "").trim();
  const personaPrompt = (meta?.personaPrompt || "").trim();
  if (!name) {
    genError.value = "请先填写角色名字";
    return false;
  }

  generating.value = true;
  const sig = currentSignature(meta);
  const canReuseResearch = Boolean(auditReport.value?.research?.searched && researchedName.value === name);
  const currentSpecPayload = configuredCount.value > 0 && userPrompt.value.trim() ? getSpecPayload() : null;
  try {
    const res = await api.post("/api/create/character/persona_preview/", {
      name,
      profile,
      persona_prompt: personaPrompt,
      user_prompt: userPrompt.value.trim(),
      style_mode: styleMode.value,
      current_spec: currentSpecPayload,
      prior_research: canReuseResearch ? auditReport.value.research : null,
    });
    const data = res.data;
    if (data.result === "success" && data.persona_spec) {
      if (data.compliance?.status !== "blocked") {
        applySpec(data.persona_spec);
      }
      auditReport.value = {
        research: data.research || {},
        compliance: data.compliance || {},
        integrationNotes: data.integration_notes || "",
        modifications: Array.isArray(data.modifications) ? data.modifications : [],
        suggestedProfile: data.suggested_profile || "",
        suggestedPrompt: data.suggested_prompt || "",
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
    reviewedSignature.value !== sig &&
    bypassedSignature.value !== sig &&
    configuredCount.value <= 1;

  if (hasCustomPromptPending || needsCreatePreview) {
    const ok = await handleGeneratePreview({ forSubmit: true });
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
  const cleanExamples = examples.value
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
    examples: cleanExamples,
  };
}

defineExpose({
  getSpecPayload,
  prepareForSubmit,
});
</script>

<template>
  <fieldset class="fieldset w-full mt-2">
    <div class="rounded-box border border-base-content/15 bg-base-200/55 p-3.5 space-y-3">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div class="flex items-center gap-2 min-w-0">
          <span class="text-sm font-semibold text-base-content">角色设定 AI 助手</span>
          <span
            class="badge badge-xs shrink-0"
            :class="auditReport?.compliance?.status === 'blocked' ? 'badge-error' : (auditReport ? 'badge-success' : 'badge-ghost')"
          >
            {{
              auditReport?.compliance?.status === "blocked"
                ? "存在违规项"
                : auditReport
                  ? "已调研规划"
                  : configuredCount > 0
                    ? `已设 ${configuredCount} 项`
                    : "自动联网 + 审核"
            }}
          </span>
        </div>

        <button
          type="button"
          class="btn btn-xs btn-neutral shrink-0"
          :disabled="generating"
          @click="handleGeneratePreview({ forSubmit: false })"
        >
          <span v-if="generating" class="loading loading-spinner loading-xs"></span>
          {{
            generating
              ? "AI 助手规划中..."
              : auditReport && userPrompt.trim()
                ? "按意见微调当前草案"
                : "联网查资料并生成 / 审核设定"
          }}
        </button>
      </div>

      <div>
        <textarea
          v-model="userPrompt"
          rows="2"
          placeholder="可选：向 AI 助手提修改意见或指令（如：语气更真诚温柔且有留白、不用二选一反问）。点右上角按钮后会联网核查并生成简介、详细提示词与示范对话。"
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
        @apply-suggested-profile="handleApplySuggestedProfile"
        @apply-suggested-prompt="handleApplySuggestedPrompt"
        @confirm-submit="handleConfirmSubmit"
        @dismiss-confirm="awaitingConfirm = false"
        @update-research-habits="handleUpdateResearchHabits"
        @regenerate-from-research="handleGeneratePreview({ forSubmit: false })"
      />

      <div>
        <button
          type="button"
          class="btn btn-xs btn-ghost px-1 text-base-content/70"
          @click="advancedExpanded = !advancedExpanded"
        >
          {{ advancedExpanded ? "收起底层细节 ▲" : "手动微调底层设定（可选） ▼" }}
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
          v-model:examples="examples"
        />
      </div>
    </div>
  </fieldset>
</template>
