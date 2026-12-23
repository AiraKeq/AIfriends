<script setup>
import Photo from "@/views/create/character/components/Photo.vue";
import Name from "@/views/create/character/components/Name.vue";
import Profile from "@/views/create/character/components/Profile.vue";
import PersonaPromptField from "@/views/create/character/components/PersonaPromptField.vue";
import BackgroundImage from "@/views/create/character/components/BackgroundImage.vue";
import Voice from "@/views/create/character/components/Voice.vue";
import KnowledgeBinding from "@/views/create/character/components/KnowledgeBinding.vue";
import PersonaSpecField from "@/views/create/character/components/PersonaSpecField.vue";
import {onMounted, ref, useTemplateRef} from "vue";
import {base64ToFile} from "@/js/utils/base64_to_file.js";
import api from "@/js/http/api.js";
import {useRouter} from "vue-router";
import {useUserStore} from "@/stores/user.js";

const user = useUserStore()
const router = useRouter()

const photoRef = useTemplateRef('photo-ref')
const nameRef = useTemplateRef('name-ref')
const voiceRef = useTemplateRef('voice-ref')
const profileRef = useTemplateRef('profile-ref')
const personaPromptRef = useTemplateRef('persona-prompt-ref')
const backgroundImageRef = useTemplateRef('background-image-ref')
const knowledgeRef = useTemplateRef('knowledge-ref')
const personaSpecRef = useTemplateRef('persona-spec-ref')
const errorMessage = ref('')
const creating = ref(false)
const summarizingPrompt = ref(false)
const savingExamples = ref(false)
const examplesSavedMsg = ref('')

function resolveCharacterMeta() {
  return {
    name: nameRef.value?.myName || '',
    profile: profileRef.value?.myProfile || '',
    personaPrompt: personaPromptRef.value?.myPersonaPrompt || '',
  }
}

function applySuggestedProfile(text) {
  if (text && profileRef.value?.setProfile) {
    profileRef.value.setProfile(text)
  }
}

function applySuggestedPrompt(text) {
  if (text && personaPromptRef.value?.setPersonaPrompt) {
    personaPromptRef.value.setPersonaPrompt(text)
  }
}

async function handleSummarizePrompt() {
  if (personaSpecRef.value?.summarizePromptNow) {
    await personaSpecRef.value.summarizePromptNow()
  }
}

async function handleSaveKbExamples(text) {
  if (!text || !knowledgeRef.value?.uploadTextDocument) return
  savingExamples.value = true
  examplesSavedMsg.value = ''
  try {
    const cleanName = (nameRef.value?.myName || '角色').trim() || '角色'
    const ok = await knowledgeRef.value.uploadTextDocument(`${cleanName}_说话示例.md`, text)
    if (ok) {
      examplesSavedMsg.value = `已放入待入库列表（${cleanName}_说话示例.md），创建角色后自动存入知识库`
    }
  } finally {
    savingExamples.value = false
  }
}

const voices = ref([])
const curVoiceId = ref(null)

onMounted(async () => {
  try {
    const res = await api.get('/api/create/character/voice/get_list/', {})
    const data = res.data
    if (data.result === 'success') {
      voices.value = data.voices
      curVoiceId.value = data.voices[0]?.id ?? null
    }
  } catch (err) {
    console.error(err)
  }
})

async function handleCreate() {
  const photo = photoRef.value.myPhoto
  const name = nameRef.value.myName?.trim()
  const voice = voiceRef.value.myVoice
  const profile = profileRef.value.myProfile?.trim()
  const backgroundImage = backgroundImageRef.value.myBackgroundImage

  errorMessage.value = ''
  if (!photo) {
    errorMessage.value = '头像不能为空'
  } else if (!name) {
    errorMessage.value = '名字不能为空'
  } else if (!voice) {
    errorMessage.value = '音色不能为空'
  } else if (!profile) {
    errorMessage.value = '角色介绍不能为空'
  } else if (!backgroundImage) {
    errorMessage.value = '聊天背景不能为空'
  } else {
    if (personaSpecRef.value?.prepareForSubmit) {
      const canProceed = await personaSpecRef.value.prepareForSubmit()
      if (!canProceed) {
        return
      }
    }

    creating.value = true
    const formData = new FormData()
    formData.append('name', name)
    formData.append('voice_id', voice)
    formData.append('profile', profile)
    formData.append('persona_prompt', (personaPromptRef.value?.myPersonaPrompt || '').trim())
    formData.append('knowledge_scope', knowledgeRef.value?.myScope || 'hybrid_global')
    if (personaSpecRef.value) {
      formData.append('persona_spec', JSON.stringify(personaSpecRef.value.getSpecPayload()))
    }
    formData.append('photo', base64ToFile(photo, 'photo.png'))
    formData.append('background_image', base64ToFile(backgroundImage, 'background_image.png'))

    try {
      const res = await api.post('/api/create/character/create/', formData)
      const data = res.data
      if (data.result === 'success') {
        const pendingFiles = knowledgeRef.value?.pendingFiles || []
        for (const file of pendingFiles) {
          const docForm = new FormData()
          docForm.append('file', file)
          docForm.append('character_id', String(data.character_id))
          try {
            await api.post('/api/knowledge/documents/upload/', docForm)
          } catch (uploadErr) {
            console.error('角色创建后上传专属文档失败:', uploadErr)
          }
        }
        knowledgeRef.value?.resetPending()
        await router.push({
          name: 'user-space-index',
          params: {
            user_id: user.id,
          }
        })
      } else {
        errorMessage.value = data.result
      }
    } catch (err) {
      errorMessage.value = '请求失败，请稍后重试'
      console.error(err)
    } finally {
      creating.value = false
    }
  }
}
</script>

<template>
  <div class="flex justify-center px-4 pb-12">
    <div class="card w-full max-w-120 bg-base-100/95 backdrop-blur-xs border border-base-content/25 shadow-md mt-8 sm:mt-14">
      <div class="card-body">
        <h3 class="text-lg font-bold my-4">创建角色</h3>
        <Photo ref="photo-ref" />
        <Name ref="name-ref" />
        <Voice ref="voice-ref" :voices="voices" :curVoiceId="curVoiceId" />
        <Profile ref="profile-ref" />
        <PersonaPromptField
          ref="persona-prompt-ref"
          :summarizing="summarizingPrompt"
          @summarize-prompt="handleSummarizePrompt"
        />
        <PersonaSpecField
          ref="persona-spec-ref"
          :resolveMeta="resolveCharacterMeta"
          :strictPreviewOnCreate="true"
          :submitting="creating"
          :savingExamples="savingExamples"
          :examplesSavedMsg="examplesSavedMsg"
          @apply-suggested-profile="applySuggestedProfile"
          @apply-suggested-prompt="applySuggestedPrompt"
          @save-kb-examples="handleSaveKbExamples"
          @generating-change="val => (summarizingPrompt = val)"
          @confirm-submit="handleCreate"
        />
        <KnowledgeBinding ref="knowledge-ref" />
        <BackgroundImage ref="background-image-ref" />

        <p v-if="errorMessage" class="text-sm text-red-500">{{ errorMessage }}</p>

        <div class="flex justify-center">
          <button @click="handleCreate" :disabled="creating" class="btn btn-neutral w-60 mt-2">
            {{ creating ? '创建中...' : '创建' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>

</style>
