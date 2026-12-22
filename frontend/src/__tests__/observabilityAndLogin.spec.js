import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { mount } from '@vue/test-utils'
import { useRouter } from 'vue-router'
import api from '@/js/http/api.js'
import { useUserStore } from '@/stores/user.js'
import ObservabilityPanel from '@/views/knowledge/components/ObservabilityPanel.vue'
import LoginIndex from '@/views/user/account/LoginIndex.vue'

const pushMock = vi.fn()
const replaceMock = vi.fn()

vi.mock('vue-router', () => ({
  useRouter: () => ({ push: pushMock, replace: replaceMock }),
  useRoute: () => ({ query: { redirect: '/character/detail/5/' } }),
  RouterLink: { template: '<a><slot /></a>' },
}))

describe('Observability baseline panel and login flow', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    pushMock.mockReset()
    replaceMock.mockReset()
    vi.restoreAllMocks()
  })

  it('renders RAG quantitative baseline rows and restricts admin trace table', async () => {
    const evalReport = {
      dataset_size: 54,
      modes: {
        vector: { hit_at_3: 0.444, pos_hits: '16/36', mrr_at_3: 0.431, rejection_acc: 0.611, neg_rejected: '11/18', overall_acc: 0.500, retrieval_avg_latency_ms: 63.65 },
        bm25: { hit_at_3: 0.944, pos_hits: '34/36', mrr_at_3: 0.870, rejection_acc: 0.833, neg_rejected: '15/18', overall_acc: 0.907, retrieval_avg_latency_ms: 5.65 },
        hybrid: { hit_at_3: 1.000, pos_hits: '36/36', mrr_at_3: 0.940, rejection_acc: 0.778, neg_rejected: '14/18', overall_acc: 0.926, retrieval_avg_latency_ms: 53.79 },
      },
    }

    const userWrapper = mount(ObservabilityPanel, {
      props: { isAdmin: false, evalReport },
    })
    expect(userWrapper.text()).toContain('混合检索（BM25 + 向量 + RRF）')
    expect(userWrapper.text()).toContain('100.0%')
    expect(userWrapper.text()).toContain('77.8%')
    expect(userWrapper.text()).toContain('仅管理员可见')
    expect(userWrapper.text()).not.toContain('近期对话全链路 Trace 明细')

    const adminWrapper = mount(ObservabilityPanel, {
      props: { isAdmin: true, evalReport, recentTraces: [] },
    })
    expect(adminWrapper.text()).toContain('近期对话全链路 Trace 明细')
    await adminWrapper.findAll('button').find((b) => b.text() === '全站总览').trigger('click')
    expect(adminWrapper.emitted('change-scope')).toContainEqual(['all'])
  })

  it('logs in user, sets token, and navigates back to validated redirect path', async () => {
    const userStore = useUserStore()
    vi.spyOn(api, 'post').mockResolvedValueOnce({
      data: {
        result: 'success',
        access: 'login-jwt-123',
        user_id: 8,
        username: 'luorui',
        photo: '/media/u.png',
        profile: 'dev',
        backgrounds: { homepage: '' },
      },
    })

    const wrapper = mount(LoginIndex, {
      global: {
        stubs: {
          RouterLink: { template: '<a><slot /></a>' },
        },
      },
    })

    await wrapper.find('input[placeholder="用户名"]').setValue('luorui')
    await wrapper.find('input[placeholder="密码"]').setValue('StrongPass123!')
    await wrapper.find('form').trigger('submit.prevent')

    expect(userStore.accessToken).toBe('login-jwt-123')
    expect(userStore.username).toBe('luorui')
    expect(replaceMock).toHaveBeenCalledWith('/character/detail/5/')
    expect(useRouter).toBeDefined()
  })
})
