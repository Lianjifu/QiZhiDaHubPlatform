/**
 * 界面偏好：主题、侧边栏折叠、菜单分组折叠、移动端抽屉。
 *
 * 偏好都落在 localStorage，刷新后保持；主题在挂载前先应用到 <html>，避免首屏闪白。
 */
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

const THEME_KEY = 'dahub_theme'
const SIDEBAR_KEY = 'dahub_sidebar_collapsed'
const GROUPS_KEY = 'dahub_nav_groups'

export type ThemeMode = 'light' | 'dark'

function read(key: string): string | null {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}

function write(key: string, value: string): void {
  try {
    localStorage.setItem(key, value)
  } catch {
    // 隐私模式下写入会失败，忽略即可
  }
}

function readGroups(): Record<string, boolean> {
  const raw = read(GROUPS_KEY)
  if (!raw) return {}
  try {
    const parsed = JSON.parse(raw) as unknown
    if (parsed && typeof parsed === 'object') return parsed as Record<string, boolean>
  } catch {
    // 存档损坏时按未折叠处理
  }
  return {}
}

/** 挂载前把存档里的主题写到 <html>，避免首屏先亮后暗。 */
export function initTheme(): void {
  if (typeof document === 'undefined') return
  const dark = read(THEME_KEY) === 'dark'
  document.documentElement.classList.toggle('dark', dark)
  document.documentElement.style.colorScheme = dark ? 'dark' : 'light'
}

export const useAppStore = defineStore('app', () => {
  const theme = ref<ThemeMode>(read(THEME_KEY) === 'dark' ? 'dark' : 'light')
  const collapsed = ref(read(SIDEBAR_KEY) === '1')
  /** 分组 path → 是否折叠 */
  const collapsedGroups = ref<Record<string, boolean>>(readGroups())
  const mobileDrawerOpen = ref(false)

  const isDark = computed(() => theme.value === 'dark')

  /** 把主题写到 <html>，Element Plus 的暗色变量依赖这个类名。 */
  function applyTheme(): void {
    if (typeof document === 'undefined') return
    document.documentElement.classList.toggle('dark', theme.value === 'dark')
    document.documentElement.style.colorScheme = theme.value
  }

  function setTheme(next: ThemeMode): void {
    theme.value = next
    write(THEME_KEY, next)
    applyTheme()
  }

  function toggleTheme(): void {
    setTheme(theme.value === 'dark' ? 'light' : 'dark')
  }

  function toggleSidebar(): void {
    collapsed.value = !collapsed.value
    write(SIDEBAR_KEY, collapsed.value ? '1' : '0')
  }

  function isGroupCollapsed(path: string): boolean {
    return collapsedGroups.value[path] === true
  }

  function toggleGroup(path: string): void {
    collapsedGroups.value = { ...collapsedGroups.value, [path]: !isGroupCollapsed(path) }
    write(GROUPS_KEY, JSON.stringify(collapsedGroups.value))
  }

  function openMobileDrawer(): void {
    mobileDrawerOpen.value = true
  }

  function closeMobileDrawer(): void {
    mobileDrawerOpen.value = false
  }

  return {
    theme,
    isDark,
    collapsed,
    collapsedGroups,
    mobileDrawerOpen,
    setTheme,
    toggleTheme,
    toggleSidebar,
    isGroupCollapsed,
    toggleGroup,
    openMobileDrawer,
    closeMobileDrawer,
  }
})
