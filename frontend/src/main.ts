import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import 'element-plus/dist/index.css'
import 'element-plus/theme-chalk/dark/css-vars.css'
import '@/styles/tokens.css'
import '@/styles/index.css'

import App from '@/App.vue'
import router from '@/router'
import { onUnauthorized } from '@/api/client'
import { useAuthStore } from '@/stores/auth'
import { initTheme } from '@/stores/app'

// 主题先落到 <html>，避免首屏闪白
initTheme()

const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
app.use(ElementPlus, { locale: zhCn })
app.use(router)

Object.entries(ElementPlusIconsVue).forEach(([name, component]) => {
  app.component(name, component)
})

// 请求层收到 401 时清理会话并跳登录
onUnauthorized(() => {
  const auth = useAuthStore()
  auth.reset()
  if (router.currentRoute.value.path !== '/login') {
    void router.push({ path: '/login', query: { redirect: router.currentRoute.value.fullPath } })
  }
})

app.mount('#app')
