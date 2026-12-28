<script setup>
import SendIcon from "@/components/character/icons/SendIcon.vue";
import MicIcon from "@/components/character/icons/MicIcon.vue";
import {onUnmounted, ref, useTemplateRef, watch} from "vue";
import streamApi from "@/js/http/streamApi.js";
import api from "@/js/http/api.js";
import Microphone from "@/components/character/chat_field/input_field/Microphone.vue";

import {useDemoStore} from "@/stores/demo.js";
import {generateUuid} from "@/js/utils/uuid.js";

const props = defineProps(['friendId', 'demoPrompts', 'hasHistory', 'muted'])
const emit = defineEmits([
  'pushBackMessage',
  'addToLastMessage',
  'setLastMessageStatus',
  'setLastMessageTrace',
  'setLastMessageMemory',
  'setLastMessageError',
])
const demoStore = useDemoStore()
const inputRef = useTemplateRef('input-ref')
const confirmRef = useTemplateRef('confirm-ref')
const message = ref('')
const pendingFact = ref('')
const deciding = ref(false)
const showMic = ref(false)
const isStreaming = ref(false)
let processId = 0
let activeRequest = null

function cancelActiveRequest() {
  const request = activeRequest
  activeRequest = null
  if (!request) return
  request.controller.abort()
  // 请求ID限定本次生成，迟到的取消不会误停新回复。
  api.post('/api/friend/message/chat/cancel/', {
    friend_id: request.friendId, request_id: request.id,
  }).catch(error => console.warn('取消请求未送达:', error.message))
}

// ───────────────────────────────────────────────────────────────────
// TTS 音频播放：后端流回来的是 base64 的 PCM 片段，要排队播放，
// 不能每片新建一个 AudioContext（会有缝隙和延迟）。
// ───────────────────────────────────────────────────────────────────
let audioCtx = null
let nextPlayTime = 0
let activeSources = []
let audioFrameCount = 0
const SAMPLE_RATE = 24000  // DeepSeek / CosyVoice 都按 24kHz、16 位、单声道输出

const initAudioStream = () => {
  stopAudio()
  if (props.muted) return
  audioCtx = new (window.AudioContext || window.webkitAudioContext)()
  nextPlayTime = 0
  activeSources = []
  audioFrameCount = 0
  audioCtx.resume()
      .then(() => console.log('[audio] AudioContext ready, state =', audioCtx.state))
      .catch(e => console.warn('[audio] resume 失败:', e))
}

const stopAudio = () => {
  activeSources.forEach(src => {
    try {
      src.stop()
    } catch (e) {
      // 已经停过的 source 再 stop 会抛，忽略
    }
  })
  activeSources = []
  nextPlayTime = 0

  if (audioCtx) {
    audioCtx.close().catch(() => {})
    audioCtx = null
  }
}

watch(() => props.muted, (muted) => {
  if (muted) stopAudio()
})

const handleAudioChunk = (base64Data) => {  // base64 的 PCM 片段 → 排队播放
  if (props.muted) return
  if (!audioCtx) {
    console.warn('[audio] audioCtx 为空，丢弃这一帧')
    return
  }
  // ★ 浏览器策略：AudioContext 处于 suspended 时，start() 出来的声音会被静音丢弃 ★
  //   resume() 是异步的，可能还没完成就已经开始播了，所以每帧都检查一次
  if (audioCtx.state === 'suspended') {
    audioCtx.resume().catch(() => {})
  }
  try {
    const binary = atob(base64Data)
    const bytes = new Uint8Array(binary.length)
    for (let i = 0; i < binary.length; i++) {
      bytes[i] = binary.charCodeAt(i)
    }
    const sampleCount = Math.floor(bytes.length / 2)
    if (sampleCount === 0) return

    const buffer = audioCtx.createBuffer(1, sampleCount, SAMPLE_RATE)
    const channel = buffer.getChannelData(0)
    const view = new DataView(bytes.buffer)
    for (let i = 0; i < sampleCount; i++) {
      channel[i] = view.getInt16(i * 2, true) / 32768
    }

    const source = audioCtx.createBufferSource()
    source.buffer = buffer
    source.connect(audioCtx.destination)
    const startAt = Math.max(audioCtx.currentTime, nextPlayTime)
    source.start(startAt)
    nextPlayTime = startAt + buffer.duration

    activeSources.push(source)
    source.onended = () => {
      activeSources = activeSources.filter(s => s !== source)
    }

    audioFrameCount++
    if (audioFrameCount <= 3 || audioFrameCount % 20 === 0) {
      console.log(`[audio] frame #${audioFrameCount} samples=${sampleCount} ctx=${audioCtx.state}`)
    }
  } catch (e) {
    console.error("Audio Decode Error:", e)
  }
}

onUnmounted(() => {
  ++processId
  cancelActiveRequest()
  stopAudio()
})

// ───────────────────────────────────────────────────────────────────
// 确认门
// ───────────────────────────────────────────────────────────────────
function openConfirm(payload) {
  const fact = payload?.fact || ''
  if (!fact) return
  pendingFact.value = fact
  confirmRef.value.showModal()
}

async function handleDecision(approve) {
  if (deciding.value) return
  deciding.value = true
  confirmRef.value.close()

  try {
    const res = await api.post('/api/friend/message/chat/resume/', {
      friend_id: props.friendId,
      approve,
    })
    emit('setLastMessageMemory', approve ? '已确认写入长期记忆' : '已跳过记忆写入')
    if (res.data.result === 'success' && res.data.content) {
      emit('addToLastMessage', res.data.content)
    }
  } catch (err) {
    console.error(err)
    emit('addToLastMessage', '（确认失败，请稍后重试）')
  } finally {
    deciding.value = false
    pendingFact.value = ''
  }
}

// ───────────────────────────────────────────────────────────────────
// 发消息（文字 / 语音共用）
// ───────────────────────────────────────────────────────────────────
function focus() {
  inputRef.value.focus()
}

async function handleSend(event, audio_msg) {
  let content
  if (audio_msg) {
    content = audio_msg.trim()
  } else {
    content = message.value.trim()
  }
  if (!content) return

  cancelActiveRequest()
  const request = {id: generateUuid(), controller: new AbortController(), friendId: props.friendId}
  activeRequest = request
  isStreaming.value = true
  initAudioStream()

  // ★ 打断旧回复 ★
  //   每次发消息都 ++processId，旧的那条流在 onmessage 里发现 curId 对不上就丢弃，
  //   它迟到的文字和音频都不会再画到界面上。
  const curId = ++processId
  message.value = ''

  emit('pushBackMessage', {role: 'user', content: content, id: generateUuid()})
  emit('pushBackMessage', {
    role: 'ai',
    content: '',
    statusText: '正在规划回复…',
    trace: null,
    memoryStatus: '',
    id: generateUuid(),
  })

  try {
    await streamApi('/api/friend/message/chat/', {
      signal: request.controller.signal,
      body: {
        friend_id: props.friendId,
        message: content,
        request_id: request.id,
        tts_enabled: !props.muted,
      },
      onmessage(data, isDone) {
        if (curId !== processId) return
        if (isDone) {
          emit('setLastMessageStatus', '')
          return
        }

        // 调试用：把收到的帧结构打出来，确认 audio 字段到底有没有
        if (audioFrameCount < 3 && data && typeof data === 'object') {
          console.log('[sse] 帧字段:', Object.keys(data).join(','))
        }

        if (data && data.status) {
          emit('setLastMessageStatus', data.label || '')
          return
        }

        if (data && data.event === 'trace') {
          emit('setLastMessageTrace', data.trace)
          if (typeof data.trace?.remaining_turns === 'number') {
            demoStore.setRemainingTurns(props.friendId, data.trace.remaining_turns)
          }
          return
        }

        // ★ 确认门事件：不是正文，不能追加到消息里 ★
        if (data && data.event === 'interrupt') {
          emit('setLastMessageMemory', '待确认写入长期记忆')
          openConfirm(data.payload)
          return
        }

        if (data && data.content) {
          emit('setLastMessageStatus', '')
          emit('addToLastMessage', data.content)
        }
        if (data && data.audio) {
          handleAudioChunk(data.audio)
        }
        if (data && data.error) {
          emit('setLastMessageStatus', '')
          emit('addToLastMessage', `（${data.error}）`)
          emit('setLastMessageError', { message: data.error, retryText: content })
        }
      },
      onerror(err) {
        if (request.controller.signal.aborted) return
        console.error(err)
      },
    })
  } catch (err) {
    if (!request.controller.signal.aborted) {
      console.error(err)
      const errMsg = err?.message ? `（${err.message}）` : '（请求失败，请稍后重试）'
      emit('setLastMessageStatus', '')
      emit('addToLastMessage', errMsg)
      emit('setLastMessageError', { message: errMsg, retryText: content })
    }
  } finally {
    if (activeRequest === request) {
      activeRequest = null
      isStreaming.value = false
    }
  }
}

function sendPrompt(text) {
  if (!text) return
  handleSend(null, text)
}

function close() {
  ++processId
  isStreaming.value = false
  cancelActiveRequest()
  showMic.value = false
  stopAudio()
}

// 用户开口说话时打断播放；也是「停止接收/播放」的统一入口
function handleStop() {
  ++processId
  isStreaming.value = false
  cancelActiveRequest()
  emit('setLastMessageStatus', '')
  stopAudio()
}

defineExpose({
  focus,
  close,
  sendPrompt,
})
</script>

<template>
  <form v-if="!showMic" @submit.prevent="handleSend" class="relative flex h-11 w-full items-center">
    <input
        ref="input-ref"
        v-model="message"
        class="input bg-black/30 backdrop-blur-sm text-white text-base w-full h-full rounded-2xl"
        :class="isStreaming ? 'pr-24' : 'pr-20'"
        type="text"
        placeholder="文本输入..."
    >
    <button
      v-if="isStreaming"
      type="button"
      data-testid="stop-generation-btn"
      title="停止生成"
      class="btn btn-xs btn-error btn-outline absolute right-2 px-2 text-[11px]"
      @click="handleStop"
    >
      停止
    </button>
    <div v-else @click="handleSend" class="absolute right-2 w-8 h-8 flex justify-center items-center cursor-pointer">
      <SendIcon />
    </div>
    <div
      @click="showMic = true"
      class="absolute w-8 h-8 flex justify-center items-center cursor-pointer"
      :class="isStreaming ? 'right-14' : 'right-10'"
    >
      <MicIcon />
    </div>
  </form>

  <Microphone
      v-else
      @close="showMic = false"
      @send="handleSend"
      @stop="handleStop"
  />

  <!-- 确认门：模型提议记住某件事，等用户点头 -->
  <dialog ref="confirm-ref" class="modal">
    <div class="modal-box">
      <h3 class="text-lg font-bold">要记住这件事吗？</h3>
      <p class="py-4 text-sm break-all">{{ pendingFact }}</p>
      <p class="text-xs opacity-60">
        同意之后才会写进长期记忆；拒绝的话这次就不存。
      </p>
      <div class="modal-action">
        <button class="btn btn-sm" :disabled="deciding" @click="handleDecision(false)">不用</button>
        <button class="btn btn-sm btn-neutral" :disabled="deciding" @click="handleDecision(true)">记住</button>
      </div>
    </div>
  </dialog>
</template>

<style scoped>

</style>
