<script setup lang="ts">
/**
 * 控制台骨架。
 *
 * 对齐「数字伙伴平台」：60px 毛玻璃顶栏 + 可折叠侧边栏（200 / 72），
 * 账号入口在侧栏底部，顶栏右侧只留全局搜索与通知。
 */
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { MENU } from '@/router/menu'
import BrandLogo from '@/components/BrandLogo.vue'
import { hasPermission } from '@/utils/permission'
import { useAppStore } from '@/stores/app'
import { useAuthStore } from '@/stores/auth'
import { httpGet, httpPost } from '@/api/client'

const route = useRoute()
const router = useRouter()
const app = useAppStore()
const auth = useAuthStore()

const unread = ref(0)


/** 有权限的分组；hidden 的分组不在侧边栏展示，入口由账号菜单承载。 */
const permittedMenu = computed(() =>
  MENU.map((group) => ({
    ...group,
    children: (group.children ?? []).filter(
      (child) => !child.permission || hasPermission(child.permission),
    ),
  })).filter((group) => group.children.length > 0),
)

const visibleMenu = computed(() => permittedMenu.value.filter((group) => !group.hidden))

/** 平台设置：收进账号菜单，不占用侧边栏。 */
const platformSettings = computed(() =>
  permittedMenu.value.find((group) => group.path === '/system'),
)

/** 平台设置二级菜单的展开状态（点击父项可固定展开）。 */
const settingsOpen = ref(false)

/** 账号菜单浮层的开关。 */
const accountMenuVisible = ref(false)

function closeAccountMenu(): void {
  accountMenuVisible.value = false
  settingsOpen.value = false
}

function toggleThemeFromMenu(): void {
  closeAccountMenu()
  app.toggleTheme()
}

function openChangePasswordFromMenu(): void {
  closeAccountMenu()
  openChangePassword()
}

async function gotoSettings(path: string): Promise<void> {
  closeAccountMenu()
  await goto(path)
}

/** 窄屏（≤1023px）走抽屉式侧边栏。 */
const isMobile = ref(false)
let mediaQuery: MediaQueryList | null = null

function syncViewport(event?: MediaQueryListEvent): void {
  const matches = event ? event.matches : mediaQuery?.matches ?? false
  isMobile.value = matches
  if (!matches) app.closeMobileDrawer()
}

/** 菜单分组折叠：按分组 path 记忆。 */
function groupCollapsed(path: string): boolean {
  return app.isGroupCollapsed(path)
}

function toggleGroup(path: string): void {
  app.toggleGroup(path)
}

const accountMeta = computed(() => {
  const role = auth.roles[0] ?? '成员'
  return auth.organization?.name ?? role
})

/** ---------------------------------------------------------- 全局搜索 */
const searchOpen = ref(false)
const keyword = ref('')

const searchIndex = computed(() =>
  permittedMenu.value.flatMap((group) =>
    group.children.map((child) => ({
      title: child.title,
      group: group.title,
      path: child.path,
      icon: group.icon ?? 'Menu',
    })),
  ),
)

const searchHits = computed(() => {
  const text = keyword.value.trim().toLowerCase()
  if (!text) return searchIndex.value.slice(0, 8)
  return searchIndex.value
    .filter(
      (item) =>
        item.title.toLowerCase().includes(text) || item.group.toLowerCase().includes(text),
    )
    .slice(0, 8)
})

function openSearch(): void {
  searchOpen.value = true
}

function closeSearch(): void {
  searchOpen.value = false
  keyword.value = ''
}

async function goto(path: string): Promise<void> {
  closeSearch()
  await router.push(path)
}

function onSearchKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') closeSearch()
  if (event.key === 'Enter' && searchHits.value.length) void goto(searchHits.value[0].path)
}

/** ⌘K / Ctrl+K 唤起搜索。 */
function onGlobalKeydown(event: KeyboardEvent): void {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault()
    searchOpen.value ? closeSearch() : openSearch()
  }
}

onMounted(() => {
  window.addEventListener('keydown', onGlobalKeydown)
  mediaQuery = window.matchMedia('(max-width: 1023px)')
  syncViewport()
  mediaQuery.addEventListener('change', syncViewport)
  void loadUnread()
})

onUnmounted(() => {
  window.removeEventListener('keydown', onGlobalKeydown)
  mediaQuery?.removeEventListener('change', syncViewport)
})

async function loadUnread(): Promise<void> {
  if (!hasPermission('support:notification:read')) return
  try {
    const data = await httpGet<{ count: number }>('/support/notifications/unread-count')
    unread.value = data.count ?? 0
  } catch {
    unread.value = 0
  }
}

/** ---------------------------------------------------------- 账号 */
const pwdVisible = ref(false)
const pwdForm = reactive({ old_password: '', new_password: '', confirm: '' })
const pwdLoading = ref(false)

function openChangePassword(): void {
  pwdForm.old_password = ''
  pwdForm.new_password = ''
  pwdForm.confirm = ''
  pwdVisible.value = true
}

async function submitPassword(): Promise<void> {
  if (!pwdForm.old_password || !pwdForm.new_password) {
    ElMessage.warning('请填写原密码与新密码')
    return
  }
  if (pwdForm.new_password.length < 8) {
    ElMessage.warning('新密码长度至少 8 位')
    return
  }
  if (pwdForm.new_password !== pwdForm.confirm) {
    ElMessage.warning('两次输入的新密码不一致')
    return
  }
  pwdLoading.value = true
  try {
    await httpPost('/auth/change-password', {
      old_password: pwdForm.old_password,
      new_password: pwdForm.new_password,
    })
    ElMessage.success('密码已修改，请重新登录')
    pwdVisible.value = false
    await auth.logout()
    void router.push('/login')
  } catch {
    // 错误已由请求层提示
  } finally {
    pwdLoading.value = false
  }
}

async function handleLogout(): Promise<void> {
  closeAccountMenu()
  try {
    await ElMessageBox.confirm('确认退出登录吗？', '退出登录', {
      type: 'warning',
      confirmButtonText: '退出',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  await auth.logout()
  ElMessage.success('已退出登录')
  void router.push('/login')
}

function toggleSidebar(): void {
  if (isMobile.value) {
    app.mobileDrawerOpen ? app.closeMobileDrawer() : app.openMobileDrawer()
    return
  }
  app.toggleSidebar()
}

/** 选中菜单项后关掉移动端抽屉。 */
function closeDrawerOnNavigate(): void {
  if (isMobile.value) app.closeMobileDrawer()
}
</script>

<template>
  <div
    class="shell"
    :class="{
      'is-collapsed': app.collapsed && !isMobile,
      'is-mobile': isMobile,
      'is-drawer-open': isMobile && app.mobileDrawerOpen,
    }"
  >
    <!-- 顶栏：毛玻璃，跨整行 -->
    <header class="topbar app-glass">
      <div class="topbar-left">
        <button class="icon-button" type="button" @click="toggleSidebar">
          <el-icon><component :is="isMobile ? 'Menu' : 'Fold'" /></el-icon>
        </button>
        <RouterLink to="/overview/dashboard" class="brand">
          <BrandLogo :size="28" />
          <span v-show="!app.collapsed || isMobile" class="brand-name">管理中枢</span>
        </RouterLink>
      </div>

      <div class="topbar-search" :class="{ 'is-open': searchOpen }">
        <el-icon class="search-icon" @click="openSearch"><Search /></el-icon>
        <input
          v-model="keyword"
          type="text"
          placeholder="搜索菜单与页面…"
          @focus="openSearch"
          @blur="closeSearch"
          @keydown="onSearchKeydown"
        />
        <span class="search-shortcut">⌘K</span>
        <div v-if="searchOpen" class="search-panel" @mousedown.prevent>
          <div v-if="!searchHits.length" class="search-empty">没有匹配的菜单</div>
          <button
            v-for="hit in searchHits"
            :key="hit.path"
            class="search-hit"
            type="button"
            @click="goto(hit.path)"
          >
            <el-icon><component :is="hit.icon" /></el-icon>
            <span class="search-hit-title">{{ hit.title }}</span>
            <span class="search-hit-group">{{ hit.group }}</span>
          </button>
        </div>
      </div>

      <div class="topbar-right">
        <button
          class="icon-button"
          type="button"
          :title="app.isDark ? '切换到浅色模式' : '切换到深色模式'"
          @click="app.toggleTheme()"
        >
          <el-icon><component :is="app.isDark ? 'Sunny' : 'Moon'" /></el-icon>
        </button>
        <RouterLink to="/support/notifications" class="icon-button">
          <el-badge :value="unread" :hidden="unread === 0">
            <el-icon><Bell /></el-icon>
          </el-badge>
        </RouterLink>
      </div>
    </header>

    <div class="shell-body">
      <!-- 侧边栏 -->
      <aside class="sidebar">
        <nav class="sidebar-nav">
          <div v-for="group in visibleMenu" :key="group.path" class="nav-group">
            <button
              class="nav-group-title"
              type="button"
              :aria-expanded="!groupCollapsed(group.path)"
              @click="toggleGroup(group.path)"
            >
              <el-icon><component :is="group.icon" /></el-icon>
              <span>{{ group.title }}</span>
              <el-icon
                class="nav-group-chevron"
                :class="{ 'is-collapsed': groupCollapsed(group.path) }"
              >
                <ArrowRight />
              </el-icon>
            </button>
            <div v-show="!groupCollapsed(group.path)" class="nav-group-items">
              <RouterLink
                v-for="child in group.children"
                :key="child.path"
                :to="child.path"
                class="nav-item"
                :class="{ 'is-active': route.path === child.path }"
                @click="closeDrawerOnNavigate"
              >
                <span class="nav-dot" />
                <span class="nav-item-text">{{ child.title }}</span>
              </RouterLink>
            </div>
          </div>
        </nav>

        <!-- 账号入口：侧栏底部 -->
        <el-popover
          v-model:visible="accountMenuVisible"
          placement="top-start"
          :width="228"
          trigger="click"
          popper-class="account-popper"
        >
          <template #reference>
            <button class="user-trigger" type="button">
              <span class="user-avatar">{{ auth.displayName.slice(0, 1) }}</span>
              <span v-show="!app.collapsed" class="user-info">
                <span class="user-name">{{ auth.displayName }}</span>
                <span class="user-meta">{{ accountMeta }}</span>
              </span>
              <el-icon v-show="!app.collapsed" class="user-chevron"><ArrowDown /></el-icon>
            </button>
          </template>
          <div class="account-menu">
            <button
              class="account-menu-item"
              type="button"
              @click="toggleThemeFromMenu"
            >
              {{ app.isDark ? '浅色模式' : '深色模式' }}
            </button>

            <div v-if="platformSettings" class="account-menu-group">
              <button
                class="account-menu-item account-menu-parent"
                type="button"
                :aria-expanded="settingsOpen"
                @click="settingsOpen = !settingsOpen"
              >
                <span>平台设置</span>
                <el-icon class="account-menu-arrow" :class="{ 'is-open': settingsOpen }">
                  <ArrowRight />
                </el-icon>
              </button>
              <div v-show="settingsOpen" class="account-submenu">
                <button
                  v-for="child in platformSettings.children"
                  :key="child.path"
                  class="account-submenu-item"
                  type="button"
                  @click="gotoSettings(child.path)"
                >
                  {{ child.title }}
                </button>
              </div>
            </div>

            <button
              class="account-menu-item"
              type="button"
              @click="openChangePasswordFromMenu"
            >
              修改密码
            </button>
            <div class="account-menu-divider" />
            <button class="account-menu-item" type="button" @click="handleLogout">
              退出登录
            </button>
          </div>
        </el-popover>
      </aside>

      <!-- 移动端抽屉遮罩 -->
      <div v-if="isMobile && app.mobileDrawerOpen" class="drawer-mask" @click="app.closeMobileDrawer()" />

      <!-- 内容区 -->
      <main class="content">
        <div class="content-inner">
          <RouterView />
        </div>
      </main>
    </div>

    <el-dialog append-to-body v-model="pwdVisible" title="修改密码" width="420px">
      <el-form label-position="top">
        <el-form-item label="原密码">
          <el-input v-model="pwdForm.old_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="新密码">
          <el-input v-model="pwdForm.new_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="确认新密码">
          <el-input v-model="pwdForm.confirm" type="password" show-password />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="pwdVisible = false">取消</el-button>
        <el-button type="primary" :loading="pwdLoading" @click="submitPassword">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.shell {
  height: 100vh;
  display: grid;
  grid-template-rows: var(--topbar-height) 1fr;
  /* 单列不允许被表格的最小内容宽度撑开，否则整页出现横向滚动 */
  grid-template-columns: minmax(0, 1fr);
  background: var(--bg-elevated);
}

/* ---------------------------------------------------------- 顶栏 */
.topbar {
  grid-column: 1 / -1;
  display: flex;
  align-items: center;
  gap: var(--space-4);
  padding: 0 var(--space-4);
  border-bottom: 1px solid var(--border);
  box-shadow: var(--saas-elev-1);
  position: sticky;
  top: 0;
  z-index: 30;
}
.topbar-left {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-width: calc(var(--sidebar-width) - var(--space-4));
}
.icon-button {
  width: 32px;
  height: 32px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: none;
  border-radius: var(--radius-md);
  background: transparent;
  color: var(--text-muted);
  cursor: pointer;
  transition:
    background-color 0.12s ease,
    color 0.12s ease;
}
.icon-button:hover {
  background: var(--bg-hover);
  color: var(--text);
}
.brand {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  text-decoration: none;
}
.brand-name {
  font-size: 14.5px;
  font-weight: 650;
  color: var(--text);
  letter-spacing: 0.01em;
}

/* ---------------------------------------------------------- 搜索 */
.topbar-search {
  position: relative;
  flex: 1;
  max-width: 420px;
  display: flex;
  align-items: center;
  gap: var(--space-2);
  height: 36px;
  padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  background: var(--surface-2);
  border: 1px solid transparent;
  transition:
    background-color 0.12s ease,
    border-color 0.12s ease,
    box-shadow 0.12s ease;
}
.topbar-search.is-open {
  background: var(--bg);
  border-color: color-mix(in srgb, var(--brand) 40%, transparent);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--brand) 12%, transparent);
}
.search-icon {
  color: var(--text-muted);
}
.topbar-search input {
  flex: 1;
  border: none;
  outline: none;
  background: transparent;
  font-size: 13px;
  color: var(--text);
  font-family: var(--font-sans);
}
.topbar-search input::placeholder {
  color: var(--text-muted);
}
.search-shortcut {
  font-size: 11px;
  color: var(--text-muted);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-xs);
  padding: 1px 5px;
  background: var(--bg);
}
.search-panel {
  position: absolute;
  top: calc(100% + 8px);
  left: 0;
  right: 0;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  box-shadow: var(--saas-elev-2);
  padding: 6px;
  z-index: 40;
}
.search-hit {
  width: 100%;
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: 8px 10px;
  border: none;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--text);
  font-size: 13px;
  cursor: pointer;
  text-align: left;
}
.search-hit:hover {
  background: var(--brand-light);
  color: var(--brand-hover);
}
.search-hit-title {
  flex: 1;
}
.search-hit-group {
  font-size: 12px;
  color: var(--text-muted);
}
.search-empty {
  padding: 14px;
  text-align: center;
  color: var(--text-muted);
  font-size: 13px;
}
.topbar-right {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

/* ---------------------------------------------------------- 侧边栏 */
.shell-body {
  display: flex;
  min-height: 0;
  min-width: 0;
  /* 不能加 overflow: hidden，否则移动端固定抽屉会被裁掉 */
}
.sidebar {
  width: var(--sidebar-width);
  flex: none;
  display: flex;
  flex-direction: column;
  background: var(--bg);
  border-right: 1px solid var(--border);
  transition: width 0.2s var(--ease);
}
.shell.is-collapsed .sidebar {
  width: var(--sidebar-collapsed-width);
}
.sidebar-nav {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-4) var(--space-3);
}
.nav-group + .nav-group {
  margin-top: var(--space-4);
}
.nav-group-title {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  width: 100%;
  padding: 0 var(--space-2) var(--space-2);
  border: none;
  background: transparent;
  font-size: 13px;
  font-weight: 650;
  letter-spacing: 0.02em;
  color: var(--text-secondary);
  cursor: pointer;
  transition: color 0.12s var(--ease);
}
.nav-group-title:hover {
  color: var(--text);
}
.nav-group-chevron {
  margin-left: auto;
  font-size: 12px;
  transform: rotate(90deg);
  transition: transform 0.18s var(--ease);
}
.nav-group-chevron.is-collapsed {
  transform: rotate(0deg);
}
.nav-group-items {
  overflow: hidden;
}
.shell.is-collapsed .nav-group-title {
  justify-content: center;
  padding-left: 0;
  padding-right: 0;
}
.shell.is-collapsed .nav-group-title span {
  display: none;
}
.shell.is-collapsed .nav-group-chevron {
  display: none;
}
.nav-item {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: 7px var(--space-2);
  margin-bottom: 2px;
  border-radius: var(--radius-md);
  font-size: 13px;
  color: var(--text-secondary);
  text-decoration: none;
  transition:
    background-color 0.12s ease,
    color 0.12s ease;
}
.nav-item:hover {
  background: var(--bg-hover);
  color: var(--text);
}
.nav-item.is-active {
  background: var(--brand-light);
  color: var(--brand-hover);
  font-weight: 600;
}
.nav-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: currentColor;
  opacity: 0.35;
  flex: none;
}
.nav-item.is-active .nav-dot {
  opacity: 1;
}
.shell.is-collapsed .nav-item {
  justify-content: center;
  padding-left: 0;
  padding-right: 0;
}
.shell.is-collapsed .nav-item-text {
  display: none;
}

/* ---------------------------------------------------------- 账号入口 */
.user-trigger {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  width: 100%;
  padding: var(--space-3);
  background: transparent;
  border: 0;
  border-top: 1px solid var(--border);
  cursor: pointer;
  transition: background 0.12s ease;
  text-align: left;
}
.user-trigger:hover {
  background: var(--bg-hover);
}
.user-avatar {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: var(--purple);
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  font-weight: 600;
  flex: none;
}
.user-info {
  flex: 1;
  min-width: 0;
  line-height: 1.25;
}
.user-name {
  display: block;
  font-size: 13.5px;
  font-weight: 600;
  color: var(--text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.user-meta {
  display: block;
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 1px;
  font-family: var(--font-mono);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.user-chevron {
  color: var(--text-muted);
  flex: none;
}

/* ------------------------------------------------- 账号菜单 */
.account-menu {
  display: flex;
  flex-direction: column;
  gap: 1px;
}
.account-menu-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  width: 100%;
  padding: 8px 10px;
  border: none;
  border-radius: var(--radius-sm);
  background: transparent;
  font-family: var(--font-sans);
  font-size: 13.5px;
  color: var(--text-secondary);
  text-align: left;
  cursor: pointer;
  transition:
    background-color 0.12s ease,
    color 0.12s ease;
}
.account-menu-item:hover {
  background: var(--bg-hover);
  color: var(--text);
}
.account-menu-arrow {
  font-size: 12px;
  color: var(--text-muted);
  transition: transform 0.15s var(--ease);
}
.account-menu-arrow.is-open {
  transform: rotate(90deg);
}
.account-submenu {
  display: flex;
  flex-direction: column;
  gap: 1px;
  margin: 2px 0 4px 12px;
  padding-left: 10px;
  border-left: 1px solid var(--border);
}
.account-submenu-item {
  padding: 6px 10px;
  border: none;
  border-radius: var(--radius-sm);
  background: transparent;
  font-family: var(--font-sans);
  font-size: 13px;
  color: var(--text-muted);
  text-align: left;
  cursor: pointer;
  transition:
    background-color 0.12s ease,
    color 0.12s ease;
}
.account-submenu-item:hover {
  background: var(--bg-hover);
  color: var(--text);
}
.account-menu-divider {
  height: 1px;
  margin: 4px 8px;
  background: var(--border);
}

/* ---------------------------------------------------------- 内容区 */
.content {
  flex: 1;
  min-width: 0;
  overflow-y: auto;
  overflow-x: hidden;
}
.content-inner {
  max-width: var(--content-max-width);
  margin: 0 auto;
  padding: var(--space-6) var(--space-7) var(--space-8);
}

/* ---------------------------------------------------------- 移动端抽屉 */
.drawer-mask {
  position: fixed;
  inset: 0;
  z-index: 55;
  background: var(--el-mask-color);
}

/* ---------------------------------------------------------- 响应式 */
@media (max-width: 1023px) {
  .shell.is-mobile .sidebar {
    position: fixed;
    top: 0;
    bottom: 0;
    left: 0;
    z-index: 60;
    width: 260px;
    transform: translateX(-100%);
    transition: transform 0.2s var(--ease);
    box-shadow: var(--saas-elev-focus);
  }
  .shell.is-mobile.is-drawer-open .sidebar {
    transform: translateX(0);
  }
  .shell.is-mobile .topbar {
    padding: 0 var(--space-3);
  }
  .shell.is-mobile .topbar-search {
    flex: none;
    width: 40px;
    padding: 0;
    justify-content: center;
  }
  .shell.is-mobile .topbar-search input,
  .shell.is-mobile .topbar-search .search-shortcut {
    display: none;
  }
  .shell.is-mobile .topbar-search.is-open {
    position: fixed;
    inset: 0 0 auto 0;
    z-index: 70;
    width: auto;
    height: var(--topbar-height);
    padding: 0 var(--space-4);
    justify-content: flex-start;
    background: var(--surface-1);
    border-radius: 0;
    box-shadow: var(--saas-elev-2);
  }
  .shell.is-mobile .topbar-search.is-open input {
    display: block;
  }
  .shell.is-mobile .topbar-search.is-open .search-panel {
    left: 0;
    right: 0;
  }
  .shell.is-mobile .content-inner {
    padding: var(--space-4);
  }
}
</style>
