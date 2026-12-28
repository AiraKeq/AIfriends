import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import api from '@/js/http/api.js'
import streamApi from '@/js/http/streamApi.js'
import { useDemoStore } from '@/stores/demo.js'
import InputField from '@/components/character/chat_field/input_field/InputField.vue'
import Voice from '@/views/create/character/components/Voice.vue'

vi.mock('@/js/http/streamApi.js', () => ({
  default: vi.fn(),
}))

function installDialogPolyfill() {
  if (!HTMLDialogElement.prototype.showModal) {
    HTMLDialogElement.prototype.showModal = function () {
      this.setAttribute('open', '')
    }
  }
  if (!HTMLDialogElement.prototype.close) {
    HTMLDialogElement.prototype.close = function () {
      this.removeAttribute('open')
    }
  }
}

describe('Chat interaction: SSE events, memory confirmation gate, request cancellation, and voice switching', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    sessionStorage.clear()
    installDialogPolyfill()
    vi.restoreAllMocks()
    streamApi.mockReset()

    window.AudioContext = class {
      constructor() {
        this.state = 'running'
        this.currentTime = 0
      }
      resume() { return Promise.resolve() }
      close() { return Promise.resolve() }
    }
  })

  it('handles interrupt confirmation gate and posts resume decision', async () => {
    const demoStore = useDemoStore()
    demoStore.setDemoSession({ guest_session_id: 'g-1', guest_token: 'gt-1', max_turns: 5, friend: { id: 12 }, remaining_turns: 5 })

    streamApi.mockImplementationOnce(async (_url, opts) => {
      opts.onmessage({ status: 'thinking', label: '正在思考…' }, false)
      opts.onmessage({ event: 'trace', trace: { remaining_turns: 4 } }, false)
      opts.onmessage({ content: '我记在心里前先问问你。' }, false)
      opts.onmessage({ event: 'interrupt', payload: { fact: '用户对花生严重过敏' } }, false)
      opts.onmessage('', true)
    })

    const postSpy = vi.spyOn(api, 'post').mockResolvedValueOnce({
      data: { result: 'success', content: '好啦，已经记住啦。' },
    })

    const wrapper = mount(InputField, {
      props: { friendId: 12, demoPrompts: [], hasHistory: false },
    })

    await wrapper.find('input[type="text"]').setValue('记住我对花生过敏')
    await wrapper.find('form').trigger('submit.prevent')

    expect(demoStore.remainingTurnsByFriend[12]).toBe(4)
    expect(wrapper.text()).toContain('要记住这件事吗？')
    expect(wrapper.text()).toContain('用户对花生严重过敏')
    expect(wrapper.emitted('setLastMessageMemory')).toContainEqual(['待确认写入长期记忆'])

    const rememberBtn = wrapper.findAll('button').find((b) => b.text() === '记住')
    await rememberBtn.trigger('click')

    expect(postSpy).toHaveBeenCalledWith('/api/friend/message/chat/resume/', {
      friend_id: 12,
      approve: true,
    })
    expect(wrapper.emitted('setLastMessageMemory')).toContainEqual(['已确认写入长期记忆'])
    expect(wrapper.emitted('addToLastMessage')).toContainEqual(['好啦，已经记住啦。'])

    // 拒绝对话确认门时跳过写入
    streamApi.mockImplementationOnce(async (_url, opts) => {
      opts.onmessage({ event: 'interrupt', payload: { fact: '用户偶发吐槽' } }, false)
      opts.onmessage('', true)
    })
    const rejectPostSpy = vi.spyOn(api, 'post').mockResolvedValueOnce({
      data: { result: 'success', content: '好，那这条先不记。' },
    })
    await wrapper.find('input[type="text"]').setValue('刚才那句不算')
    await wrapper.find('form').trigger('submit.prevent')
    const skipBtn = wrapper.findAll('button').find((b) => b.text() === '不用')
    await skipBtn.trigger('click')
    expect(rejectPostSpy).toHaveBeenCalledWith('/api/friend/message/chat/resume/', {
      friend_id: 12,
      approve: false,
    })
    expect(wrapper.emitted('setLastMessageMemory')).toContainEqual(['已跳过记忆写入'])
  })

  it('cancels previous request cleanly and drops stale SSE frames when superseded', async () => {
    const firstStreamCallbacks = []
    let resolveFirstStream
    streamApi
      .mockImplementationOnce((_url, opts) => {
        firstStreamCallbacks.push(opts)
        return new Promise((resolve) => {
          resolveFirstStream = resolve
        })
      })
      .mockImplementationOnce(async (_url, opts) => {
        opts.onmessage({ content: '第二条正常回复' }, false)
        opts.onmessage('', true)
      })

    const cancelSpy = vi.spyOn(api, 'post').mockResolvedValue({ data: { result: 'success' } })

    const wrapper = mount(InputField, {
      props: { friendId: 99, demoPrompts: [], hasHistory: false },
    })

    wrapper.vm.sendPrompt('第一句')
    expect(firstStreamCallbacks).toHaveLength(1)
    const firstSignal = firstStreamCallbacks[0].signal
    expect(firstSignal.aborted).toBe(false)

    wrapper.vm.sendPrompt('第二句')
    expect(firstSignal.aborted).toBe(true)
    expect(cancelSpy).toHaveBeenCalledWith(
      '/api/friend/message/chat/cancel/',
      expect.objectContaining({ friend_id: 99 }),
    )

    // 迟到的第一条流帧不得污染当前界面消息
    firstStreamCallbacks[0].onmessage({ content: '迟到的脏数据' }, false)
    resolveFirstStream()

    const appended = (wrapper.emitted('addToLastMessage') || []).flat()
    expect(appended).toContain('第二条正常回复')
    expect(appended).not.toContain('迟到的脏数据')
  })

  it('allows switching character voice and syncs external curVoiceId updates', async () => {
    const voices = [
      { id: 1, name: '星汐标准音色' },
      { id: 2, name: '大肥鱼复刻音色' },
      { id: 3, name: '夜色温润音色' },
    ]
    const wrapper = mount(Voice, {
      props: { voices, curVoiceId: 1 },
    })

    expect(wrapper.vm.myVoice).toBe(1)
    await wrapper.find('select').setValue('2')
    expect(Number(wrapper.vm.myVoice)).toBe(2)

    await wrapper.setProps({ curVoiceId: 3 })
    expect(wrapper.vm.myVoice).toBe(3)
  })

  it('shows stop button during streaming, respects muted prop, and emits retry metadata on error', async () => {
    let audioConstructed = 0
    window.AudioContext = class {
      constructor() {
        audioConstructed += 1
        this.state = 'running'
        this.currentTime = 0
      }
      resume() { return Promise.resolve() }
      close() { return Promise.resolve() }
    }

    let resolvePending
    streamApi.mockImplementationOnce((_url, _opts) => new Promise((resolve) => {
      resolvePending = resolve
    }))
    const cancelSpy = vi.spyOn(api, 'post').mockResolvedValue({ data: { result: 'success' } })

    const wrapper = mount(InputField, {
      props: { friendId: 55, demoPrompts: [], hasHistory: false, muted: true },
    })

    await wrapper.find('input[type="text"]').setValue('测试停止与静音')
    const submitPromise = wrapper.find('form').trigger('submit.prevent')
    await nextTick()

    expect(streamApi).toHaveBeenCalledWith(
      '/api/friend/message/chat/',
      expect.objectContaining({
        body: expect.objectContaining({ friend_id: 55, tts_enabled: false }),
      }),
    )
    expect(audioConstructed).toBe(0)
    const stopBtn = wrapper.find('[data-testid="stop-generation-btn"]')
    expect(stopBtn.exists()).toBe(true)

    await stopBtn.trigger('click')
    await nextTick()
    expect(cancelSpy).toHaveBeenCalledWith(
      '/api/friend/message/chat/cancel/',
      expect.objectContaining({ friend_id: 55 }),
    )
    expect(wrapper.find('[data-testid="stop-generation-btn"]').exists()).toBe(false)
    expect(wrapper.emitted('setLastMessageStatus')).toContainEqual([''])
    resolvePending()
    await submitPromise

    // 取消静音后发消息时向后端显式开启 tts_enabled
    await wrapper.setProps({ muted: false })
    streamApi.mockImplementationOnce(async (_url, opts) => {
      opts.onmessage({ content: '开启声音回复' }, false)
      opts.onmessage('', true)
    })
    await wrapper.find('input[type="text"]').setValue('恢复语音测试')
    await wrapper.find('form').trigger('submit.prevent')
    expect(streamApi).toHaveBeenLastCalledWith(
      '/api/friend/message/chat/',
      expect.objectContaining({
        body: expect.objectContaining({ friend_id: 55, tts_enabled: true }),
      }),
    )

    // 报错时发出带重试文本的错误事件
    streamApi.mockRejectedValueOnce(new Error('网络中断'))
    await wrapper.find('input[type="text"]').setValue('出错重发语句')
    await wrapper.find('form').trigger('submit.prevent')
    await nextTick()
    expect(wrapper.emitted('setLastMessageError')).toContainEqual([
      expect.objectContaining({ retryText: '出错重发语句' }),
    ])
  })
})
