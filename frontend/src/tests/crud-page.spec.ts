import { beforeEach, describe, expect, it, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import ElementPlus from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import CrudPage from '@/components/CrudPage.vue'
import type { ResourceDef } from '@/resources/types'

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
  fields: [
    { name: 'name', label: '名称', required: true },
    { name: 'status', label: '状态', type: 'select', options: [{ label: '启用', value: 'active' }] },
  ],
}

/** 弹窗 teleport 到 body，组件内查询取不到 DOM，这里直接查文档。 */
function lastDialog(): HTMLElement {
  const dialogs = Array.from(document.querySelectorAll<HTMLElement>('.el-dialog'))
  const dialog = dialogs[dialogs.length - 1]
  if (!dialog) throw new Error('未找到弹窗')
  return dialog
}

/** 消息确认框（删除二次确认）。 */
function lastMessageBox(): HTMLElement {
  const boxes = Array.from(document.querySelectorAll<HTMLElement>('.el-message-box'))
  const box = boxes[boxes.length - 1]
  if (!box) throw new Error('未找到确认框')
  return box
}

/** 点击弹窗里的按钮。 */
function clickDialogButton(dialog: HTMLElement, text: string): void {
  const button = Array.from(dialog.querySelectorAll<HTMLButtonElement>('button')).find(
    (b) => b.textContent?.trim() === text,
  )
  if (!button) throw new Error(`未找到按钮「${text}」`)
  button.click()
}

/** 点击确认框里的按钮。 */
function clickMessageBoxButton(text: string): void {
  const box = lastMessageBox()
  const button = Array.from(box.querySelectorAll<HTMLButtonElement>('button')).find(
    (b) => b.textContent?.trim() === text,
  )
  if (!button) throw new Error(`未找到确认框按钮「${text}」`)
  button.click()
}

function mountPage(resource: ResourceDef = def) {
  const pinia = createPinia()
  setActivePinia(pinia)
  const auth = useAuthStore()
  auth.permissions = ['demo:read', 'demo:write']
  return mount(CrudPage, {
    props: { def: resource },
    global: { plugins: [ElementPlus, pinia] },
  })
}

describe('CrudPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    fetchList.mockResolvedValue({
      items: [
        { id: '1', name: '第一条', status: 'active' },
        { id: '2', name: '第二条', status: 'inactive' },
      ],
      total: 2,
      page: 1,
      page_size: 20,
    })
  })

  it('挂载后按分页参数拉取列表', async () => {
    const wrapper = mountPage()
    await flushPromises()
    expect(fetchList).toHaveBeenCalledTimes(1)
    expect(fetchList).toHaveBeenCalledWith('/demo/items', {
      page: 1,
      page_size: 20,
      keyword: undefined,
      sort: undefined,
    })
    expect(wrapper.text()).toContain('第一条')
    expect(wrapper.text()).toContain('第二条')
  })

  it('搜索时回到第一页并带上关键字', async () => {
    const wrapper = mountPage()
    await flushPromises()
    const input = wrapper.find('input')
    await input.setValue('关键词')
    await wrapper.findAll('button').find((b) => b.text() === '搜索')!.trigger('click')
    await flushPromises()
    expect(fetchList).toHaveBeenLastCalledWith('/demo/items', {
      page: 1,
      page_size: 20,
      keyword: '关键词',
      sort: undefined,
    })
  })

  it('点击编辑打开表单并带出行数据', async () => {
    const wrapper = mountPage()
    await flushPromises()
    await wrapper.findAll('button').find((b) => b.text() === '编辑')!.trigger('click')
    await flushPromises()
    const dialog = lastDialog()
    const values = Array.from(dialog.querySelectorAll<HTMLInputElement>('input'))
    expect(values.some((v) => v.value === '第一条')).toBe(true)
  })

  it('保存编辑时调用更新接口', async () => {
    updateOne.mockResolvedValue({ id: '1' })
    const wrapper = mountPage()
    await flushPromises()
    await wrapper.findAll('button').find((b) => b.text() === '编辑')!.trigger('click')
    await flushPromises()
    clickDialogButton(lastDialog(), '确定')
    await flushPromises()
    expect(updateOne).toHaveBeenCalled()
    expect(updateOne.mock.calls[0][0]).toBe('/demo/items')
    expect(updateOne.mock.calls[0][1]).toBe('1')
  })

  it('行内自定义操作能拿到当前行的数据', async () => {
    // 回归：表格列插槽里的 v-for 会让按钮闭包拿到定义阶段的空行，行数据取不到
    const seen: Array<Record<string, unknown>> = []
    const withAction: ResourceDef = {
      ...def,
      rowActions: [
        {
          label: '自定义操作',
          type: 'primary',
          handler: (ctx) => {
            seen.push(ctx.row)
          },
        },
      ],
    }
    const wrapper = mountPage(withAction)
    await flushPromises()
    const buttons = wrapper.findAll('button').filter((b) => b.text() === '自定义操作')
    expect(buttons.length).toBeGreaterThan(0)
    await buttons[0].trigger('click')
    await flushPromises()
    expect(seen.length).toBeGreaterThan(0)
    expect(seen[0].id).toBe('1')
    expect(seen[0].name).toBe('第一条')
  })


  it('删除前二次确认，确认后才调删除接口', async () => {
    deleteOne.mockResolvedValue({ id: '1' })
    const wrapper = mountPage()
    await flushPromises()
    await wrapper.findAll('button').find((b) => b.text() === '删除')!.trigger('click')
    await flushPromises()

    // 确认框出现，且此时还没调删除接口
    expect(lastMessageBox().textContent).toContain('确认删除')
    expect(deleteOne).not.toHaveBeenCalled()

    clickMessageBoxButton('删除')
    await flushPromises()
    expect(deleteOne).toHaveBeenCalledWith('/demo/items', '1')
    // 删除成功后重新拉列表
    expect(fetchList).toHaveBeenCalledTimes(2)
  })

  it('取消二次确认时不调删除接口', async () => {
    const wrapper = mountPage()
    await flushPromises()
    await wrapper.findAll('button').find((b) => b.text() === '删除')!.trigger('click')
    await flushPromises()
    clickMessageBoxButton('取消')
    await flushPromises()
    expect(deleteOne).not.toHaveBeenCalled()
  })

  it('删除接口报错时保留列表数据且不提示成功', async () => {
    deleteOne.mockRejectedValue(new Error('删除失败'))
    const wrapper = mountPage()
    await flushPromises()
    await wrapper.findAll('button').find((b) => b.text() === '删除')!.trigger('click')
    await flushPromises()
    clickMessageBoxButton('删除')
    await flushPromises()
    expect(deleteOne).toHaveBeenCalled()
    // 报错时不刷新列表，行还在
    expect(fetchList).toHaveBeenCalledTimes(1)
    expect(wrapper.text()).toContain('第一条')
  })

  it('新建接口报错时表单弹窗不关闭', async () => {
    createOne.mockRejectedValue(new Error('创建失败'))
    const wrapper = mountPage()
    await flushPromises()
    await wrapper.findAll('button').find((b) => b.text() === '新建示例')!.trigger('click')
    await flushPromises()
    const dialog = lastDialog()
    const input = dialog.querySelector<HTMLInputElement>('input')!
    input.value = '新名称'
    input.dispatchEvent(new Event('input', { bubbles: true }))
    await flushPromises()
    clickDialogButton(dialog, '确定')
    await flushPromises()
    expect(createOne).toHaveBeenCalled()
    // 失败后弹窗仍在，列表也不刷新
    expect(document.querySelectorAll('.el-dialog').length).toBeGreaterThan(0)
    expect(fetchList).toHaveBeenCalledTimes(1)
  })

  it('新建时调用创建接口', async () => {
    createOne.mockResolvedValue({ id: '9' })
    const wrapper = mountPage()
    await flushPromises()
    await wrapper.findAll('button').find((b) => b.text() === '新建示例')!.trigger('click')
    await flushPromises()
    const dialog = lastDialog()
    const input = dialog.querySelector<HTMLInputElement>('input')!
    input.value = '新名称'
    input.dispatchEvent(new Event('input', { bubbles: true }))
    await flushPromises()
    clickDialogButton(dialog, '确定')
    await flushPromises()
    expect(createOne).toHaveBeenCalledWith('/demo/items', expect.objectContaining({ name: '新名称' }))
  })
})
