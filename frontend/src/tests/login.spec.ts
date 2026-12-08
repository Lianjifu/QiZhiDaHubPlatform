/** 登录页：左右分栏结构与文案。 */
import { describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import ElementPlus from 'element-plus'
import LoginView from '@/views/login/LoginView.vue'

vi.mock('vue-router', () => ({
  useRoute: () => ({ query: {} }),
  useRouter: () => ({ replace: vi.fn() }),
}))

describe('登录页', () => {
  it('左侧是品牌面板，右侧是登录表单', () => {
    setActivePinia(createPinia())
    const wrapper = mount(LoginView, { global: { plugins: [ElementPlus] } })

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
})
