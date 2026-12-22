import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import axios from 'axios'
import { fetchEventSource } from '@microsoft/fetch-event-source'
import api, { refreshAccessToken } from '@/js/http/api.js'
import streamApi from '@/js/http/streamApi.js'
import { useDemoStore } from '@/stores/demo.js'
import { useUserStore } from '@/stores/user.js'

vi.mock('@microsoft/fetch-event-source', () => ({
  fetchEventSource: vi.fn(),
}))

describe('Auth stores, axios 401 single-flight refresh, and streamApi retry', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    sessionStorage.clear()
    vi.restoreAllMocks()
    fetchEventSource.mockReset()
  })

  it('clears guest demo session when authenticated access token is set', () => {
    const userStore = useUserStore()
    const demoStore = useDemoStore()

    demoStore.setDemoSession({
      guest_session_id: 'guest-1',
      guest_token: 'guest-jwt',
      max_turns: 5,
      friend: { id: 42 },
      remaining_turns: 3,
    })
    expect(demoStore.guestToken).toBe('guest-jwt')
    expect(demoStore.remainingTurnsByFriend[42]).toBe(3)

    userStore.setAccessToken('user-jwt')
    expect(userStore.isLogin()).toBe(true)
    expect(demoStore.guestToken).toBe('')
    expect(demoStore.guestSessionId).toBe('')
    expect(demoStore.remainingTurnsByFriend).toEqual({})
  })

  it('deduplicates concurrent 401 refreshes in api interceptor and retries with updated token', async () => {
    const userStore = useUserStore()
    userStore.setAccessToken('expired-jwt')

    const refreshSpy = vi.spyOn(axios, 'post').mockResolvedValueOnce({
      data: { result: 'success', access: 'fresh-jwt' },
    })

    const seenAuthHeaders = []
    api.defaults.adapter = async (config) => {
      if (config.url === '/api/user/account/get_user_info/') {
        return { data: { result: 'success', user_id: 7, username: 'alice' }, status: 200, statusText: 'OK', headers: {}, config }
      }
      const auth = config.headers?.Authorization || config.headers?.authorization || ''
      seenAuthHeaders.push(`${config.url}:${auth}`)
      if (auth === 'Bearer expired-jwt') {
        const err = new Error('Unauthorized')
        err.response = { status: 401, data: { detail: 'expired' } }
        err.config = config
        throw err
      }
      return { data: { ok: true, url: config.url }, status: 200, statusText: 'OK', headers: {}, config }
    }

    const [resA, resB] = await Promise.all([
      api.get('/api/friend/list/'),
      api.get('/api/knowledge/documents/'),
    ])

    expect(refreshSpy).toHaveBeenCalledTimes(1)
    expect(userStore.accessToken).toBe('fresh-jwt')
    expect(resA.data.ok).toBe(true)
    expect(resB.data.ok).toBe(true)
    expect(seenAuthHeaders).toContain('/api/friend/list/:Bearer fresh-jwt')
    expect(seenAuthHeaders).toContain('/api/knowledge/documents/:Bearer fresh-jwt')
  })

  it('logs out and skips recursive refresh if refresh_token endpoint itself returns 401', async () => {
    const userStore = useUserStore()
    userStore.setAccessToken('expired-jwt')

    const err401 = Object.assign(new Error('Refresh expired'), {
      response: { status: 401 },
    })
    const refreshSpy = vi.spyOn(axios, 'post').mockRejectedValueOnce(err401)

    await expect(refreshAccessToken()).rejects.toThrow('Refresh expired')
    expect(refreshSpy).toHaveBeenCalledTimes(1)
    expect(userStore.accessToken).toBe('')
    expect(userStore.isLogin()).toBe(false)
  })

  it('refreshes expired token and reads fresh store token on streamApi 401 retry', async () => {
    const userStore = useUserStore()
    userStore.setAccessToken('stale-sse-token')

    const refreshSpy = vi.spyOn(axios, 'post').mockResolvedValueOnce({
      data: { result: 'success', access: 'fresh-sse-token' },
    })
    api.defaults.adapter = async (config) => ({
      data: { result: 'success', user_id: 9, username: 'bob' },
      status: 200,
      statusText: 'OK',
      headers: {},
      config,
    })

    const capturedHeaders = []
    fetchEventSource
      .mockImplementationOnce(async (_url, opts) => {
        capturedHeaders.push(opts.headers.Authorization)
        try {
          await opts.onopen({ status: 401, ok: false, headers: new Headers() })
        } catch (err) {
          opts.onerror(err)
        }
      })
      .mockImplementationOnce(async (_url, opts) => {
        capturedHeaders.push(opts.headers.Authorization)
        await opts.onopen({
          status: 200,
          ok: true,
          headers: new Headers({ 'content-type': 'text/event-stream' }),
        })
        opts.onmessage({ data: JSON.stringify({ content: '嗨，伙伴' }) })
        opts.onmessage({ data: '[DONE]' })
      })

    const chunks = []
    let done = false
    await streamApi('/api/friend/message/chat/', {
      body: { friend_id: 1, message: '在吗' },
      onmessage(data, isDone) {
        if (isDone) {
          done = true
        } else if (data?.content) {
          chunks.push(data.content)
        }
      },
    })

    expect(refreshSpy).toHaveBeenCalledTimes(1)
    expect(capturedHeaders).toEqual(['Bearer stale-sse-token', 'Bearer fresh-sse-token'])
    expect(chunks).toEqual(['嗨，伙伴'])
    expect(done).toBe(true)
  })

  it('does not attempt token refresh on 401 for guest demo token', async () => {
    const demoStore = useDemoStore()
    demoStore.setDemoSession({ guest_session_id: 'g-2', guest_token: 'guest-only' })
    const refreshSpy = vi.spyOn(axios, 'post')

    fetchEventSource.mockImplementationOnce(async (_url, opts) => {
      try {
        await opts.onopen({
          status: 401,
          ok: false,
          headers: new Headers(),
          json: async () => ({ detail: '游客额度已用完' }),
        })
      } catch (err) {
        opts.onerror(err)
      }
    })

    await expect(
      streamApi('/api/friend/message/chat/', {
        body: { friend_id: 2, message: 'hello' },
      }),
    ).rejects.toThrow('游客额度已用完')
    expect(refreshSpy).not.toHaveBeenCalled()
  })
})
