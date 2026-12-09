/** 会话状态：令牌、当前成员、权限点集合。 */
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { httpGet, httpPost, setTokens, clearTokens, getToken } from '@/api/client'

export interface CurrentMember {
  id: string
  username: string
  display_name: string | null
  email: string | null
  organization_id: string | null
  status: string
}

export interface MeResult {
  member: CurrentMember
  roles: string[]
  permissions: string[]
  is_super_admin: boolean
  organization: { id: string; name: string; code: string } | null
}

export const useAuthStore = defineStore('auth', () => {
  const member = ref<CurrentMember | null>(null)
  const roles = ref<string[]>([])
  const permissions = ref<string[]>([])
  const organization = ref<MeResult['organization']>(null)
  const isSuperAdmin = ref(false)

  const isLoggedIn = computed(() => Boolean(getToken()))
  const displayName = computed(
    () => member.value?.display_name || member.value?.username || '未登录',
  )

  function applyProfile(data: MeResult): void {
    member.value = data.member
    roles.value = data.roles ?? []
    permissions.value = data.permissions ?? []
    isSuperAdmin.value = Boolean(data.is_super_admin)
    organization.value = data.organization ?? null
  }

  /**
   * 登录。
   *
   * `persist` 为 false 时令牌只存 sessionStorage：关闭标签页即失效，
   * 对应登录页的「在本设备保持登录状态」。
   */
  async function login(
    username: string,
    password: string,
    persist = true,
  ): Promise<void> {
    const data = await httpPost<{ access_token: string; refresh_token: string }>(
      '/auth/login',
      { username, password },
    )
    setTokens(data.access_token, data.refresh_token, persist)
    await fetchProfile()
  }

  async function fetchProfile(): Promise<void> {
    const data = await httpGet<MeResult>('/auth/me')
    applyProfile(data)
  }

  async function logout(): Promise<void> {
    try {
      await httpPost('/auth/logout')
    } catch {
      // 登出失败不阻塞本地清理
    }
    reset()
  }

  function reset(): void {
    clearTokens()
    member.value = null
    roles.value = []
    permissions.value = []
    organization.value = null
    isSuperAdmin.value = false
  }

  return {
    member,
    roles,
    permissions,
    organization,
    isSuperAdmin,
    isLoggedIn,
    displayName,
    login,
    fetchProfile,
    logout,
    reset,
  }
})
