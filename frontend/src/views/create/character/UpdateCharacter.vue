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
import {useRoute, useRouter} from "vue-router";
import {useUserStore} from "@/stores/user.js";

const user = useUserStore()
const router = useRouter()
const route = useRoute()
const characterId = route.params.character_id
const character = ref(null)

const voices = ref([])
const curVoiceId = ref(null)

onMounted(async () => {
  try {
    const res = await api.get('/api/create/character/get_single/', {
      params: {
        character_id: characterId,
      }
    })
    const data = res.data
    if (data.result === 'success') {
      character.value = data.character
      curVoiceId.value = data.character.voice_id
    }
  } catch (err) {
    console.error(err)
  }

  try {
    const res = await api.get('/api/create/character/voice/get_list/', {})
    if (res.data.result === 'success') {
      voices.value = res.data.voices
    }
  } catch (err) {
    console.error(err)
  }
})

const photoRef = useTemplateRef('photo-ref')
const nameRef = useTemplateRef('name-ref')
const voiceRef = useTemplateRef('voice-ref')
const profileRef = useTemplateRef('profile-ref')
const personaPromptRef = useTemplateRef('persona-prompt-ref')
const backgroundImageRef = useTemplateRef('background-image-ref')
const knowledgeRef = useTemplateRef('knowledge-ref')
const personaSpecRef = useTemplateRef('persona-spec-ref')
const errorMessage = ref('')
const updating = ref(false)
const summarizingPrompt = ref(false)
const savingExamples = ref(false)
const examplesSavedMsg = ref('')

function resolveCharacterMeta() {
  return {
    name: nameRef.value?.myName || character.value?.name || '',
    profile: profileRef.value?.myProfile || character.value?.profile || '',
    personaPrompt: personaPromptRef.value?.myPersonaPrompt ?? character.value?.persona_prompt ?? '',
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
    const cleanName = (nameRef.value?.myName || character.value?.name || '角色').trim() || '角色'
    const ok = await knowledgeRef.value.uploadTextDocument(`${cleanName}_说话示例.md`, text)
    if (ok) {
      examplesSavedMsg.value = `已热入库「${cleanName}_说话示例.md」，聊天时自动参考其中说话风格`
    }
  } finally {
    savingExamples.value = false
  }
}

async function handleUpdate() {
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

    updating.value = true
    const cleanPrompt = (personaPromptRef.value?.myPersonaPrompt || '').trim()
    const formData = new FormData()
    formData.append('character_id', characterId)
    formData.append('name', name)
    formData.append('voice_id', voice)
    formData.append('profile', profile)
    formData.append('persona_prompt', cleanPrompt)
    formData.append('knowledge_scope', knowledgeRef.value?.myScope || character.value.knowledge_scope || 'hybrid_global')
    if (personaSpecRef.value) {
      formData.append('persona_spec', JSON.stringify(personaSpecRef.value.getSpecPayload()))
      const promptChanged = cleanPrompt !== (character.value?.persona_prompt || '').trim()
      if (
        promptChanged &&
        !personaSpecRef.value.isSpecModifiedFromBaseline?.() &&
        !personaSpecRef.value.wasPromptAlreadySynced?.(cleanPrompt)
      ) {
        formData.append('sync_spec_from_prompt', '1')
      }
    }

    if (photo !== character.value.photo) {
      formData.append('photo', base64ToFile(photo, 'photo.png'))
    }

    if (backgroundImage !== character.value.background_image) {
      formData.append('background_image', base64ToFile(backgroundImage, 'background_image.png'))
    }

    try {
      const res = await api.post('/api/create/character/update/', formData)
      const data = res.data
      if (data.result === 'success') {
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
      updating.value = false
    }
  }
}
</script>

<template>
  <div v-if="character" class="flex justify-center px-4 pb-12">
    <div class="card w-full max-w-120 bg-base-100/95 backdrop-blur-xs border border-base-content/25 shadow-md mt-8 sm:mt-14">
      <div class="card-body">
        <h3 class="text-lg font-bold my-4">更新角色</h3>
        <Photo ref="photo-ref" :photo="character.photo" />
        <Name ref="name-ref" :name="character.name" />
        <Voice ref="voice-ref" :voices="voices" :curVoiceId="curVoiceId" />
        <Profile ref="profile-ref" :profile="character.profile" />
        <PersonaPromptField
          ref="persona-prompt-ref"
          :personaPrompt="character.persona_prompt"
          :summarizing="summarizingPrompt"
          @summarize-prompt="handleSummarizePrompt"
        />
        <PersonaSpecField
          ref="persona-spec-ref"
          :curSpec="character.persona_spec"
          :resolveMeta="resolveCharacterMeta"
          :strictPreviewOnCreate="false"
          :submitting="updating"
          :savingExamples="savingExamples"
          :examplesSavedMsg="examplesSavedMsg"
          @apply-suggested-profile="applySuggestedProfile"
          @apply-suggested-prompt="applySuggestedPrompt"
          @save-kb-examples="handleSaveKbExamples"
          @generating-change="val => (summarizingPrompt = val)"
          @confirm-submit="handleUpdate"
        />
        <KnowledgeBinding
          ref="knowledge-ref"
          :characterId="character.id"
          :curScope="character.knowledge_scope"
        />
        <BackgroundImage ref="background-image-ref" :backgroundImage="character.background_image" />

        <p v-if="errorMessage" class="text-sm text-red-500">{{ errorMessage }}</p>

        <div class="flex justify-center">
          <button @click="handleUpdate" :disabled="updating" class="btn btn-neutral w-60 mt-2">
            {{ updating ? '更新中...' : '更新' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>

</style>
