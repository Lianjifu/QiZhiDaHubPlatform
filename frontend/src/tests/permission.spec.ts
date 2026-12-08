import { beforeEach, describe, expect, it } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { hasAnyPermission, hasPermission } from '@/utils/permission'
import { useAuthStore } from '@/stores/auth'

describe('permission', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })

  it('没有权限点时返回 true', () => {
    expect(hasPermission(undefined)).toBe(true)
    expect(hasPermission(null)).toBe(true)
  })

  it('按权限点集合判定', () => {
    const auth = useAuthStore()
    auth.permissions = ['overview:read']
    expect(hasPermission('overview:read')).toBe(true)
    expect(hasPermission('org:member:write')).toBe(false)
  })

  it('超管拥有全部权限', () => {
    const auth = useAuthStore()
    auth.permissions = []
    auth.isSuperAdmin = true
    expect(hasPermission('org:member:write')).toBe(true)
  })

  it('hasAnyPermission 命中任一即可', () => {
    const auth = useAuthStore()
    auth.permissions = ['overview:read']
    expect(hasAnyPermission(['org:member:write', 'overview:read'])).toBe(true)
    expect(hasAnyPermission(['org:member:write'])).toBe(false)
  })
})
