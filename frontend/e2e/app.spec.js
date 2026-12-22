import { expect, test } from '@playwright/test'

test.describe('AIFriends 真实浏览器端到端（E2E）全链路验证', () => {
  test('访客首页免登录试玩 SSE 流式对话与请求打断覆盖', async ({ page }) => {
    const cancelRequests = []
    page.on('request', (req) => {
      if (req.url().includes('/api/friend/message/chat/cancel/')) {
        cancelRequests.push(req.postDataJSON())
      }
    })

    await page.goto('/')
    await expect(page.getByText('星汐')).toBeVisible()

    // 打开官方试玩角色卡片，进入聊天弹窗
    await page.getByText('星汐').first().click()
    const input = page.locator('input[placeholder="文本输入..."]')
    await expect(input).toBeVisible()

    // 1. 正常游客 SSE 对话
    await input.fill('在吗，聊聊')
    await input.press('Enter')
    await expect(page.getByText('你好呀，我是星汐，随时陪你聊天。')).toBeVisible({ timeout: 15_000 })
    await expect(page.getByText('试玩 剩 4 轮')).toBeVisible({ timeout: 15_000 })

    // 2. 慢速流式进行中立刻重发第二条，触发真实 cancel 接口并拦截旧流尾巴
    await input.fill('慢速流式请等待')
    await input.press('Enter')
    await expect(page.getByText('慢速第一段……')).toBeVisible({ timeout: 15_000 })

    await input.fill('第二句快速覆盖')
    await input.press('Enter')
    await expect(page.getByText('新回复已稳妥覆盖旧流。')).toBeVisible({ timeout: 15_000 })
    await expect.poll(() => cancelRequests.length).toBeGreaterThanOrEqual(1)
    await page.waitForTimeout(800)
    await expect(page.getByText('不应出现的迟到尾巴')).toHaveCount(0)
  })

  test('已登录用户长期记忆人工确认门（interrupt → 确认写入）', async ({ page }) => {
    await page.goto('/user/account/login/')
    await page.getByPlaceholder('用户名').fill('e2e_tester')
    await page.getByPlaceholder('密码').fill('StrongPass!2026')
    await page.getByRole('button', { name: '登录' }).click()
    await expect(page).toHaveURL('/')

    await page.getByText('星汐').first().click()
    const input = page.locator('input[placeholder="文本输入..."]')
    await expect(input).toBeVisible()

    await input.fill('记住我对海鲜严重过敏')
    await input.press('Enter')

    // 确认门弹窗真正弹出并显示待确认事实
    await expect(page.getByText('要记住这件事吗？')).toBeVisible({ timeout: 15_000 })
    await expect(page.getByText('用户对海鲜严重过敏')).toBeVisible()

    // 点击记住并等待恢复完成 + 写入记忆成功
    await page.getByRole('button', { name: '记住' }).click()
    await expect(page.getByText('好啦，记忆步骤已确认完成。')).toBeVisible({ timeout: 15_000 })

    // 打开记忆管理弹窗，校验事实已真实落入后端 SQLite
    await page.getByRole('button', { name: '记忆', exact: true }).click()
    await expect(page.getByText('长期记忆与对话摘要管理')).toBeVisible()
    await expect(page.getByText('用户对海鲜严重过敏')).toBeVisible()
  })

  test('过期 Access Token 触发真实 SSE 401 单飞无感刷新及音色下拉切换', async ({ page }) => {
    const refreshCalls = []
    page.on('response', (res) => {
      if (res.url().includes('/api/user/account/refresh_token/')) {
        refreshCalls.push(res.status())
      }
    })

    await page.goto('/user/account/login/')
    await page.getByPlaceholder('用户名').fill('e2e_tester')
    await page.getByPlaceholder('密码').fill('StrongPass!2026')
    await page.getByRole('button', { name: '登录' }).click()
    await expect(page).toHaveURL('/')

    // 1. 通过前端路由进入创作页切换音色，保持 Pinia 内存会话而不刷新整页
    await page.getByRole('link', { name: '创作' }).first().click()
    const voiceSelect = page.locator('select').first()
    await expect(voiceSelect).toContainText('星汐标准音色')
    await expect(voiceSelect).toContainText('夜色定制音色')
    await voiceSelect.selectOption({ label: '夜色定制音色' })
    const selectedLabel = await voiceSelect.locator('option:checked').textContent()
    expect(selectedLabel?.trim()).toBe('夜色定制音色')

    // 2. 通过前端导航回到首页并等待 Access Token（E2E 设为 10 秒过期）自然失效，随后发起聊天验证真实 401 SSE 续期重放
    await page.getByRole('link', { name: '首页' }).first().click()
    await expect(page.getByText('星汐')).toBeVisible()
    await page.getByText('星汐').first().click()
    const input = page.locator('input[placeholder="文本输入..."]')
    await expect(input).toBeVisible()
    await page.waitForTimeout(10500)
    await input.fill('测试令牌续期')
    await input.press('Enter')

    await expect(page.getByText('过期 Token 已无感续期并返回回答。')).toBeVisible({ timeout: 15_000 })
    expect(refreshCalls.length).toBeGreaterThanOrEqual(1)
    expect(refreshCalls).toContain(200)
  })
})
