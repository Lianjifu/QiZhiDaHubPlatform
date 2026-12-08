<script setup lang="ts">
/** 控制台布局：侧边栏、顶栏、内容区。 */
import { computed, onMounted, reactive, ref } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { MENU } from '@/router/menu'
import { hasPermission } from '@/utils/permission'
import { useAppStore } from '@/stores/app'
import { useAuthStore } from '@/stores/auth'
import { httpGet, httpPost } from '@/api/client'

const route = useRoute()
const router = useRouter()
const app = useAppStore()
const auth = useAuthStore()

const unread = ref(0)

const visibleMenu = computed(() =>
  MENU.map((group) => ({
    ...group,
    children: (group.children ?? []).filter(
      (child) => !child.permission || hasPermission(child.permission),
    ),
  })).filter((group) => group.children.length > 0),
)

const activeMenu = computed(() => route.path)

const currentTitle = computed(() => (route.meta.title as string) || '概览')

async function loadUnread(): Promise<void> {
  if (!hasPermission('support:notification:read')) return
  try {
    const data = await httpGet<{ count: number }>('/support/notifications/unread-count')
    unread.value = data.count ?? 0
  } catch {
    unread.value = 0
  }
}

onMounted(loadUnread)

async function handleLogout(): Promise<void> {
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
</script>

<template>
  <el-container class="layout">
    <el-aside :width="app.collapsed ? '64px' : '220px'" class="layout-aside">
      <div class="layout-brand">
        <span class="layout-logo">企</span>
        <span v-show="!app.collapsed" class="layout-title">管理中枢</span>
      </div>
      <el-menu
        :default-active="activeMenu"
        :collapse="app.collapsed"
        :collapse-transition="false"
        router
        class="layout-menu"
      >
        <el-sub-menu v-for="group in visibleMenu" :key="group.path" :index="group.path">
          <template #title>
            <el-icon><component :is="group.icon" /></el-icon>
            <span>{{ group.title }}</span>
          </template>
          <el-menu-item v-for="child in group.children" :key="child.path" :index="child.path">
            {{ child.title }}
          </el-menu-item>
        </el-sub-menu>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="layout-header">
        <div class="layout-header-left">
          <el-button text @click="app.toggleSidebar()">
            <el-icon><Fold /></el-icon>
          </el-button>
          <span class="layout-page-title">{{ currentTitle }}</span>
        </div>
        <div class="layout-header-right">
          <RouterLink to="/support/notifications">
            <el-badge :value="unread" :hidden="unread === 0" class="layout-badge">
              <el-button text>
                <el-icon><Bell /></el-icon>
              </el-button>
            </el-badge>
          </RouterLink>
          <el-dropdown>
            <span class="layout-user">
              <el-avatar :size="28">{{ auth.displayName.slice(0, 1) }}</el-avatar>
              <span class="layout-user-name">{{ auth.displayName }}</span>
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item @click="openChangePassword">修改密码</el-dropdown-item>
                <el-dropdown-item divided @click="handleLogout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <el-main class="layout-main">
        <RouterView />
      </el-main>
    </el-container>

    <el-dialog v-model="pwdVisible" title="修改密码" width="420px">
      <el-form label-width="90px">
        <el-form-item label="原密码">
          <el-input v-model="pwdForm.old_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="新密码">
          <el-input v-model="pwdForm.new_password" type="password" show-password />
        </el-form-item>
        <el-form-item label="确认密码">
          <el-input v-model="pwdForm.confirm" type="password" show-password />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="pwdVisible = false">取消</el-button>
        <el-button type="primary" :loading="pwdLoading" @click="submitPassword">确定</el-button>
      </template>
    </el-dialog>
  </el-container>
</template>

<style scoped>
.layout {
  height: 100vh;
}
.layout-aside {
  background: #1f2733;
  transition: width 0.2s;
  overflow-x: hidden;
}
.layout-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 56px;
  padding: 0 16px;
  color: #fff;
  font-weight: 600;
  border-bottom: 1px solid rgb(255 255 255 / 8%);
}
.layout-logo {
  width: 30px;
  height: 30px;
  border-radius: 6px;
  background: var(--el-color-primary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 15px;
}
.layout-title {
  white-space: nowrap;
}
.layout-menu {
  border-right: none;
  background: transparent;
  --el-menu-bg-color: transparent;
  --el-menu-text-color: #c2ccd6;
  --el-menu-hover-bg-color: rgb(255 255 255 / 6%);
  --el-menu-active-color: #fff;
}
.layout-menu :deep(.el-sub-menu__title),
.layout-menu :deep(.el-menu-item) {
  height: 44px;
  line-height: 44px;
}
.layout-menu :deep(.el-menu-item.is-active) {
  background: var(--el-color-primary);
  color: #fff;
}
.layout-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: var(--el-bg-color);
  border-bottom: 1px solid var(--el-border-color-lighter);
  height: 56px;
}
.layout-header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}
.layout-page-title {
  font-size: 15px;
  font-weight: 600;
}
.layout-header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}
.layout-badge {
  margin-right: 4px;
}
.layout-user {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  color: var(--el-text-color-primary);
}
.layout-user-name {
  font-size: 14px;
}
.layout-main {
  background: var(--el-fill-color-light);
  overflow-y: auto;
}
</style>
