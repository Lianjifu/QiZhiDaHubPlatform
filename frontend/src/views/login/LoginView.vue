<script setup lang="ts">
/**
 * 登录页。
 *
 * 左右分栏：左侧是品牌视觉面板（网格图案 + 靛紫光晕 + 能力点文案），
 * 右侧是登录卡片与页脚。整页限宽居中，图案铺满视口，避免超宽屏出现大片空旷。
 *
 * 品牌信息（Logo、主色、登录背景、页脚）来自公开接口 `/public/brand`，
 * 拉取失败时回落到内置默认，不影响登录。
 */
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { fetchPublicBrand } from '@/api/public'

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

/** 页脚的安全提示图标（Element Plus 图标全局注册，这里按名字取） */
const footerIcon = 'Lock' 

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
const footerText = computed(() => brand.value.footer_text || '© 2026 企智搭 · 管理中枢')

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
})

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
  <div class="login-page" :style="brandStyle">
    <div class="login-frame">
      <!-- 左侧：品牌视觉面板 -->
      <section class="login-visual" :class="{ 'has-bg': !!brand.login_bg_url }"
        :style="brand.login_bg_url ? { '--login-bg': `url(${brand.login_bg_url})` } : undefined">
        <div class="login-visual-inner">
          <div class="visual-brand">
            <span class="visual-logo">
              <img
                v-if="logoUrl && !logoBroken"
                class="visual-logo-img"
                :src="logoUrl"
                alt="企智搭 · 管理中枢"
                @error="logoBroken = true"
              />
              <template v-else>企</template>
            </span>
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

      <!-- 右侧：登录卡片 + 页脚 -->
      <section class="login-panel">
        <div class="login-panel-main">
          <div class="login-card saas-card">
            <div class="login-brand">
              <span class="login-logo">
                <img
                  v-if="logoUrl && !logoBroken"
                  class="login-logo-img"
                  :src="logoUrl"
                  alt="企智搭 · 管理中枢"
                  @error="logoBroken = true"
                />
                <template v-else>企</template>
              </span>
              <div>
                <h1>企智搭 · 管理中枢</h1>
                <p>AI 网关控制面与统一治理底座</p>
              </div>
            </div>

            <el-form label-position="top" @submit.prevent="submit">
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

        <footer class="login-footer">
          <span class="login-footer-safe">
            <el-icon><component :is="footerIcon" /></el-icon>
            数据加密传输 · 统一身份认证
          </span>
          <span class="login-footer-copy">{{ footerText }}</span>
        </footer>
      </section>
    </div>
  </div>
</template>

<style scoped>
/* ---------------------------------------------------------- 页面骨架 */
.login-page {
  --login-frame: 1600px;
  --login-hero: 620px;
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
      760px 520px at calc(50% - var(--login-frame) / 2 + 140px) 6%,
      color-mix(in srgb, var(--brand) 14%, transparent),
      transparent 70%
    ),
    radial-gradient(
      640px 420px at calc(50% - var(--login-frame) / 2 + 520px) 86%,
      color-mix(in srgb, var(--purple) 12%, transparent),
      transparent 72%
    ),
    radial-gradient(
      720px 560px at calc(50% + var(--login-frame) / 2 - 220px) 18%,
      color-mix(in srgb, var(--brand) 10%, transparent),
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
    100% 100%,
    32px 32px,
    32px 32px;
}

/* 内容限宽居中，超宽屏两侧留出背景区 */
.login-frame {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: var(--login-frame);
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(560px, 640px);
}

/* ---------------------------------------------------------- 左侧视觉面板 */
.login-visual {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: flex-start;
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
  max-width: var(--login-hero);
  width: 100%;
  text-align: left;
}
.visual-brand {
  display: flex;
  align-items: center;
  justify-content: flex-start;
  gap: var(--space-3);
  margin-bottom: var(--space-6);
}
.visual-logo {
  width: 40px;
  height: 40px;
  border-radius: var(--radius-md);
  background: linear-gradient(135deg, var(--brand) 0%, var(--purple) 100%);
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 19px;
  font-weight: 650;
  overflow: hidden;
  box-shadow: 0 6px 16px color-mix(in srgb, var(--brand) 28%, transparent);
}
.visual-logo-img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}
.visual-brand-text {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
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
  font-size: clamp(30px, 2.4vw, 46px);
  text-align: left;
  line-height: 1.25;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--text);
}
.visual-subtitle {
  margin: var(--space-3) 0 0;
  font-size: clamp(13px, 0.95vw, 15px);
  line-height: 1.7;
  color: var(--text-secondary);
  max-width: 42ch;
  text-align: left;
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
  /* 左对齐版式：图标在左，文案在右 */
  flex-direction: row;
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
  align-items: flex-start;
  line-height: 1.5;
  text-align: left;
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
  justify-content: flex-start;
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

/* ---------------------------------------------------------- 右侧登录区 */
.login-panel {
  position: relative;
  display: flex;
  flex-direction: column;
  padding: var(--space-8) var(--space-8) var(--space-6);
  /* 不铺底色，让网格背景贯穿左右 */
  background: transparent;
  /* 与左栏之间的竖线分隔 */
  border-left: 1px solid var(--border);
}
/* 卡片在剩余空间里垂直居中，页脚永远贴底 */
.login-panel-main {
  flex: 1;
  display: flex;
  align-items: center;
}
.login-card {
  width: 100%;
  max-width: 520px;
  padding: var(--space-8);
  /* 卡片要盖住身后的网格线，保证表单可读 */
  background: color-mix(in srgb, var(--surface-1) 96%, transparent);
  border: 1px solid color-mix(in srgb, var(--border) 72%, transparent);
  border-radius: var(--radius-xl);
  box-shadow: var(--card-shadow);
  backdrop-filter: blur(var(--glass-blur));
  -webkit-backdrop-filter: blur(var(--glass-blur));
}
.login-brand {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  margin-bottom: var(--space-7);
}
.login-logo {
  width: 56px;
  height: 56px;
  border-radius: var(--radius-md);
  background: linear-gradient(135deg, var(--brand) 0%, var(--purple) 100%);
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 26px;
  font-weight: 650;
  overflow: hidden;
  box-shadow: 0 6px 16px color-mix(in srgb, var(--brand) 28%, transparent);
}
.login-logo-img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}
.login-brand h1 {
  margin: 0;
  font-size: 20px;
  font-weight: 650;
  color: var(--text);
}
.login-brand p {
  margin: 5px 0 0;
  font-size: 13px;
  color: var(--text-muted);
}
.login-submit {
  width: 100%;
  height: 52px;
  font-size: 16px;
  font-weight: 600;
}
/* 输入框与表单块放大，卡片体量更饱满 */
.login-card :deep(.el-input__wrapper) {
  height: 52px;
}
.login-card :deep(.el-input__inner) {
  font-size: 15px;
}
.login-card :deep(.el-form-item__label) {
  font-size: 13.5px;
  font-weight: 600;
}
.login-card :deep(.el-form-item) {
  margin-bottom: var(--space-6);
}
.login-tip {
  margin: var(--space-6) 0 0;
  text-align: center;
  font-size: 12.5px;
  color: var(--text-muted);
}

/* 页脚：安全说明 + 品牌版权 */
.login-footer {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  margin-top: var(--space-6);
  padding-top: var(--space-4);
  border-top: 1px solid var(--border);
  font-size: 12px;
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
  .visual-title,
  .visual-subtitle,
  .visual-highlights,
  .visual-tags {
    display: none;
  }
  .login-panel {
    border-left: none;
    border-top: 1px solid var(--border);
    padding: var(--space-5) var(--space-4) var(--space-6);
  }
  .login-card {
    max-width: 420px;
  }
  .login-footer {
    flex-direction: column;
    align-items: center;
    gap: var(--space-2);
    text-align: center;
  }
  .login-footer-copy {
    text-align: center;
  }
}
</style>
