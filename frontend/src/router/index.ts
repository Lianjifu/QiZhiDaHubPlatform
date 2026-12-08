/** 路由：菜单树展开为路由表，守卫负责登录态与权限点。 */
import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { MENU } from '@/router/menu'
import { hasPermission } from '@/utils/permission'
import { useAuthStore } from '@/stores/auth'
import DefaultLayout from '@/layouts/DefaultLayout.vue'

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/login/LoginView.vue'),
    meta: { public: true, title: '登录' },
  },
  {
    path: '/',
    component: DefaultLayout,
    children: MENU.flatMap((group) =>
      (group.children ?? []).map((child) => ({
        path: child.path.replace(/^\//, ''),
        name: child.path,
        component: child.component!,
        meta: { title: child.title, permission: child.permission },
      })),
    ),
  },
  { path: '/:pathMatch(.*)*', redirect: '/overview/dashboard' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  if (to.meta.public) return true

  const auth = useAuthStore()
  if (!auth.isLoggedIn) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (!auth.member) {
    try {
      await auth.fetchProfile()
    } catch {
      auth.reset()
      return { path: '/login', query: { redirect: to.fullPath } }
    }
  }
  const permission = to.meta.permission as string | undefined
  if (permission && !hasPermission(permission)) {
    return { path: '/overview/dashboard' }
  }
  return true
})

router.afterEach((to) => {
  const title = to.meta.title as string | undefined
  document.title = title ? `${title} · 企智搭管理中枢` : '企智搭 · 管理中枢'
})

export default router
