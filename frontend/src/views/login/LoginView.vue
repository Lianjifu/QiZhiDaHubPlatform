<script setup lang="ts">
/**
 * 登录页。
 *
 * 版式参考企智搭家族登录页：左侧品牌叙事区（标识 → 主张 → 三条能力 →
 * 数据指标），右侧工作台表单区（口令 → 登录 → 备用入口 → 演示账号 →
 * 合规说明）。配色沿用 DaHub 自己的靛紫令牌。
 *
 * 品牌信息（Logo、主色、登录背景、页脚）来自公开接口 `/public/brand`，
 * 演示账号来自 `/public/demo-accounts`；两者拉取失败都回落内置默认，
 * 不影响登录。
 */
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { fetchDemoAccounts, fetchPublicBrand, type DemoAccount } from '@/api/public'
import BrandMark from '@/components/BrandMark.vue'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const form = reactive({ username: 'admin', password: '' })
const loading = ref(false)
/** 在本设备保持登录：令牌存 localStorage 还是 sessionStorage */
const remember = ref(true)

/** 演示账号：来自数据库的成员列表，点击填入用户名 */
const demoAccounts = ref<DemoAccount[]>([])
/** 演示成员统一口令，与超管默认口令一致 */
const DEMO_PASSWORD = 'Admin@123456'

/** 左侧品牌叙事区的三条能力：对应平台已落地的功能域。 */
const capabilities = [
  {
    index: '01',
    title: '模型接入 · 统一路由',
    text: '厂商、凭证、模型目录与虚拟模型统一纳管，路由规则、重试降级与灰度发布一处配置。',
  },
  {
    index: '02',
    title: '流量配额 · 成本出账',
    text: '限流规则、算力额度与缓存策略管住用量，用量记录、成本记录到发票出账逐笔可核。',
  },
  {
    index: '03',
    title: '安全合规 · 变更审计',
    text: '护栏规则、内容审核与数据合规策略拦截风险，路由、凭证与密钥的改动走审批并留痕。',
  },
]

/** 平台规模指标：都是仓库与代码里的真实数字。 */
const stats = [
  { value: '10', label: '业务域全覆盖' },
  { value: '38', label: '核心数据表' },
  { value: '68', label: '细粒度权限点' },
]

/** 表单区底部的平台特性标签：都是已实现的能力，不做合规等级宣称。 */
const traits = [
  { icon: 'Lock', text: '统一身份认证' },
  { icon: 'Key', text: '权限点隔离' },
  { icon: 'Refresh', text: '变更管控' },
  { icon: 'Document', text: '审计留痕' },
]

/** 品牌配置：接口失败时用内置默认。 */
const brand = ref<{
  logo_url: string | null
  favicon_url: string | null
  primary_color: string | null
  login_bg_url: string | null
  footer_text: string | null
}>({
  logo_url: null,
  favicon_url: null,
  primary_color: null,
  login_bg_url: null,
  footer_text: null,
})
/** 品牌 Logo 加载失败时回落文字方块 */
const logoBroken = ref(false)

const logoUrl = computed(() => brand.value.logo_url)
const footerText = computed(() => brand.value.footer_text || '企智搭 · 管理中枢')

/** 品牌主色：没有配置就用默认靛紫；配置了就同步覆盖按钮各档色。 */
const brandStyle = computed(() => {
  const color = brand.value.primary_color
  if (!color || !/^#[0-9a-f]{3,8}$/i.test(color)) return {}
  return {
    '--brand': color,
    '--el-color-primary': color,
    '--el-color-primary-dark-2': mixColor(color, '#000000', 0.2),
    '--el-color-primary-light-3': mixColor(color, '#ffffff', 0.3),
    '--el-color-primary-light-5': mixColor(color, '#ffffff', 0.5),
    '--el-color-primary-light-7': mixColor(color, '#ffffff', 0.7),
    '--el-color-primary-light-8': mixColor(color, '#ffffff', 0.8),
    '--el-color-primary-light-9': mixColor(color, '#ffffff', 0.9),
  } as Record<string, string>
})

/** 两个颜色按比例混合，用于派生品牌主色的深浅档。 */
function mixColor(hex: string, target: string, ratio: number): string {
  const parse = (value: string): [number, number, number] => {
    let raw = value.replace('#', '')
    if (raw.length === 3) raw = raw.split('').map((c) => c + c).join('')
    return [
      parseInt(raw.slice(0, 2), 16),
      parseInt(raw.slice(2, 4), 16),
      parseInt(raw.slice(4, 6), 16),
    ]
  }
  const [r1, g1, b1] = parse(hex)
  const [r2, g2, b2] = parse(target)
  const mix = (a: number, b: number): number => Math.round(a + (b - a) * ratio)
  return `#${[mix(r1, r2), mix(g1, g2), mix(b1, b2)]
    .map((v) => v.toString(16).padStart(2, '0'))
    .join('')}`
}

onMounted(async () => {
  const remote = await fetchPublicBrand()
  if (remote) brand.value = remote
  if (brand.value.favicon_url) {
    const link = document.querySelector<HTMLLinkElement>('link[rel="icon"]')
    if (link) link.href = brand.value.favicon_url
  }
  demoAccounts.value = await fetchDemoAccounts()
})

/** 演示账号的角色说明：角色名与展示名相同时退回用户名，避免重复。 */
function demoRoleHint(account: DemoAccount): string {
  const role = account.role_label || '平台成员'
  return role === account.display_name ? account.username : role
}

/** 演示账号一键填入。 */
function fillDemoAccount(account: DemoAccount): void {
  form.username = account.username
  form.password = DEMO_PASSWORD
}

async function submit(): Promise<void> {
  if (!form.username || !form.password) {
    ElMessage.warning('请输入账号与密码')
    return
  }
  loading.value = true
  try {
    await auth.login(form.username, form.password, remember.value)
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
  <div class="login-page" :style="brandStyle">
    <div class="login-frame">
      <!-- 左侧：品牌叙事区 -->
      <section class="login-visual" :class="{ 'has-bg': !!brand.login_bg_url }"
        :style="brand.login_bg_url ? { '--login-bg': `url(${brand.login_bg_url})` } : undefined">
        <div class="login-visual-inner">
          <div class="visual-brand">
            <BrandMark v-if="!logoUrl || logoBroken" :size="56" sub="管理中枢" />
            <span v-else class="visual-logo-img">
              <img :src="logoUrl" alt="企智搭 · 管理中枢" @error="logoBroken = true" />
            </span>
          </div>

          <p class="visual-kicker">让调用可控 · 成本可算 · 变更可审</p>

          <h1 class="visual-title">
            为模型接入而生的
            <span class="visual-title-accent">企业级 AI 网关控制面</span>
          </h1>

          <p class="visual-subtitle">
            厂商接入、路由策略、流量配额与成本出账收进同一个控制面，让每一次调用可控、可核算、可追溯。
          </p>

          <ol class="visual-capabilities">
            <li v-for="item in capabilities" :key="item.index">
              <span class="visual-capability-index">{{ item.index }}</span>
              <span class="visual-capability-body">
                <strong>{{ item.title }}</strong>
                <span>{{ item.text }}</span>
              </span>
            </li>
          </ol>

          <dl class="visual-stats">
            <div v-for="stat in stats" :key="stat.label">
              <dt>{{ stat.value }}</dt>
              <dd>{{ stat.label }}</dd>
            </div>
          </dl>
        </div>
      </section>

      <!-- 右侧：工作台表单区 -->
      <section class="login-panel">
        <div class="login-panel-inner">
          <p class="login-kicker">CONTROL PLANE GATE</p>
          <h2 class="login-title">登录控制台</h2>
          <p class="login-desc">使用平台分配的企业账号继续，会话与关键变更全程留痕。</p>

          <el-form class="login-form" label-position="top" @submit.prevent="submit">
            <el-form-item label="账号">
              <el-input
                v-model="form.username"
                size="large"
                placeholder="请输入账号"
                autocomplete="username"
                clearable
              />
            </el-form-item>
            <el-form-item label="密码">
              <el-input
                v-model="form.password"
                size="large"
                type="password"
                placeholder="请输入密码"
                autocomplete="current-password"
                show-password
                @keyup.enter="submit"
              />
            </el-form-item>

            <div class="login-options">
              <el-checkbox v-model="remember">在本设备保持登录</el-checkbox>
              <span class="login-options-hint">忘记密码请联系管理员</span>
            </div>

            <el-button
              type="primary"
              size="large"
              class="login-submit"
              :loading="loading"
              @click="submit"
            >
              登录控制台
            </el-button>
          </el-form>

          <div v-if="demoAccounts.length" class="login-demo">
            <p class="login-demo-title">演示账号</p>
            <div class="login-demo-grid">
              <button
                v-for="account in demoAccounts.slice(0, 2)"
                :key="account.username"
                type="button"
                class="login-demo-card"
                @click="fillDemoAccount(account)"
              >
                <span class="login-demo-name">{{ account.display_name || account.username }}</span>
                <span class="login-demo-role">{{ demoRoleHint(account) }}</span>
              </button>
            </div>
          </div>

          <p class="login-terms">
            登录即表示您已阅读并同意平台按最小权限与审计留痕策略处理本次登录。
          </p>

          <div class="login-traits">
            <span v-for="trait in traits" :key="trait.text" class="login-trait">
              <el-icon><component :is="trait.icon" /></el-icon>
              {{ trait.text }}
            </span>
          </div>

          <footer class="login-footer">
            <span class="login-footer-safe">
              <el-icon><component :is="'Lock'" /></el-icon>
              数据加密传输 · 统一身份认证
            </span>
            <span class="login-footer-copy">{{ footerText }}</span>
          </footer>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
/* ---------------------------------------------------------- 页面骨架 */
.login-page {
  /* 左：品牌叙事区 60%，右：工作台表单区 40% */
  --login-split: 3fr 2fr;
  min-height: 100vh;
  display: flex;
  justify-content: center;
  background: var(--bg-elevated);
}

/* 网格线 + 两处靛紫柔光，铺满整个视口（fixed），左右统一一套背景 */
.login-page::before {
  content: '';
  position: fixed;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  background-image:
    radial-gradient(
      760px 520px at 16% 6%,
      color-mix(in srgb, var(--brand) 14%, transparent),
      transparent 70%
    ),
    radial-gradient(
      640px 420px at 32% 86%,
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
}

/* 两栏铺满视口：左侧品牌区吃掉剩余宽度，右侧表单区一直顶到屏幕右边缘 */
.login-frame {
  position: relative;
  z-index: 1;
  width: 100%;
  display: grid;
  grid-template-columns: var(--login-split);
}

/* ---------------------------------------------------------- 左侧品牌叙事区 */
.login-visual {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--space-8);
}
/* 配了登录背景图时，用底色压一层再叠图，保证文字可读 */
.login-visual.has-bg {
  background-image:
    linear-gradient(
      color-mix(in srgb, var(--bg-elevated) 76%, transparent),
      color-mix(in srgb, var(--bg-elevated) 76%, transparent)
    ),
    var(--login-bg);
  background-size: cover;
  background-position: center;
}
.login-visual-inner {
  position: relative;
  z-index: 1;
  max-width: 640px;
  width: 100%;
  text-align: left;
}
.visual-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  margin-bottom: var(--space-8);
}
.visual-logo-img {
  display: block;
  width: 56px;
  height: 56px;
  border-radius: var(--radius-md);
  overflow: hidden;
}
.visual-logo-img img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}
/* 小标签：字距拉开，全大写或短句 */
.visual-kicker {
  margin: 0;
  font-size: 13px;
  letter-spacing: 0.06em;
  color: var(--text-muted);
}
.visual-title {
  margin: var(--space-5) 0 0;
  font-size: clamp(30px, 2.6vw, 42px);
  line-height: 1.2;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--text);
}
/* 第二行用品牌色，是整页的视觉锚点 */
.visual-title-accent {
  display: block;
  margin-top: 6px;
  color: var(--brand);
}
.visual-subtitle {
  margin: var(--space-6) 0 0;
  max-width: 42ch;
  font-size: clamp(13px, 0.95vw, 15px);
  line-height: 2;
  color: var(--text-secondary);
}
/* 三条能力：编号 + 标题 + 说明 */
.visual-capabilities {
  margin: var(--space-8) 0 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
}
.visual-capabilities li {
  display: grid;
  grid-template-columns: 3.2rem 1fr;
  gap: var(--space-3);
  align-items: start;
}
.visual-capability-index {
  padding-top: 2px;
  font-family: 'JetBrains Mono', 'SF Mono', Menlo, Consolas, monospace;
  font-size: 12px;
  letter-spacing: 0.08em;
  color: var(--brand);
}
.visual-capability-body {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.visual-capability-body strong {
  font-size: 15px;
  font-weight: 600;
  color: var(--text);
}
.visual-capability-body span {
  font-size: 13px;
  line-height: 1.7;
  color: var(--text-muted);
}
/* 底部指标 */
.visual-stats {
  margin: var(--space-8) 0 0;
  display: flex;
  gap: var(--space-8);
}
.visual-stats div {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.visual-stats dt {
  font-family: 'JetBrains Mono', 'SF Mono', Menlo, Consolas, monospace;
  font-size: 24px;
  font-weight: 500;
  line-height: 1;
  letter-spacing: -0.02em;
  color: var(--text);
}
.visual-stats dd {
  margin: 0;
  font-size: 12px;
  color: var(--text-muted);
}

/* ---------------------------------------------------------- 右侧工作台表单区 */
.login-panel {
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: var(--space-8) var(--space-8);
  background: var(--bg);
  /* 与左栏之间的竖线分隔 */
  border-left: 1px solid var(--border);
}
.login-panel-inner {
  width: 100%;
  max-width: 400px;
  margin: 0 auto;
}
/* 表单在栏内水平居中：stretch 会把子元素撑到容器宽，需要 auto 外边距收回 */
.login-panel > .login-panel-inner {
  align-self: center;
}
.login-kicker {
  margin: 0;
  font-family: 'JetBrains Mono', 'SF Mono', Menlo, Consolas, monospace;
  font-size: 11px;
  letter-spacing: 0.22em;
  color: var(--text-muted);
}
.login-title {
  margin: var(--space-3) 0 0;
  font-size: 34px;
  font-weight: 600;
  line-height: 1.1;
  letter-spacing: -0.02em;
  color: var(--text);
}
.login-desc {
  margin: var(--space-3) 0 0;
  font-size: 13px;
  line-height: 1.7;
  color: var(--text-muted);
}
.login-form {
  margin-top: var(--space-7);
}
.login-form :deep(.el-form-item) {
  margin-bottom: var(--space-5);
}
.login-form :deep(.el-form-item__label) {
  font-size: 12.5px;
  color: var(--text-secondary);
}
/* 保持登录 + 找回指引 */
.login-options {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  margin-bottom: var(--space-6);
}
.login-options :deep(.el-checkbox__label) {
  font-size: 12.5px;
  color: var(--text-muted);
}
.login-options-hint {
  font-size: 12.5px;
  color: var(--text-muted);
}
.login-submit {
  width: 100%;
  height: 48px;
  font-size: 15px;
  font-weight: 600;
}
/* 演示账号 */
.login-demo {
  margin-top: var(--space-7);
}
.login-demo-title {
  margin: 0 0 var(--space-3);
  font-size: 12px;
  letter-spacing: 0.06em;
  color: var(--text-muted);
}
.login-demo-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-3);
}
.login-demo-card {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: var(--space-3) var(--space-4);
  text-align: left;
  background: var(--surface-1);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition:
    border-color 160ms ease,
    box-shadow 160ms ease;
}
.login-demo-card:hover {
  border-color: color-mix(in srgb, var(--brand) 45%, var(--border));
  box-shadow: 0 0 0 3px var(--brand-light);
}
.login-demo-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
}
.login-demo-role {
  font-size: 11.5px;
  color: var(--text-muted);
}
.login-terms {
  margin: var(--space-6) 0 0;
  font-size: 12px;
  line-height: 1.7;
  color: var(--text-muted);
}
/* 平台特性标签 */
.login-traits {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin-top: var(--space-6);
  padding-top: var(--space-5);
  border-top: 1px solid var(--border);
}
.login-trait {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: var(--radius-full);
  font-size: 11.5px;
  color: var(--text-secondary);
  background: var(--surface-2);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--border) 80%, transparent);
}

/* 页脚：安全说明 + 品牌版权 */
.login-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  margin-top: var(--space-6);
  font-size: 11.5px;
  color: var(--text-muted);
}
.login-footer-safe {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
}
.login-footer-copy {
  text-align: right;
}

/* ---------------------------------------------------------- 窄屏 */
@media (max-width: 1023px) {
  .login-page {
    display: block;
  }
  .login-frame {
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: auto minmax(0, 1fr);
    min-height: 100vh;
  }
  .login-visual {
    padding: var(--space-5) var(--space-5) var(--space-6);
    justify-content: flex-start;
  }
  .visual-brand {
    margin-bottom: 0;
  }
  .visual-kicker,
  .visual-title,
  .visual-subtitle,
  .visual-capabilities,
  .visual-stats {
    display: none;
  }
  .login-panel {
    border-left: none;
    border-top: 1px solid var(--border);
    padding: var(--space-6) var(--space-4);
  }
  .login-panel-inner {
    max-width: 420px;
  }
  .login-title {
    font-size: 28px;
  }
  .login-footer {
    flex-direction: column;
    align-items: center;
    gap: var(--space-2);
  }
  .login-footer-copy {
    text-align: center;
  }
}
</style>
