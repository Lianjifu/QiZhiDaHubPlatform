/** 登录页：左右分栏结构、品牌接入与文案。 */
import { describe, expect, it, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import ElementPlus from 'element-plus'
import LoginView from '@/views/login/LoginView.vue'

const fetchPublicBrand = vi.fn()

vi.mock('@/api/public', () => ({
  fetchPublicBrand: (...args: unknown[]) => fetchPublicBrand(...args),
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
  it('左侧是品牌面板，右侧是登录表单', async () => {
    fetchPublicBrand.mockResolvedValue(null)
    const wrapper = mountLogin()
    await flushPromises()

    // 左侧品牌面板：标题与三条能力点
    expect(wrapper.find('.login-visual').exists()).toBe(true)
    expect(wrapper.text()).toContain('AI 网关控制面')
    expect(wrapper.text()).toContain('模型接入与统一路由')
    expect(wrapper.text()).toContain('流量配额与成本出账')
    expect(wrapper.text()).toContain('安全合规与变更审计')

    // 右侧登录表单
    expect(wrapper.find('.login-card').exists()).toBe(true)
    expect(wrapper.findAll('input').length).toBe(2)
    expect(wrapper.text()).toContain('默认账号 admin / Admin@123456')
  })

  it('品牌接口失败时回落默认品牌，不影响登录页渲染', async () => {
    fetchPublicBrand.mockResolvedValue(null)
    const wrapper = mountLogin()
    await flushPromises()

    expect(wrapper.find('.login-visual-logo, .visual-logo').exists()).toBe(true)
    // 没有 Logo 图时用文字方块
    expect(wrapper.find('.visual-logo-img').exists()).toBe(false)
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
    const wrapper = mountLogin()
    await flushPromises()

    expect(wrapper.find('.visual-logo-img').exists()).toBe(true)
    expect(wrapper.find('.visual-logo-img').attributes('src')).toBe('/brand/logo.svg')
  })
})
