/** 权限点判定。前端只用于界面收敛，后端始终是最终裁决者。 */

import { useAuthStore } from '@/stores/auth'

/** 当前用户是否拥有某个权限点；超管视为拥有全部权限。 */
export function hasPermission(code?: string | null): boolean {
  if (!code) return true
  const auth = useAuthStore()
  if (auth.isSuperAdmin) return true
  return auth.permissions.includes(code)
}

/** 是否拥有其中任意一个权限点。 */
export function hasAnyPermission(codes: (string | null | undefined)[]): boolean {
  return codes.some((code) => hasPermission(code))
}
