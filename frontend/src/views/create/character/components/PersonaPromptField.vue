<script setup>
import { ref, watch } from "vue";

const props = defineProps(["personaPrompt"]);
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
    <label class="label text-base flex items-center justify-between gap-2">
      <span>角色详细提示词</span>
      <span class="badge badge-xs badge-ghost font-normal">仅对话注入 · 主页卡片不显示</span>
    </label>
    <textarea
      v-model="myPersonaPrompt"
      rows="6"
      placeholder="可选：填写完整的角色人物小传、说话风格、禁用语、边界规则与语气样本。仅发给模型参与对话，不会暴露在首页卡片上。"
      class="textarea textarea-bordered w-full bg-base-100 text-sm leading-relaxed"
    ></textarea>
  </fieldset>
</template>
