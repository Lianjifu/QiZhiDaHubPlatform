<script setup lang="ts">
/** 登录页。 */
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const form = reactive({ username: 'admin', password: '' })
const loading = ref(false)

async function submit(): Promise<void> {
  if (!form.username || !form.password) {
    ElMessage.warning('请输入账号与密码')
    return
  }
  loading.value = true
  try {
    await auth.login(form.username, form.password)
    ElMessage.success('登录成功')
    const redirect = route.query.redirect as string | undefined
    await router.replace(redirect || '/overview/dashboard')
  } catch {
    // 错误已由请求层提示
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-page">
    <div class="login-card">
      <div class="login-brand">
        <span class="login-logo">企</span>
        <div>
          <h1>企智搭 · 管理中枢</h1>
          <p>AI 网关控制面与统一治理底座</p>
        </div>
      </div>

      <el-form label-position="top" @submit.prevent="submit">
        <el-form-item label="账号">
          <el-input v-model="form.username" size="large" placeholder="请输入账号" clearable />
        </el-form-item>
        <el-form-item label="密码">
          <el-input
            v-model="form.password"
            size="large"
            type="password"
            placeholder="请输入密码"
            show-password
            @keyup.enter="submit"
          />
        </el-form-item>
        <el-button
          type="primary"
          size="large"
          class="login-submit"
          :loading="loading"
          @click="submit"
        >
          登 录
        </el-button>
      </el-form>

      <p class="login-tip">默认账号 admin / Admin@123456</p>
    </div>
  </div>
</template>

<style scoped>
.login-page {
  position: relative;
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--space-6);
  background: var(--bg-elevated);
  overflow: hidden;
}
/* 背景柔光，呼应参考平台的靛紫主色 */
.login-page::before,
.login-page::after {
  content: '';
  position: absolute;
  border-radius: 50%;
  filter: blur(80px);
  pointer-events: none;
}
.login-page::before {
  width: 520px;
  height: 520px;
  top: -160px;
  left: -120px;
  background: color-mix(in srgb, var(--brand) 22%, transparent);
}
.login-page::after {
  width: 460px;
  height: 460px;
  right: -140px;
  bottom: -180px;
  background: color-mix(in srgb, var(--purple) 18%, transparent);
}
.login-card {
  position: relative;
  width: 400px;
  padding: var(--space-7);
  background: color-mix(in srgb, var(--surface-1) 92%, transparent);
  border: 1px solid var(--glass-border);
  border-radius: var(--radius-xl);
  box-shadow: var(--card-shadow-hover);
  backdrop-filter: blur(var(--glass-blur));
  -webkit-backdrop-filter: blur(var(--glass-blur));
}
.login-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  margin-bottom: var(--space-6);
}
.login-logo {
  width: 42px;
  height: 42px;
  border-radius: var(--radius-md);
  background: linear-gradient(135deg, var(--brand) 0%, var(--purple) 100%);
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 19px;
  font-weight: 650;
  box-shadow: 0 6px 16px color-mix(in srgb, var(--brand) 28%, transparent);
}
.login-brand h1 {
  margin: 0;
  font-size: 17px;
  font-weight: 650;
  color: var(--text);
}
.login-brand p {
  margin: 3px 0 0;
  font-size: 12px;
  color: var(--text-muted);
}
.login-submit {
  width: 100%;
  height: 40px;
  font-size: 14px;
  font-weight: 600;
}
.login-tip {
  margin: var(--space-5) 0 0;
  text-align: center;
  font-size: 12px;
  color: var(--text-muted);
}
</style>
