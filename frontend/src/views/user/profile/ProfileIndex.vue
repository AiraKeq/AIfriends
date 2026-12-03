<script setup>

import Username from "@/views/user/profile/components/Username.vue";
import Photo from "@/views/user/profile/components/Photo.vue";
import {useUserStore} from "@/stores/user.js";
import Profile from "@/views/user/profile/components/Profile.vue";
import {onMounted, ref, useTemplateRef} from "vue";
import api from "@/js/http/api.js";
import {base64ToFile} from "@/js/utils/base64_to_file.js";

const user = useUserStore()

const photoRef = useTemplateRef('photo-ref')
const profileRef = useTemplateRef('profile-ref')
const usernameRef = useTemplateRef('username-ref')
const errorMessage = ref('')

const qqBinding = ref(null)
const bindCode = ref(null)
const qqMessage = ref('')
const qqLoading = ref(false)

const showFollowing = ref(user.showFollowing)
const showFollowers = ref(user.showFollowers)
const privacyLoading = ref(false)
const privacyMessage = ref('')

async function loadPrivacySettings() {
  try {
    const res = await api.get('/api/user/privacy/')
    if (res.data?.result === 'success') {
      showFollowing.value = res.data.show_following
      showFollowers.value = res.data.show_followers
      user.showFollowing = res.data.show_following
      user.showFollowers = res.data.show_followers
    }
  } catch (err) {
    console.log(err)
  }
}

async function handlePrivacyChange() {
  privacyMessage.value = ''
  privacyLoading.value = true
  try {
    const res = await api.post('/api/user/privacy/', {
      show_following: showFollowing.value,
      show_followers: showFollowers.value,
    })
    if (res.data?.result === 'success') {
      showFollowing.value = res.data.show_following
      showFollowers.value = res.data.show_followers
      user.showFollowing = res.data.show_following
      user.showFollowers = res.data.show_followers
      privacyMessage.value = '隐私设置已保存'
    } else {
      privacyMessage.value = res.data?.result || '保存失败'
    }
  } catch (err) {
    privacyMessage.value = '保存隐私设置失败，请稍后重试'
  } finally {
    privacyLoading.value = false
  }
}

async function loadQQBinding() {
  try {
    const res = await api.get('/api/user/qq_binding/status/')
    if (res.data?.result === 'success') {
      qqBinding.value = res.data.binding
      bindCode.value = res.data.bind_code
    }
  } catch (err) {
    console.log(err)
  }
}

async function handleGenerateBindCode() {
  qqMessage.value = ''
  qqLoading.value = true
  try {
    const res = await api.post('/api/user/qq_binding/code/')
    if (res.data?.result === 'success') {
      bindCode.value = { code: res.data.code, expires_at: res.data.expires_at }
    } else {
      qqMessage.value = res.data?.result || '生成失败'
    }
  } catch (err) {
    qqMessage.value = '生成绑定码失败，请稍后重试'
  } finally {
    qqLoading.value = false
  }
}

async function handleUnbindQQ() {
  qqMessage.value = ''
  qqLoading.value = true
  try {
    const res = await api.post('/api/user/qq_binding/unbind/')
    if (res.data?.result === 'success') {
      qqBinding.value = null
      bindCode.value = null
      qqMessage.value = '已解除 QQ 绑定'
    } else {
      qqMessage.value = res.data?.result || '解绑失败'
    }
  } catch (err) {
    qqMessage.value = '解绑失败，请稍后重试'
  } finally {
    qqLoading.value = false
  }
}

onMounted(() => {
  loadQQBinding()
  loadPrivacySettings()
})

async function handleUpdate(){
  const photo = photoRef.value.myPhoto
  const username = usernameRef.value.myUsername.trim()
  const profile = profileRef.value.myProfile.trim()

  errorMessage.value= ''
  if(!photo){
    errorMessage.value = '头像不能为空'
  }else if(!username){
    errorMessage.value = '用户名不能为空'
  }else if(!profile){
    errorMessage.value = '简介不能为空'
  }else{
    const formData = new FormData()
    formData.append('username',username)
    formData.append('profile',profile)
    if(photo!==user.photo){
      formData.append('photo',base64ToFile(photo,'photo.png'))
    }
    try{
      const res = await api.post('/api/user/profile/update/',formData)
      const data = res.data
      if(data.result === 'success'){
        user.setUserInfo(data)
      }else{
        errorMessage.value = data.result
      }
    }catch(err){
      console.log(err)
    }
  }
}
</script>

<template>
  <div class="flex flex-col items-center gap-6 px-4 pb-12">
    <div class="card w-full max-w-120 bg-base-100/95 backdrop-blur-xs border border-base-content/25 shadow-md mt-8 sm:mt-14">
      <div class="card-body">
        <h3 class="text-lg font-bold my-4">编辑资料</h3>
        <Photo ref="photo-ref" :photo="user.photo"/>
        <Username ref="username-ref" :username="user.username"/>
        <Profile ref="profile-ref" :profile="user.profile"/>

        <p v-if="errorMessage" class="text-sm text-red-500">{{errorMessage}}</p>

        <div class="flex justify-center">
          <button @click="handleUpdate" class="btn btn-neutral w-60 mt-2">更新</button>
        </div>
      </div>
    </div>

    <div class="card w-full max-w-120 bg-base-100/95 backdrop-blur-xs border border-base-content/25 shadow-md">
      <div class="card-body gap-3">
        <h3 class="text-lg font-bold">QQ 机器人绑定</h3>
        <p class="text-xs opacity-70">
          生成一次性绑定码后，私聊 QQ 机器人发送 <code class="px-1 py-0.5 rounded bg-base-300">/绑定 绑定码</code>，经管理员审核通过即可在 QQ 私聊使用。
        </p>

        <div v-if="qqBinding" class="text-sm space-y-1 bg-base-200/80 border border-base-content/20 p-3 rounded-lg">
          <div>绑定 QQ：<strong>{{ qqBinding.qq_id }}</strong></div>
          <div>当前状态：<strong>{{ qqBinding.status_display }}</strong></div>
          <div v-if="qqBinding.active_character">当前角色：{{ qqBinding.active_character }}</div>
        </div>
        <div v-else class="text-sm opacity-75">当前尚未绑定 QQ 号。</div>

        <div v-if="bindCode" class="bg-base-200/80 border border-base-content/20 p-3 rounded-lg text-sm space-y-1">
          <div>一次性绑定码：<code class="font-bold text-base">{{ bindCode.code }}</code></div>
          <div class="text-xs opacity-70">私聊发送：<code>/绑定 {{ bindCode.code }}</code>（有效期至 {{ bindCode.expires_at }}）</div>
        </div>

        <p v-if="qqMessage" class="text-sm text-info">{{ qqMessage }}</p>

        <div class="flex gap-2 justify-center mt-1">
          <button
            v-if="!qqBinding || qqBinding.status !== 'approved'"
            @click="handleGenerateBindCode"
            :disabled="qqLoading"
            class="btn btn-neutral btn-sm"
          >
            {{ bindCode ? '重新生成绑定码' : '生成绑定码' }}
          </button>
          <button
            v-if="qqBinding"
            @click="handleUnbindQQ"
            :disabled="qqLoading"
            class="btn btn-outline btn-error btn-sm"
          >
            解除绑定
          </button>
        </div>
      </div>
    </div>

    <div id="privacy" class="card w-full max-w-120 bg-base-100/95 backdrop-blur-xs border border-base-content/25 shadow-md">
      <div class="card-body gap-3">
        <h3 class="text-lg font-bold">隐私设置</h3>
        <p class="text-xs opacity-70">
          控制其他用户查看你的个人主页时，是否允许查看具体关注了谁或有哪些粉丝（关注与粉丝数量始终展示）。
        </p>

        <label class="label cursor-pointer justify-between bg-base-200/80 border border-base-content/20 px-3 py-2.5 rounded-lg">
          <span class="text-sm font-medium">允许他人查看我的关注列表</span>
          <input
            v-model="showFollowing"
            type="checkbox"
            class="toggle toggle-neutral toggle-sm"
            :disabled="privacyLoading"
            @change="handlePrivacyChange"
          />
        </label>

        <label class="label cursor-pointer justify-between bg-base-200/80 border border-base-content/20 px-3 py-2.5 rounded-lg">
          <span class="text-sm font-medium">允许他人查看我的粉丝列表</span>
          <input
            v-model="showFollowers"
            type="checkbox"
            class="toggle toggle-neutral toggle-sm"
            :disabled="privacyLoading"
            @change="handlePrivacyChange"
          />
        </label>

        <p v-if="privacyMessage" class="text-sm text-info">{{ privacyMessage }}</p>
      </div>
    </div>
  </div>
</template>

<style scoped>

</style>
