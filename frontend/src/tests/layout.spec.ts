/** 控制台骨架：平台设置收进账号菜单，侧边栏不再展示该分组。 */
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import ElementPlus from 'element-plus'
import { createRouter, createMemoryHistory } from 'vue-router'
import DefaultLayout from '@/layouts/DefaultLayout.vue'
import { useAuthStore } from '@/stores/auth'

const httpGet = vi.fn()
const httpPost = vi.fn()

vi.mock('@/api/client', () => ({
  httpGet: (...args: unknown[]) => httpGet(...args),
  httpPost: (...args: unknown[]) => httpPost(...args),
}))

function mountLayout() {
  const pinia = createPinia()
  setActivePinia(pinia)
  const auth = useAuthStore()
  auth.member = {
    id: 'm1',
    username: 'admin',
    display_name: '平台超管',
    email: null,
    organization_id: 'o1',
    status: 'active',
  }
  auth.isSuperAdmin = true

  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/overview/dashboard', component: { template: '<div />' } },
      { path: '/system/brand', component: { template: '<div />' } },
      { path: '/system/channels', component: { template: '<div />' } },
      { path: '/system/alert-rules', component: { template: '<div />' } },
      { path: '/system/api-keys', component: { template: '<div />' } },
      { path: '/support/notifications', component: { template: '<div />' } },
      { path: '/:pathMatch(.*)*', component: { template: '<div />' } },
    ],
  })
  return mount(DefaultLayout, {
    global: { plugins: [ElementPlus, pinia, router] },
  })
}

/** 账号菜单浮层是 teleport 到 body 的，只能在文档里查。 */
function menuItems(selector: string): string[] {
  return Array.from(document.querySelectorAll<HTMLElement>(selector)).map((el) =>
    (el.textContent ?? '').trim(),
  )
}

describe('控制台骨架', () => {
  beforeAll(() => {
    window.matchMedia = vi.fn().mockImplementation((query: string) => ({
      matches: false,
      media: query,
      onchange: null,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
      addListener: vi.fn(),
      removeListener: vi.fn(),
      dispatchEvent: vi.fn(),
    }))
  })

  beforeEach(() => {
    vi.clearAllMocks()
    httpGet.mockResolvedValue({ data: [] })
    document.body.innerHTML = ''
  })

  it('侧边栏不再展示平台设置分组', async () => {
    const wrapper = mountLayout()
    await flushPromises()

    const groups = wrapper.findAll('.nav-group-title').map((el) => el.text())
    expect(groups).toContain('概览')
    expect(groups).not.toContain('平台设置')
  })

  it('账号菜单里能展开平台设置二级菜单并跳转', async () => {
    const wrapper = mountLayout()
    await flushPromises()

    // 打开账号菜单
    await wrapper.find('.user-trigger').trigger('click')
    await flushPromises()

    const parent = document.querySelector<HTMLElement>('.account-menu-parent')
    expect(parent?.textContent ?? '').toContain('平台设置')

    // 展开二级菜单
    parent?.click()
    await flushPromises()
    expect(menuItems('.account-submenu-item')).toEqual([
      '品牌与界面',
      '通知渠道',
      '告警规则',
      '开放平台密钥',
    ])

    // 点击子项跳转
    document.querySelector<HTMLElement>('.account-submenu-item')?.click()
    await flushPromises()
    expect(wrapper.vm.$route.path).toBe('/system/brand')
  })
})
