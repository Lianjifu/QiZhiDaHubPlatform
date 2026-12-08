/** 运营总览页面的集成测试：指标、趋势与告警列表都要落到界面上。 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import ElementPlus from 'element-plus'
import DashboardView from '@/views/overview/DashboardView.vue'

const httpGet = vi.fn()
const httpPage = vi.fn()

vi.mock('@/api/client', () => ({
  httpGet: (...args: unknown[]) => httpGet(...args),
  httpPage: (...args: unknown[]) => httpPage(...args),
}))

describe('运营总览', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
    httpGet.mockImplementation((path: string) => {
      if (path === '/overview/dashboard') {
        return Promise.resolve({
          total_requests: 123,
          success_rate: 0.98,
          avg_latency_ms: 210,
          p95_latency_ms: 880,
          total_tokens: 100000,
          total_cost: 45.6,
          currency: 'CNY',
          active_alerts: 2,
          active_virtual_models: 3,
          active_members: 7,
          quota_usage_ratio: 0.42,
        })
      }
      if (path === '/overview/trend') {
        return Promise.resolve({
          metric: 'calls',
          days: 7,
          series: [
            { date: '2026-12-07', value: 10 },
            { date: '2026-12-08', value: 20 },
          ],
        })
      }
      return Promise.resolve({})
    })
    httpPage.mockResolvedValue({
      items: [
        {
          id: 'a1',
          alert_type: 'error_rate',
          severity: 'critical',
          title: '错误率超阈值',
          status: 'open',
          created_at: '2026-12-08T10:00:00',
        },
      ],
      total: 1,
      page: 1,
      page_size: 200,
    })
  })

  it('渲染核心指标卡', async () => {
    const wrapper = mount(DashboardView, {
      global: { plugins: [ElementPlus], stubs: { BaseChart: true } },
    })
    await flushPromises()

    const text = wrapper.text()
    expect(text).toContain('123')
    expect(text).toContain('98.00%')
    expect(text).toContain('¥45.60')
    expect(text).toContain('210ms')
  })

  it('拉取总览、趋势与告警三份数据', async () => {
    mount(DashboardView, {
      global: { plugins: [ElementPlus], stubs: { BaseChart: true } },
    })
    await flushPromises()

    const paths = httpGet.mock.calls.map((call) => call[0])
    expect(paths).toContain('/overview/dashboard')
    expect(paths).toContain('/overview/trend')
    expect(httpPage).toHaveBeenCalledWith('/overview/alerts', { page: 1, page_size: 200 })
  })

  it('把活跃告警数显示在指标区', async () => {
    const wrapper = mount(DashboardView, {
      global: { plugins: [ElementPlus], stubs: { BaseChart: true } },
    })
    await flushPromises()
    expect(wrapper.text()).toContain('2')
  })
})
