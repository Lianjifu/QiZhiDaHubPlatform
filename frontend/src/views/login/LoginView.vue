<script setup lang="ts">
/**
 * 登录页。
 *
 * 左右分栏：左侧是品牌视觉面板（浅色底 + 网格图案 + 能力点文案），
 * 右侧是登录卡片。窄屏下左侧收成顶部品牌条，表单独占整屏。
 */
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const form = reactive({ username: 'admin', password: '' })
const loading = ref(false)

/** 左侧面板的能力点：对应平台已落地的功能域。 */
const highlights = [
  {
    icon: 'Connection',
    title: '模型接入与统一路由',
    text: '厂商、凭证、模型目录与虚拟模型统一纳管，路由规则、重试降级与灰度发布一处配置',
  },
  {
    icon: 'Odometer',
    title: '流量配额与成本出账',
    text: '限流规则、算力额度与缓存策略管住用量，用量记录、成本记录到发票出账逐笔可核',
  },
  {
    icon: 'Lock',
    title: '安全合规与变更审计',
    text: '护栏规则、内容审核与数据合规策略拦截风险，路由、凭证与密钥的改动走审批并留痕',
  },
]

const tags = ['统一路由', '配额成本', '合规审计']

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
    <!-- 左侧：品牌视觉面板 -->
    <section class="login-visual">
      <div class="login-visual-inner">
        <div class="visual-brand">
          <span class="visual-logo">企</span>
          <span class="visual-brand-text">
            <strong>企智搭 · 管理中枢</strong>
            <span>QIZHIDA · AI 网关控制面</span>
          </span>
        </div>

        <h1 class="visual-title">AI 网关控制面</h1>
        <p class="visual-subtitle">
          把模型接入、路由策略、流量配额与成本出账收进同一个控制面，让每一次调用可控、可核算、可追溯。
        </p>

        <ul class="visual-highlights">
          <li v-for="item in highlights" :key="item.title">
            <span class="visual-highlight-icon">
              <el-icon><component :is="item.icon" /></el-icon>
            </span>
            <span class="visual-highlight-text">
              <strong>{{ item.title }}</strong>
              <span>{{ item.text }}</span>
            </span>
          </li>
        </ul>

        <div class="visual-tags">
          <span v-for="tag in tags" :key="tag">{{ tag }}</span>
        </div>
      </div>
    </section>

    <!-- 右侧：登录卡片 -->
    <section class="login-panel">
      <div class="login-card saas-card">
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
    </section>
  </div>
</template>

<style scoped>
.login-page {
  min-height: 100vh;
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(500px, 560px);
  background: var(--bg);
}

/* ---------------------------------------------------------- 左侧视觉面板 */
.login-visual {
  position: relative;
  display: flex;
  align-items: center;
  padding: var(--space-8);
  background-color: var(--bg-elevated);
}
/* 网格线 + 两处靛紫柔光。单独放伪元素，图案才能向右淡出而不影响文案 */
.login-visual::before {
  content: '';
  position: absolute;
  inset: 0;
  pointer-events: none;
  background-image:
    radial-gradient(
      720px 480px at 12% 6%,
      color-mix(in srgb, var(--brand) 14%, transparent),
      transparent 70%
    ),
    radial-gradient(
      640px 420px at 62% 82%,
      color-mix(in srgb, var(--purple) 12%, transparent),
      transparent 72%
    ),
    linear-gradient(
      to right,
      color-mix(in srgb, var(--text) 9%, transparent) 1px,
      transparent 1px
    ),
    linear-gradient(
      to bottom,
      color-mix(in srgb, var(--text) 9%, transparent) 1px,
      transparent 1px
    );
  background-size:
    100% 100%,
    100% 100%,
    32px 32px,
    32px 32px;
  mask-image: linear-gradient(to right, #000 0 66%, transparent 98%);
  -webkit-mask-image: linear-gradient(to right, #000 0 66%, transparent 98%);
}
.login-visual-inner {
  position: relative;
  z-index: 1;
  max-width: 520px;
  width: 100%;
  margin-left: auto;
  text-align: right;
}
.visual-brand {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: var(--space-3);
  margin-bottom: var(--space-6);
}
.visual-logo {
  width: 38px;
  height: 38px;
  border-radius: var(--radius-md);
  background: linear-gradient(135deg, var(--brand) 0%, var(--purple) 100%);
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  font-weight: 650;
  box-shadow: 0 6px 16px color-mix(in srgb, var(--brand) 28%, transparent);
}
.visual-brand-text {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  line-height: 1.3;
}
.visual-brand-text strong {
  font-size: 14px;
  font-weight: 650;
  color: var(--text);
}
.visual-brand-text span {
  font-size: 11px;
  letter-spacing: 0.08em;
  color: var(--text-muted);
}
.visual-title {
  margin: 0;
  font-size: 32px;
  text-align: right;
  line-height: 1.25;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--text);
}
.visual-subtitle {
  margin: var(--space-3) 0 0 auto;
  font-size: 14px;
  line-height: 1.7;
  color: var(--text-secondary);
  max-width: 42ch;
  text-align: right;
}
.visual-highlights {
  list-style: none;
  margin: var(--space-6) 0 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}
.visual-highlights li {
  display: flex;
  align-items: flex-start;
  /* 右对齐版式：图标贴着分隔线，文案在图标左侧 */
  flex-direction: row-reverse;
  justify-content: flex-start;
  gap: var(--space-3);
}
.visual-highlight-icon {
  flex: none;
  width: 30px;
  height: 30px;
  border-radius: var(--radius-md);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 15px;
  color: var(--brand);
  background: var(--brand-light);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--brand) 22%, transparent);
}
.visual-highlight-text {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  line-height: 1.5;
  text-align: right;
}
.visual-highlight-text strong {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--text);
}
.visual-highlight-text span {
  font-size: 12.5px;
  color: var(--text-muted);
}
.visual-tags {
  display: flex;
  justify-content: flex-end;
  gap: var(--space-2);
  margin-top: var(--space-6);
}
.visual-tags span {
  padding: 3px 10px;
  border-radius: var(--radius-full);
  font-size: 11.5px;
  color: var(--text-secondary);
  background: color-mix(in srgb, var(--surface-1) 70%, transparent);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--border) 80%, transparent);
}

/* ---------------------------------------------------------- 右侧登录卡片 */
.login-panel {
  display: flex;
  align-items: center;
  justify-content: flex-start;
  padding: var(--space-7) var(--space-8);
  background: var(--bg);
  /* 与左栏之间的竖线分隔 */
  border-left: 1px solid var(--border);
}
.login-card {
  width: 100%;
  max-width: 460px;
  padding: var(--space-7) var(--space-8);
  background: color-mix(in srgb, var(--surface-1) 92%, transparent);
  border: 1px solid color-mix(in srgb, var(--border) 72%, transparent);
  border-radius: var(--radius-xl);
  box-shadow: var(--card-shadow);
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
  width: 48px;
  height: 48px;
  border-radius: var(--radius-md);
  background: linear-gradient(135deg, var(--brand) 0%, var(--purple) 100%);
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  font-weight: 650;
  box-shadow: 0 6px 16px color-mix(in srgb, var(--brand) 28%, transparent);
}
.login-brand h1 {
  margin: 0;
  font-size: 18px;
  font-weight: 650;
  color: var(--text);
}
.login-brand p {
  margin: 4px 0 0;
  font-size: 12.5px;
  color: var(--text-muted);
}
.login-submit {
  width: 100%;
  height: 46px;
  font-size: 15px;
  font-weight: 600;
}
/* 输入框与表单块放大，卡片体量更饱满 */
.login-card :deep(.el-input__wrapper) {
  height: 46px;
}
.login-card :deep(.el-form-item) {
  margin-bottom: var(--space-5);
}
.login-tip {
  margin: var(--space-5) 0 0;
  text-align: center;
  font-size: 12px;
  color: var(--text-muted);
}

/* ---------------------------------------------------------- 窄屏 */
@media (max-width: 1023px) {
  .login-page {
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: auto minmax(0, 1fr);
  }
  .login-visual {
    padding: var(--space-5) var(--space-5) var(--space-6);
    border-right: none;
    border-bottom: 1px solid var(--border);
  }
  .visual-brand {
    margin-bottom: 0;
  }
  .visual-title,
  .visual-subtitle,
  .visual-highlights,
  .visual-tags {
    display: none;
  }
  .login-panel {
    padding: var(--space-5) var(--space-4) var(--space-7);
  }
  .login-card {
    max-width: 420px;
  }
}
</style>
