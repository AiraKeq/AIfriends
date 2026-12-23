<script setup>
import { ref, watch } from "vue";

const props = defineProps({
  personaPrompt: {
    type: String,
    default: "",
  },
  summarizing: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits(["summarize-prompt"]);
const myPersonaPrompt = ref(props.personaPrompt || "");

watch(
  () => props.personaPrompt,
  newVal => {
    myPersonaPrompt.value = newVal || "";
  }
);

function setPersonaPrompt(val) {
  myPersonaPrompt.value = val ?? "";
}

defineExpose({
  myPersonaPrompt,
  setPersonaPrompt,
});
</script>

<template>
  <fieldset class="fieldset w-full mt-1">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <label class="label text-base flex items-center gap-2 py-1">
        <span>角色详细提示词</span>
        <span class="badge badge-xs badge-ghost font-normal">仅描述性格背景与语气（示例放知识库）</span>
      </label>
      <button
        v-if="myPersonaPrompt.trim()"
        type="button"
        class="btn btn-xs btn-outline shrink-0"
        :disabled="summarizing"
        @click="emit('summarize-prompt')"
      >
        <span v-if="summarizing" class="loading loading-spinner loading-xs"></span>
        {{ summarizing ? "Agent 理解中..." : "总结为下方「角色设定」" }}
      </button>
    </div>
    <textarea
      v-model="myPersonaPrompt"
      rows="6"
      placeholder="单纯描述这个角色是怎么样的：出身背景、性格脾气、自称与称呼、平时说话语气及专属忌讳（具体的多场景对话示例可放进下方角色知识库）。"
      class="textarea textarea-bordered w-full bg-base-100 text-sm leading-relaxed"
    ></textarea>
  </fieldset>
</template>
