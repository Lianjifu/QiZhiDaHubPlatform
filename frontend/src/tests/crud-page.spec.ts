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

function mountPage() {
  const pinia = createPinia()
  setActivePinia(pinia)
  const auth = useAuthStore()
  auth.permissions = ['demo:read', 'demo:write']
  return mount(CrudPage, {
    props: { def },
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
    const dialog = wrapper.findComponent({ name: 'ElDialog' })
    expect(dialog.exists()).toBe(true)
    const values = dialog.findAll('input')
    expect(values.some((v) => (v.element as HTMLInputElement).value === '第一条')).toBe(true)
  })

  it('保存编辑时调用更新接口', async () => {
    updateOne.mockResolvedValue({ id: '1' })
    const wrapper = mountPage()
    await flushPromises()
    await wrapper.findAll('button').find((b) => b.text() === '编辑')!.trigger('click')
    await flushPromises()
    const dialog = wrapper.findComponent({ name: 'ElDialog' })
    const confirm = dialog.findAll('button').find((b) => b.text() === '确定')
    await confirm!.trigger('click')
    await flushPromises()
    expect(updateOne).toHaveBeenCalled()
    expect(updateOne.mock.calls[0][0]).toBe('/demo/items')
    expect(updateOne.mock.calls[0][1]).toBe('1')
  })

  it('新建时调用创建接口', async () => {
    createOne.mockResolvedValue({ id: '9' })
    const wrapper = mountPage()
    await flushPromises()
    await wrapper.findAll('button').find((b) => b.text() === '新建示例')!.trigger('click')
    await flushPromises()
    const dialog = wrapper.findComponent({ name: 'ElDialog' })
    await dialog.find('input').setValue('新名称')
    await dialog.findAll('button').find((b) => b.text() === '确定')!.trigger('click')
    await flushPromises()
    expect(createOne).toHaveBeenCalledWith('/demo/items', expect.objectContaining({ name: '新名称' }))
  })
})
