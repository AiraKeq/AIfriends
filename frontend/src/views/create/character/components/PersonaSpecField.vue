<script setup>
import { computed, ref, watch } from "vue";
import api from "@/js/http/api.js";

const props = defineProps({
  curSpec: {
    type: Object,
    default: null,
  },
  resolveMeta: {
    type: Function,
    default: null,
  },
});

const expanded = ref(false);
const styleMode = ref("");
const address = ref("");
const relationship = ref("");
const toneText = ref("");
const catchphrasesText = ref("");
const emotionStyle = ref("");
const forbiddenText = ref("");
const examples = ref([]);

const generating = ref(false);
const genStatus = ref("");
const genError = ref("");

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

function addExample() {
  if (examples.value.length >= 3) return;
  examples.value.push({ user: "", assistant: "" });
}

function removeExample(idx) {
  examples.value.splice(idx, 1);
}

async function handleGeneratePreview() {
  genError.value = "";
  genStatus.value = "";
  const meta = props.resolveMeta ? props.resolveMeta() : {};
  const name = (meta?.name || "").trim();
  const profile = (meta?.profile || "").trim();
  if (!name) {
    genError.value = "请先填写角色名字";
    return;
  }
  if (!profile) {
    genError.value = "请先填写角色介绍，才能帮你生成说话设定";
    return;
  }

  generating.value = true;
  try {
    const res = await api.post("/api/create/character/persona_preview/", {
      name,
      profile,
      style_mode: styleMode.value,
    });
    const data = res.data;
    if (data.result === "success" && data.persona_spec) {
      applySpec(data.persona_spec);
      expanded.value = true;
      genStatus.value = data.generated
        ? "已按去 AI 味规范生成草案，你可以直接修改细节"
        : "模型接口暂未就绪，已先识别风格定位，可手动补充或保存后重试";
    } else {
      genError.value = data.result || "生成失败，请稍后重试";
    }
  } catch (err) {
    genError.value = err?.response?.data?.result || "生成请求失败，可先直接保存或手动填写";
  } finally {
    generating.value = false;
  }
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
});
</script>

<template>
  <fieldset class="fieldset w-full mt-2">
    <div class="rounded-box border border-base-content/15 bg-base-200/55">
      <div class="flex items-center justify-between gap-2 px-3.5 py-2.5">
        <button
          type="button"
          class="flex items-center gap-2 text-left text-sm font-medium text-base-content hover:opacity-80 cursor-pointer flex-1 min-w-0"
          @click="expanded = !expanded"
        >
          <span class="truncate">高级说话设定（可选）</span>
          <span class="badge badge-sm badge-ghost shrink-0">
            {{ configuredCount > 0 ? `已设 ${configuredCount} 项` : "不填则自动生成" }}
          </span>
        </button>

        <div class="flex items-center gap-1.5 shrink-0">
          <button
            type="button"
            class="btn btn-xs btn-outline"
            :disabled="generating"
            @click="handleGeneratePreview"
          >
            <span v-if="generating" class="loading loading-spinner loading-xs"></span>
            {{ generating ? "生成中..." : "AI 生成一份" }}
          </button>
          <button
            type="button"
            class="btn btn-xs btn-ghost"
            @click="expanded = !expanded"
          >
            {{ expanded ? "收起" : "展开" }}
          </button>
        </div>
      </div>

      <div v-if="genStatus" class="px-3.5 pb-2 text-xs text-success">{{ genStatus }}</div>
      <div v-if="genError" class="px-3.5 pb-2 text-xs text-error">{{ genError }}</div>

      <div v-show="expanded" class="px-3.5 pb-3.5 pt-1 space-y-3 border-t border-base-content/10">
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
          <div>
            <label class="label text-xs text-base-content/75 py-1">说话风格定位</label>
            <select v-model="styleMode" class="select select-sm select-bordered w-full bg-base-100">
              <option value="">自动判断（按角色定位）</option>
              <option value="companion">日常陪伴（随性短句节奏）</option>
              <option value="advisor">知识顾问（清晰完整答疑）</option>
            </select>
          </div>

          <div>
            <label class="label text-xs text-base-content/75 py-1">对你的称呼</label>
            <input
              v-model="address"
              type="text"
              maxlength="24"
              placeholder="如：老板、喂（留空则不固定）"
              class="input input-sm input-bordered w-full bg-base-100"
            />
          </div>
        </div>

        <div>
          <label class="label text-xs text-base-content/75 py-1">双方关系</label>
          <input
            v-model="relationship"
            type="text"
            maxlength="80"
            placeholder="如：熟到不用找话题的老同学、一起踩坑的后端同事"
            class="input input-sm input-bordered w-full bg-base-100"
          />
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
          <div>
            <label class="label text-xs text-base-content/75 py-1">说话语气（顿号/逗号分隔）</label>
            <input
              v-model="toneText"
              type="text"
              placeholder="如：直白松弛、嘴硬心软"
              class="input input-sm input-bordered w-full bg-base-100"
            />
          </div>

          <div>
            <label class="label text-xs text-base-content/75 py-1">口头禅（最多 2 个，可留空）</label>
            <input
              v-model="catchphrasesText"
              type="text"
              placeholder="如：行吧、少来"
              class="input input-sm input-bordered w-full bg-base-100"
            />
          </div>
        </div>

        <div>
          <label class="label text-xs text-base-content/75 py-1">情绪与收尾方式</label>
          <input
            v-model="emotionStyle"
            type="text"
            maxlength="160"
            placeholder="如：吐槽后直接停住，不用鸡汤开导或每句末尾反问"
            class="input input-sm input-bordered w-full bg-base-100"
          />
        </div>

        <div>
          <label class="label text-xs text-base-content/75 py-1">说话禁区（顿号/逗号分隔）</label>
          <input
            v-model="forbiddenText"
            type="text"
            placeholder="如：别用客服腔、不要叫小朋友"
            class="input input-sm input-bordered w-full bg-base-100"
          />
        </div>

        <div class="space-y-2">
          <div class="flex items-center justify-between">
            <label class="label text-xs text-base-content/75 py-1">
              示范对话（最多 3 组，让 TA 学你的真实节奏）
            </label>
            <button
              v-if="examples.length < 3"
              type="button"
              class="btn btn-xs btn-ghost"
              @click="addExample"
            >
              + 添加一组
            </button>
          </div>

          <div
            v-for="(ex, idx) in examples"
            :key="idx"
            class="rounded-lg border border-base-content/10 bg-base-100/80 p-2.5 space-y-1.5"
          >
            <div class="flex items-center justify-between gap-2">
              <span class="text-xs text-base-content/60">示范 {{ idx + 1 }}</span>
              <button
                type="button"
                class="btn btn-xs btn-ghost text-error"
                @click="removeExample(idx)"
              >
                删除
              </button>
            </div>
            <input
              v-model="ex.user"
              type="text"
              placeholder="用户说（例如：今天好累）"
              class="input input-xs input-bordered w-full bg-base-100"
            />
            <input
              v-model="ex.assistant"
              type="text"
              placeholder="角色回（例如：那早点睡）"
              class="input input-xs input-bordered w-full bg-base-100"
            />
          </div>

          <p v-if="!examples.length" class="text-xs text-base-content/55">
            暂未填写示范对话；可点上方「AI 生成一份」快速生成，或直接提交由系统在后台补齐。
          </p>
        </div>
      </div>
    </div>
  </fieldset>
</template>
