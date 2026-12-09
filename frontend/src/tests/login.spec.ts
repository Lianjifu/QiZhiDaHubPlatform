/** 登录页：品牌叙事区、工作台表单区与品牌接入。 */
import { describe, expect, it, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import ElementPlus from 'element-plus'
import LoginView from '@/views/login/LoginView.vue'

const fetchPublicBrand = vi.fn()
const fetchDemoAccounts = vi.fn()

vi.mock('@/api/public', () => ({
  fetchPublicBrand: (...args: unknown[]) => fetchPublicBrand(...args),
  fetchDemoAccounts: (...args: unknown[]) => fetchDemoAccounts(...args),
}))

vi.mock('vue-router', () => ({
  useRoute: () => ({ query: {} }),
  useRouter: () => ({ replace: vi.fn() }),
}))

function mountLogin() {
  const pinia = createPinia()
  setActivePinia(pinia)
  return mount(LoginView, { global: { plugins: [ElementPlus, pinia] } })
}

describe('登录页', () => {
  it('左侧是品牌叙事区，右侧是工作台表单区', async () => {
    fetchPublicBrand.mockResolvedValue(null)
    fetchDemoAccounts.mockResolvedValue([])
    const wrapper = mountLogin()
    await flushPromises()

    expect(wrapper.find('.login-visual').exists()).toBe(true)
    expect(wrapper.find('.login-panel').exists()).toBe(true)

    // 品牌叙事：标识、主张、三条能力、指标
    expect(wrapper.text()).toContain('企智搭')
    expect(wrapper.text()).toContain('为模型接入而生的')
    expect(wrapper.text()).toContain('企业级 AI 网关控制面')
    expect(wrapper.text()).toContain('模型接入 · 统一路由')
    expect(wrapper.text()).toContain('流量配额 · 成本出账')
    expect(wrapper.text()).toContain('安全合规 · 变更审计')

    // 表单区：口令 + 登录
    expect(wrapper.text()).toContain('登录控制台')
    expect(wrapper.text()).toContain('在本设备保持登录')
    expect(wrapper.text()).toContain('忘记密码请联系管理员')
    const inputs = wrapper.findAll('input[type="text"], input[type="password"]')
    expect(inputs.length).toBe(2)
  })

  it('品牌接口失败时回落默认品牌，不影响登录页渲染', async () => {
    fetchPublicBrand.mockResolvedValue(null)
    fetchDemoAccounts.mockResolvedValue([])
    const wrapper = mountLogin()
    await flushPromises()

    // 没有 Logo 图时用品牌标识组件
    expect(wrapper.find('.brand-mark').exists()).toBe(true)
    expect(wrapper.find('.login-footer').exists()).toBe(true)
  })

  it('品牌主色覆盖到页面变量，页脚用品牌配置的文案', async () => {
    fetchPublicBrand.mockResolvedValue({
      logo_url: null,
      favicon_url: '/favicon.svg',
      primary_color: '#0ea5e9',
      login_bg_url: null,
      footer_text: '私有化部署',
    })
    fetchDemoAccounts.mockResolvedValue([])
    const wrapper = mountLogin()
    await flushPromises()

    const style = wrapper.find('.login-page').attributes('style') ?? ''
    expect(style).toContain('#0ea5e9')
    expect(wrapper.find('.login-footer-copy').text()).toContain('私有化部署')
  })

  it('配置了 Logo 就渲染图片', async () => {
    fetchPublicBrand.mockResolvedValue({
      logo_url: '/brand/logo.svg',
      favicon_url: null,
      primary_color: null,
      login_bg_url: null,
      footer_text: null,
    })
    fetchDemoAccounts.mockResolvedValue([])
    const wrapper = mountLogin()
    await flushPromises()

    expect(wrapper.find('.visual-logo-img img').exists()).toBe(true)
    expect(wrapper.find('.visual-logo-img img').attributes('src')).toBe('/brand/logo.svg')
  })

  it('演示账号来自接口，点击即填入账号与口令', async () => {
    fetchPublicBrand.mockResolvedValue(null)
    fetchDemoAccounts.mockResolvedValue([
      { username: 'admin', display_name: '平台超管', role_label: '平台超管' },
      { username: 'ops_lead', display_name: '运营负责人', role_label: '平台运营' },
    ])
    const wrapper = mountLogin()
    await flushPromises()

    const cards = wrapper.findAll('.login-demo-card')
    expect(cards.length).toBe(2)
    await cards[1].trigger('click')
    await flushPromises()

    const inputs = wrapper.findAll('input[type="text"], input[type="password"]')
    expect((inputs[0].element as HTMLInputElement).value).toBe('ops_lead')
    expect((inputs[1].element as HTMLInputElement).value).toBe('Admin@123456')
  })
})
