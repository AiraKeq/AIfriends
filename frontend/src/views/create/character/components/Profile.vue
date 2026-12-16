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
  <fieldset>
    <label class="'label text-base'">角色介绍</label>
    <textarea v-model="myProfile" rows="6" class="textarea w-108"></textarea>
  </fieldset>
</template>

<style scoped>

</style>