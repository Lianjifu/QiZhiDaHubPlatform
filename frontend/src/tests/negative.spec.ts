/**
 * 负向回归测试（会话层与页面层）：接口失败时不产生未捕获异常、不误报成功。
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import ElementPlus from 'element-plus'
import { ElMessage } from 'element-plus'
import { ApiError } from '@/api/client'
import { useAuthStore } from '@/stores/auth'
import CrudPage from '@/components/CrudPage.vue'
import type { ResourceDef } from '@/resources/types'

const httpPostMock = vi.fn()
const httpGetMock = vi.fn()
const setTokensMock = vi.fn()
const clearTokensMock = vi.fn()

vi.mock('@/api/client', async () => {
  const actual = await vi.importActual<typeof import('@/api/client')>('@/api/client')
  return {
    ...actual,
    httpPost: (...args: unknown[]) => httpPostMock(...args),
    httpGet: (...args: unknown[]) => httpGetMock(...args),
    setTokens: (...args: unknown[]) => setTokensMock(...args),
    clearTokens: (...args: unknown[]) => clearTokensMock(...args),
    getToken: () => 'token-1',
  }
})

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

const def: ResourceDef = {
  key: 'demo',
  title: '示例',
  path: '/demo/items',
  permission: { read: 'demo:read', write: 'demo:write' },
  columns: [
    { prop: 'name', label: '名称' },
    { prop: 'status', label: '状态', type: 'tag' },
  ],
  fields: [{ name: 'name', label: '名称', required: true }],
}

/** 弹窗 teleport 到 body，组件内查询取不到 DOM，这里直接查文档。 */
function lastDialog(): HTMLElement {
  const dialogs = Array.from(document.querySelectorAll<HTMLElement>('.el-dialog'))
  const dialog = dialogs[dialogs.length - 1]
  if (!dialog) throw new Error('未找到弹窗')
  return dialog
}

function lastMessageBox(): HTMLElement {
  const boxes = Array.from(document.querySelectorAll<HTMLElement>('.el-message-box'))
  const box = boxes[boxes.length - 1]
  if (!box) throw new Error('未找到确认框')
  return box
}

/** 点击弹窗里文本匹配的按钮。 */
function clickButton(dialog: HTMLElement, text: string): void {
  const button = Array.from(dialog.querySelectorAll<HTMLButtonElement>('button')).find(
    (b) => b.textContent?.trim() === text,
  )
  if (!button) throw new Error(`未找到按钮「${text}」`)
  button.click()
}

/** 填必填字段，否则表单校验不会放行提交。 */
function fillRequired(dialog: HTMLElement, value: string): void {
  const input = dialog.querySelector<HTMLInputElement>('input')
  if (!input) throw new Error('未找到输入框')
  input.value = value
  input.dispatchEvent(new Event('input', { bubbles: true }))
}

/** 挂载页面并收集 Vue 的未捕获异常。 */
function mountPage(): { wrapper: ReturnType<typeof mount>; errors: unknown[] } {
  const pinia = createPinia()
  setActivePinia(pinia)
  const auth = useAuthStore()
  auth.permissions = ['demo:read', 'demo:write']
  const errors: unknown[] = []
  const wrapper = mount(CrudPage, {
    props: { def },
    global: {
      plugins: [ElementPlus, pinia],
      config: { errorHandler: (err: unknown) => errors.push(err) },
    },
  })
  return { wrapper, errors }
}

describe('会话层负向', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
  })

  it('登录接口失败时抛出错误且不写入令牌', async () => {
    httpPostMock.mockRejectedValue(new ApiError(49001, '用户名或密码错误'))
    const auth = useAuthStore()

    await expect(auth.login('admin', 'bad-password')).rejects.toBeInstanceOf(ApiError)
    expect(setTokensMock).not.toHaveBeenCalled()
    expect(auth.member).toBeNull()
  })

  it('拉取成员信息失败时登录流程整体失败', async () => {
    httpPostMock.mockResolvedValue({ access_token: 'a', refresh_token: 'r' })
    httpGetMock.mockRejectedValue(new ApiError(500, '服务内部错误'))
    const auth = useAuthStore()

    await expect(auth.login('admin', 'Admin@123456')).rejects.toBeInstanceOf(ApiError)
    expect(auth.member).toBeNull()
  })
})

describe('页面层负向', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    fetchList.mockResolvedValue({ items: [], total: 0, page: 1, page_size: 20 })
  })

  it('列表接口失败时不产生未捕获异常', async () => {
    vi.spyOn(ElMessage, 'error').mockImplementation(() => ({}) as never)
    fetchList.mockRejectedValue(new ApiError(500, '服务内部错误'))

    const { wrapper, errors } = mountPage()
    await flushPromises()

    expect(errors, '列表加载失败不应抛出未捕获异常').toEqual([])
    expect(wrapper.text()).toContain('暂无')
  })

  it('列表接口返回空数据时不崩', async () => {
    fetchList.mockResolvedValue(null)

    const { wrapper, errors } = mountPage()
    await flushPromises()

    expect(errors).toEqual([])
    expect(wrapper.text()).toContain('暂无')
  })

  it('列表接口返回缺少 items 的对象时不崩', async () => {
    fetchList.mockResolvedValue({ total: 0 })

    const { wrapper, errors } = mountPage()
    await flushPromises()

    expect(errors).toEqual([])
    expect(wrapper.text()).toContain('暂无')
  })

  it('删除失败时不误报删除成功', async () => {
    const spy = vi.spyOn(ElMessage, 'success').mockImplementation(() => ({}) as never)
    fetchList.mockResolvedValue({
      items: [{ id: '1', name: '第一条', status: 'active' }],
      total: 1,
      page: 1,
      page_size: 20,
    })
    deleteOne.mockRejectedValue(new ApiError(409, '资源状态冲突'))

    const { wrapper } = mountPage()
    await flushPromises()

    await wrapper.findAll('button').find((b) => b.text() === '删除')!.trigger('click')
    await flushPromises()
    clickButton(lastMessageBox(), '删除')
    await flushPromises()

    expect(deleteOne).toHaveBeenCalled()
    expect(spy).not.toHaveBeenCalledWith('删除成功')
  })

  it('保存失败时不误报创建成功', async () => {
    const spy = vi.spyOn(ElMessage, 'success').mockImplementation(() => ({}) as never)
    createOne.mockRejectedValue(new ApiError(409, '数据已存在'))

    const { wrapper } = mountPage()
    await flushPromises()

    await wrapper.findAll('button').find((b) => b.text() === '新建示例')!.trigger('click')
    await flushPromises()
    const dialog = lastDialog()
    fillRequired(dialog, '新记录')
    await flushPromises()
    clickButton(dialog, '确定')
    await flushPromises()

    expect(createOne).toHaveBeenCalled()
    expect(spy).not.toHaveBeenCalledWith('创建成功')
  })
})
