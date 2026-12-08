/** 界面偏好 store：主题、侧边栏折叠、菜单分组折叠、移动端抽屉。 */
import { beforeEach, describe, expect, it } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { useAppStore } from '@/stores/app'

describe('界面偏好', () => {
  beforeEach(() => {
    localStorage.clear()
    document.documentElement.classList.remove('dark')
    setActivePinia(createPinia())
  })

  it('默认浅色主题，切换后写到本地并落到 html 类名', () => {
    const app = useAppStore()
    expect(app.theme).toBe('light')

    app.toggleTheme()
    expect(app.theme).toBe('dark')
    expect(localStorage.getItem('dahub_theme')).toBe('dark')
    expect(document.documentElement.classList.contains('dark')).toBe(true)

    app.toggleTheme()
    expect(app.theme).toBe('light')
    expect(document.documentElement.classList.contains('dark')).toBe(false)
  })

  it('菜单分组折叠状态按分组路径持久化', () => {
    const app = useAppStore()
    expect(app.isGroupCollapsed('/catalog')).toBe(false)

    app.toggleGroup('/catalog')
    expect(app.isGroupCollapsed('/catalog')).toBe(true)
    expect(app.isGroupCollapsed('/routing')).toBe(false)
    expect(localStorage.getItem('dahub_nav_groups')).toContain('/catalog')

    // 新实例读到同一份存档
    setActivePinia(createPinia())
    const reloaded = useAppStore()
    expect(reloaded.isGroupCollapsed('/catalog')).toBe(true)
  })

  it('侧边栏折叠状态持久化', () => {
    const app = useAppStore()
    app.toggleSidebar()
    expect(app.collapsed).toBe(true)
    expect(localStorage.getItem('dahub_sidebar_collapsed')).toBe('1')

    setActivePinia(createPinia())
    expect(useAppStore().collapsed).toBe(true)
  })

  it('移动端抽屉可开可关', () => {
    const app = useAppStore()
    expect(app.mobileDrawerOpen).toBe(false)
    app.openMobileDrawer()
    expect(app.mobileDrawerOpen).toBe(true)
    app.closeMobileDrawer()
    expect(app.mobileDrawerOpen).toBe(false)
  })
})
