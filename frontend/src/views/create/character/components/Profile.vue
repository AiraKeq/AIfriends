<script setup>
import {ref, watch} from "vue";

const props = defineProps(['profile'])
const myProfile  = ref(props.profile)

watch(()=>props.profile,newVal =>{
  myProfile.value = newVal
})

function setProfile(val) {
  myProfile.value = val ?? "";
}

defineExpose({
  myProfile,
  setProfile,
})

</script>

<template>
  <fieldset class="fieldset w-full">
    <label class="label text-base flex items-center justify-between gap-2">
      <span>角色介绍</span>
      <span class="badge badge-xs badge-ghost font-normal">展示在主页与空间卡片</span>
    </label>
    <textarea
      v-model="myProfile"
      rows="3"
      placeholder="写 1~3 句给访客看的简介（展示在主页卡片，如：热爱画画的都市插画师，说话真诚温柔、喜欢听雨声）"
      class="textarea textarea-bordered w-full bg-base-100 text-sm leading-relaxed"
    ></textarea>
  </fieldset>
</template>

<style scoped>

</style>