/** 表头排序：排序参数交给后端，前端不自行排序。 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import ElementPlus from 'element-plus'
import CrudPage from '@/components/CrudPage.vue'
import type { ResourceDef } from '@/resources/types'

const fetchList = vi.fn()

vi.mock('@/api/resources', () => ({
  fetchList: (...args: unknown[]) => fetchList(...args),
  createOne: vi.fn(),
  updateOne: vi.fn(),
  deleteOne: vi.fn(),
}))

const def: ResourceDef = {
  key: 'demo',
  title: '示例',
  path: '/demo/items',
  permission: { read: 'demo:read', write: 'demo:write' },
  columns: [
    { prop: 'name', label: '名称' },
    { prop: 'status', label: '状态', sortable: false },
  ],
  fields: [{ name: 'name', label: '名称' }],
}

describe('表格排序', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
    fetchList.mockResolvedValue({ items: [], total: 0, page: 1, page_size: 20 })
  })

  it('排序时把字段与方向交给后端', async () => {
    const wrapper = mount(CrudPage, { props: { def }, global: { plugins: [ElementPlus] } })
    await flushPromises()
    expect(fetchList).toHaveBeenLastCalledWith('/demo/items', {
      page: 1,
      page_size: 20,
      keyword: undefined,
      sort: undefined,
    })

    const table = wrapper.findComponent({ name: 'ElTable' })
    table.vm.$emit('sort-change', { prop: 'name', order: 'ascending' })
    await flushPromises()
    expect(fetchList).toHaveBeenLastCalledWith(
      '/demo/items',
      expect.objectContaining({ sort: 'name:asc' }),
    )

    table.vm.$emit('sort-change', { prop: 'name', order: 'descending' })
    await flushPromises()

    expect(fetchList).toHaveBeenLastCalledWith('/demo/items', {
      page: 1,
      page_size: 20,
      keyword: undefined,
      sort: 'name:desc',
    })
  })
})
