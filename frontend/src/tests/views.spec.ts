/** 真实页面与资源配置的集成测试：页面能渲染列表、能提交表单。 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import ElementPlus from 'element-plus'
import ProvidersView from '@/views/catalog/ProvidersView.vue'
import { providersResource } from '@/resources/catalog'
import { useAuthStore } from '@/stores/auth'

const fetchList = vi.fn()
const createOne = vi.fn()
const updateOne = vi.fn()
const deleteOne = vi.fn()

vi.mock('@/api/resources', () => ({
  fetchList: (...args: unknown[]) => fetchList(...args),
  createOne: (...args: unknown[]) => createOne(...args),
  updateOne: (...args: unknown[]) => updateOne(...args),
  deleteOne: (...args: unknown[]) => deleteOne(...args),
}))

/**
 * 弹窗 teleport 到 body，组件内查询取不到 DOM，这里直接查文档。
 */
function lastDialog(): HTMLElement {
  const dialogs = Array.from(document.querySelectorAll<HTMLElement>('.el-dialog'))
  const dialog = dialogs[dialogs.length - 1]
  if (!dialog) throw new Error('未找到弹窗')
  return dialog
}

/** 按 placeholder 定位输入框并填值，避免依赖字段顺序。 */
async function fillByPlaceholder(
  dialog: HTMLElement,
  keyword: string,
  value: string,
): Promise<void> {
  const input = Array.from(dialog.querySelectorAll<HTMLInputElement>('input')).find((el) =>
    (el.placeholder ?? '').includes(keyword),
  )
  if (!input) throw new Error(`未找到 placeholder 含「${keyword}」的输入框`)
  input.value = value
  input.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

/** 点击弹窗里的按钮。 */
function clickDialogButton(dialog: HTMLElement, text: string): void {
  const button = Array.from(dialog.querySelectorAll<HTMLButtonElement>('button')).find(
    (b) => b.textContent?.trim() === text,
  )
  if (!button) throw new Error(`未找到按钮「${text}」`)
  button.click()
}

describe('厂商页面', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
    const auth = useAuthStore()
    auth.permissions = ['catalog:provider:read', 'catalog:provider:write']
    fetchList.mockResolvedValue({
      items: [
        {
          id: 'p1',
          code: 'openai',
          name: 'OpenAI',
          provider_type: 'openai',
          protocol: 'openai-compatible',
          base_url: 'https://api.openai.com/v1',
          status: 'active',
        },
      ],
      total: 1,
      page: 1,
      page_size: 20,
    })
  })

  it('资源描述符指向正确的接口与权限点', () => {
    expect(providersResource.path).toBe('/catalog/providers')
    expect(providersResource.permission).toEqual({
      read: 'catalog:provider:read',
      write: 'catalog:provider:write',
    })
    expect(providersResource.fields?.some((f) => f.name === 'base_url' && f.required)).toBe(true)
  })

  it('页面渲染厂商列表', async () => {
    const wrapper = mount(ProvidersView, { global: { plugins: [ElementPlus] } })
    await flushPromises()
    expect(fetchList).toHaveBeenCalledWith('/catalog/providers', expect.anything())
    expect(wrapper.text()).toContain('OpenAI')
    expect(wrapper.text()).toContain('https://api.openai.com/v1')
  })

  it('新建表单提交到厂商接口', async () => {
    createOne.mockResolvedValue({ id: 'p2' })
    const wrapper = mount(ProvidersView, { global: { plugins: [ElementPlus] } })
    await flushPromises()
    await wrapper.findAll('button').find((b) => b.text() === '新建模型厂商')!.trigger('click')
    await flushPromises()

    const dialog = lastDialog()
    await fillByPlaceholder(dialog, '厂商编码', 'anthropic')
    await fillByPlaceholder(dialog, '厂商名称', 'Anthropic')
    await fillByPlaceholder(dialog, '厂商类型', 'anthropic')
    await fillByPlaceholder(dialog, 'api.openai.com', 'https://api.anthropic.com')
    clickDialogButton(dialog, '确定')
    await flushPromises()

    expect(createOne).toHaveBeenCalledWith(
      '/catalog/providers',
      expect.objectContaining({
        code: 'anthropic',
        name: 'Anthropic',
        base_url: 'https://api.anthropic.com',
      }),
    )
  })

  it('必填字段缺失时不提交', async () => {
    const wrapper = mount(ProvidersView, { global: { plugins: [ElementPlus] } })
    await flushPromises()
    await wrapper.findAll('button').find((b) => b.text() === '新建模型厂商')!.trigger('click')
    await flushPromises()
    clickDialogButton(lastDialog(), '确定')
    await flushPromises()
    expect(createOne).not.toHaveBeenCalled()
  })
})
