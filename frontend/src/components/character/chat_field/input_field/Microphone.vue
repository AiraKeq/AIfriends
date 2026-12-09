<script setup>
import KeyboardIcon from "@/components/character/icons/KeyboardIcon.vue";
import {onBeforeUnmount, onMounted, ref} from "vue";
import {MicVAD} from "@ricky0123/vad-web";
import api from "@/js/http/api.js";

const emit = defineEmits(['close', 'send', 'stop'])
const isSpeaking = ref(false)
const micError = ref('')

let vadInstance = null

/**
 * VAD 模型和 wasm 从哪加载。
 *
 * 开发时 Vite 直接服务 public/，路径是 /vad/；
 * 构建后产物在 Django 静态目录下，路径是 /static/frontend/vad/。
 * 两者不一样，必须分开写 —— 写错了浏览器会 404，麦克风永远初始化不了。
 */
const vadBaseUrl = import.meta.env.DEV
    ? `${window.location.origin}/vad/`
    : `${window.location.origin}/static/frontend/vad/`

const startRecording = async () => {
  const baseUrl = "https://localhost:5173/vad/";
  try {
    vadInstance = await MicVAD.new({
      baseAssetPath: vadBaseUrl,
      onSpeechStart: () => {
        isSpeaking.value = true
        // 用户一开口就打断正在播放的语音，否则会自己听自己说话
        emit('stop')
      },
      onSpeechEnd: (audio) => {
        isSpeaking.value = false
        const pcm16 = float32ToInt16(audio)
        sendToBackend(pcm16)
      },
      ortConfig: (ort) => {
        ort.env.wasm.wasmPaths = vadBaseUrl
        ort.env.logLevel = "error"
      },
      positiveSpeechThreshold: 0.8,
      negativeSpeechThreshold: 0.65,
      minSpeechFrames: 5,
      redemptionFrames: 5,
    })

    await vadInstance.start()
  } catch (e) {
    console.error("VAD 初始化失败:", e)
    micError.value = window.isSecureContext
      ? '麦克风初始化失败，请检查浏览器权限'
      : '浏览器麦克风需要 HTTPS 安全上下文，请改用文字输入'
  }
}

// 将 Float32 转 PCM 16-bit
const float32ToInt16 = (float32Array) => {
  const buffer = new Int16Array(float32Array.length)
  for (let i = 0; i < float32Array.length; i++) {
    const s = Math.max(-1, Math.min(1, float32Array[i]))
    buffer[i] = s < 0 ? s * 0x8000 : s * 0x7fff
  }
  return buffer.buffer
}

const sendToBackend = async (arrayBuffer) => {
  const blob = new Blob([arrayBuffer], {type: "audio/pcm"})
  const formData = new FormData()
  formData.append("audio", blob, 'voice.pcm')

  try {
    const res = await api.post('/api/friend/message/asr/asr/', formData)
    const data = res.data
    if (data.result === 'success') {
      micError.value = ''
      emit('send', null, data.text)
    } else if (data.result) {
      micError.value = data.result
    }
  } catch (err) {
    console.error(err)
    micError.value = err?.response?.data?.result || '语音识别暂不可用'
  }
}

onMounted(() => {
  startRecording()
})

onBeforeUnmount(() => {
  if (vadInstance) {
    vadInstance.destroy()
    vadInstance = null
  }
})
</script>

<template>
  <div class="relative flex h-11 w-full items-center rounded-2xl bg-black/30 backdrop-blur-sm">
    <div v-if="isSpeaking" class="flex items-center justify-center gap-1 h-6 flex-1">
      <div
        v-for="i in 32" :key="i"
        class="w-0.5 bg-blue-400 rounded-full animate-wave"
        :style="{ animationDelay: `${i * 0.1}s` }"
      ></div>
    </div>
    <div v-else class="w-full px-10 text-center text-xs sm:text-sm" :class="micError ? 'text-warning' : 'text-white/60'">
      {{ micError || '语音输入（请点击键盘图标切回文字）' }}
    </div>
    <div @click="emit('close')" class="absolute right-2 w-8 h-8 flex justify-center items-center cursor-pointer">
      <KeyboardIcon />
    </div>
  </div>
</template>

<style scoped>
.animate-wave {
  height: 4px;
  animation: wave-animation 0.6s ease-in-out infinite alternate;
}

@keyframes wave-animation {
  0% { height: 4px; opacity: 0.3; }
  100% { height: 20px; opacity: 1; }
}
</style>
