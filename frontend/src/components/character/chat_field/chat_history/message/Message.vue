<script setup>
import {computed, ref} from "vue";
import {useUserStore} from "@/stores/user.js";

const props = defineProps(['message', 'character'])
const emit = defineEmits(['retry'])

const user = useUserStore()
const expanded = ref(false)

const TOOL_LABELS = {
  search_knowledge_base: '知识库检索',
  search_web: '联网搜索',
  save_memory: '长期记忆确认',
  get_time: '时间查询',
}

const SCOPE_LABELS = {
  exclusive: '角色专属知识库',
  hybrid_global: '角色专属 + 全局知识库',
  global_only: '仅全局知识库',
}

const trace = computed(() => props.message?.trace || null)

const citations = computed(() => {
  if (!trace.value) return []
  const snippets = trace.value.kb_snippets || []
  if (snippets.length > 0) return snippets
  return (trace.value.kb_sources || []).map(label => ({
    source: label,
    section: '',
    version: null,
    excerpt: '',
  }))
})

const kbBadge = computed(() => {
  if (!trace.value) return ''
  const st = trace.value.kb_status
  if (st === 'hit') {
    const cnt = citations.value.length || (trace.value.kb_sources || []).length
    return cnt > 0 ? `命中 ${cnt} 片段` : '知识库命中'
  }
  if (st === 'no_match') return '检索未命中'
  if (st === 'partial') return '部分命中'
  if (st === 'error' || st === 'partial_error') return '检索异常'
  if ((trace.value.tool_calls || []).length > 0) {
    return trace.value.tool_calls.map(t => TOOL_LABELS[t] || t).join(' · ')
  }
  return '直接生成'
})

const memoryLabel = computed(() => {
  if (props.message?.memoryStatus) return props.message.memoryStatus
  if (trace.value?.interrupted) return '待确认写入记忆'
  return ''
})

const userAvatar = computed(() => user.photo || '/media/user/photos/default.png')
</script>

<template>
  <div v-if="message.content || message.statusText || trace">
    <div v-if="message.role === 'ai'" class="chat chat-start">
      <div class="chat-image avatar">
        <div class="w-10 rounded-full">
          <img :src="character.photo" alt="">
        </div>
      </div>
      <div class="flex max-w-[82%] flex-col gap-1.5">
        <div
          v-if="message.statusText && !trace"
          class="inline-flex w-fit items-center gap-1.5 rounded-xl border border-white/20 bg-black/55 px-2.5 py-1 text-xs text-white/90 backdrop-blur-xs"
        >
          <span class="loading loading-dots loading-xs"></span>
          <span>{{ message.statusText }}</span>
        </div>
        <div v-if="message.content" class="chat-bubble whitespace-pre-wrap break-all">{{ message.content }}</div>
        <div v-if="message.failed && message.retryText" class="flex items-center gap-2">
          <button
            type="button"
            class="btn btn-xs border border-error/40 bg-black/55 text-error hover:bg-black/75"
            @click="emit('retry', message.retryText)"
          >
            ↻ 重试
          </button>
        </div>

        <div
          v-if="trace"
          class="rounded-xl border border-white/15 bg-black/50 px-2.5 py-1.5 text-[11px] text-white/90 backdrop-blur-xs"
        >
          <button
            type="button"
            class="flex w-full items-center justify-between gap-2 text-left cursor-pointer"
            @click="expanded = !expanded"
          >
            <div class="flex flex-wrap items-center gap-1.5">
              <span class="rounded bg-white/15 px-1.5 py-0.5 font-medium">{{ kbBadge }}</span>
              <span v-if="memoryLabel" class="rounded bg-info/30 px-1.5 py-0.5 text-info-content">{{ memoryLabel }}</span>
              <span class="text-white/70">{{ trace.latency_ms }}ms</span>
              <span v-if="trace.first_text_ms != null" class="text-white/60">首字 {{ trace.first_text_ms }}ms</span>
            </div>
            <span class="shrink-0 text-white/75 hover:text-white">{{ expanded ? '收起 ▴' : '依据与耗时 ▾' }}</span>
          </button>

          <div v-if="expanded" class="mt-2 space-y-2 border-t border-white/15 pt-2 text-[11px] text-white/85">
            <div class="flex flex-wrap gap-x-3 gap-y-1 text-white/75">
              <span>工具：{{ (trace.tool_calls || []).length ? trace.tool_calls.map(t => TOOL_LABELS[t] || t).join('、') : '无' }}</span>
              <span v-if="trace.kb_scope">范围：{{ SCOPE_LABELS[trace.kb_scope] || trace.kb_scope }}</span>
              <span>总耗时：{{ trace.latency_ms }}ms</span>
              <span v-if="trace.first_text_ms != null">首字：{{ trace.first_text_ms }}ms</span>
              <span v-if="trace.first_audio_ms != null">首音频：{{ trace.first_audio_ms }}ms</span>
              <span v-if="trace.total_tokens">Token：{{ trace.total_tokens }}</span>
              <span v-if="memoryLabel">记忆：{{ memoryLabel }}</span>
            </div>

            <div v-if="citations.length" class="space-y-1.5">
              <div class="font-medium text-white/90">命中文档与引用依据：</div>
              <div
                v-for="(item, idx) in citations"
                :key="idx"
                class="rounded-lg border border-white/10 bg-black/35 p-2"
              >
                <div class="flex flex-wrap items-center gap-1.5 font-medium text-white">
                  <span>{{ item.source || '知识文档' }}</span>
                  <span v-if="item.section" class="text-white/75">· {{ item.section }}</span>
                  <span v-if="item.version != null" class="rounded bg-white/15 px-1 text-[10px]">v{{ item.version }}</span>
                </div>
                <p v-if="item.excerpt" class="mt-1 line-clamp-4 whitespace-pre-wrap text-[11px] leading-relaxed text-white/75">
                  {{ item.excerpt }}
                </p>
              </div>
            </div>
            <div v-else-if="(trace.style_examples || []).length" class="space-y-1.5">
              <div class="font-medium text-white/90">已融入角色风格示例（未单独触发问答引用）：</div>
              <div
                v-for="(item, idx) in trace.style_examples"
                :key="'style-' + idx"
                class="rounded-lg border border-white/10 bg-black/35 p-2"
              >
                <div class="flex flex-wrap items-center gap-1.5 font-medium text-white">
                  <span>{{ item.source || '角色专属档案' }}</span>
                  <span v-if="item.section" class="text-white/75">· {{ item.section }}</span>
                </div>
                <p v-if="item.excerpt" class="mt-1 line-clamp-3 whitespace-pre-wrap text-[11px] leading-relaxed text-white/75">
                  {{ item.excerpt }}
                </p>
              </div>
            </div>
            <div v-else class="text-white/65">本轮未引用知识库片段。</div>
          </div>
        </div>
      </div>
    </div>
    <div v-else class="chat chat-end">
      <div class="chat-image avatar">
        <div class="w-10 rounded-full">
          <img :src="userAvatar" alt="">
        </div>
      </div>
      <div class="chat-bubble chat-bubble-success whitespace-pre-wrap break-all">{{ message.content }}</div>
    </div>
  </div>
</template>

<style scoped>

</style>
