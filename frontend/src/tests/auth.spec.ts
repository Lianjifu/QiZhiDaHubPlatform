import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { useAuthStore } from '@/stores/auth'

const httpPost = vi.fn()
const httpGet = vi.fn()
const setTokens = vi.fn()
const clearTokens = vi.fn()

vi.mock('@/api/client', () => ({
  httpPost: (...args: unknown[]) => httpPost(...args),
  httpGet: (...args: unknown[]) => httpGet(...args),
  setTokens: (...args: unknown[]) => setTokens(...args),
  clearTokens: (...args: unknown[]) => clearTokens(...args),
  getToken: () => 'token-1',
}))

describe('auth store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.clearAllMocks()
  })

  it('登录成功后写入令牌并拉取成员信息', async () => {
    httpPost.mockResolvedValue({ access_token: 'a', refresh_token: 'r' })
    httpGet.mockResolvedValue({
      member: { id: 'm1', username: 'admin', display_name: '超管', status: 'active' },
      roles: ['platform_admin'],
      permissions: ['overview:read'],
      is_super_admin: true,
      organization: { id: 'o1', name: '示例组织', code: 'demo' },
    })

    const auth = useAuthStore()
    await auth.login('admin', 'Admin@123456')

    // 默认持久化：令牌写 localStorage
    expect(setTokens).toHaveBeenCalledWith('a', 'r', true)
    expect(auth.member?.username).toBe('admin')
    expect(auth.permissions).toEqual(['overview:read'])
    expect(auth.isSuperAdmin).toBe(true)
    expect(auth.displayName).toBe('超管')
  })

  it('不勾选保持登录时令牌按会话级存储', async () => {
    httpPost.mockResolvedValue({ access_token: 'a', refresh_token: 'r' })
    httpGet.mockResolvedValue({
      member: { id: 'm1', username: 'admin', display_name: '超管', status: 'active' },
      roles: [],
      permissions: [],
      is_super_admin: false,
      organization: null,
    })

    const auth = useAuthStore()
    await auth.login('admin', 'Admin@123456', false)

    expect(setTokens).toHaveBeenCalledWith('a', 'r', false)
  })

  it('登出时调用后端并清空会话', async () => {
    httpPost.mockResolvedValue({})
    const auth = useAuthStore()
    auth.member = {
      id: 'm1',
      username: 'admin',
      display_name: null,
      email: null,
      organization_id: 'o1',
      status: 'active',
    }
    auth.permissions = ['overview:read']

    await auth.logout()

    expect(httpPost).toHaveBeenCalledWith('/auth/logout')
    expect(clearTokens).toHaveBeenCalled()
    expect(auth.member).toBeNull()
    expect(auth.permissions).toEqual([])
  })

  it('登出接口失败时仍然清空本地会话', async () => {
    httpPost.mockRejectedValue(new Error('network'))
    const auth = useAuthStore()
    auth.permissions = ['overview:read']
    await auth.logout()
    expect(auth.permissions).toEqual([])
  })
})
