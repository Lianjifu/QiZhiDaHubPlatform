<script setup lang="ts">
/**
 * 品牌与界面定制。
 *
 * 组织级单例配置：GET 一次拿到当前配置，编辑后整条 PUT 保存。
 */
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import PageHeader from '@/components/PageHeader.vue'
import { httpGet, httpPut } from '@/api/client'
import { hasPermission } from '@/utils/permission'

interface BrandSetting {
  id?: string
  logo_url?: string | null
  favicon_url?: string | null
  primary_color?: string | null
  login_bg_url?: string | null
  custom_css?: string | null
  custom_js?: string | null
  footer_text?: string | null
  theme?: string | null
  extra?: Record<string, unknown> | null
  updated_at?: string | null
}

const THEME_OPTIONS = [
  { label: '跟随系统', value: 'auto' },
  { label: '浅色', value: 'light' },
  { label: '深色', value: 'dark' },
]

/** 表单里的所有字段都以文本持有，保存时再转成后端需要的类型。 */
const form = reactive({
  logo_url: '',
  favicon_url: '',
  primary_color: '',
  login_bg_url: '',
  custom_css: '',
  custom_js: '',
  footer_text: '',
  theme: 'auto',
  extra: '',
})

const loading = ref(false)
const saving = ref(false)

const canWrite = computed(() => hasPermission('system:brand:write'))

/** 预览用的主色，空值时回落到平台默认主色。 */
const previewColor = computed(() => form.primary_color || '#409eff')

function apply(setting: BrandSetting): void {
  form.logo_url = setting.logo_url ?? ''
  form.favicon_url = setting.favicon_url ?? ''
  form.primary_color = setting.primary_color ?? ''
  form.login_bg_url = setting.login_bg_url ?? ''
  form.custom_css = setting.custom_css ?? ''
  form.custom_js = setting.custom_js ?? ''
  form.footer_text = setting.footer_text ?? ''
  form.theme = setting.theme ?? 'auto'
  form.extra = setting.extra ? JSON.stringify(setting.extra, null, 2) : ''
}

async function load(): Promise<void> {
  loading.value = true
  try {
    apply(await httpGet<BrandSetting>('/system/brand-settings'))
  } finally {
    loading.value = false
  }
}

onMounted(load)

/** 空串统一转成 null，避免把空字符串写进配置。 */
function text(value: string): string | null {
  const trimmed = value.trim()
  return trimmed === '' ? null : trimmed
}

/** 扩展配置需要能解析成 JSON 对象才允许保存。 */
function parseExtra(value: string): Record<string, unknown> | null | undefined {
  const trimmed = value.trim()
  if (!trimmed) return null
  try {
    const parsed = JSON.parse(trimmed) as unknown
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      ElMessage.warning('「扩展配置」必须是 JSON 对象')
      return undefined
    }
    return parsed as Record<string, unknown>
  } catch {
    ElMessage.warning('「扩展配置」不是合法的 JSON')
    return undefined
  }
}

async function save(): Promise<void> {
  const extra = parseExtra(form.extra)
  if (extra === undefined) return
  saving.value = true
  try {
    apply(
      await httpPut<BrandSetting>('/system/brand-settings', {
        logo_url: text(form.logo_url),
        favicon_url: text(form.favicon_url),
        primary_color: text(form.primary_color),
        login_bg_url: text(form.login_bg_url),
        custom_css: text(form.custom_css),
        custom_js: text(form.custom_js),
        footer_text: text(form.footer_text),
        theme: text(form.theme) ?? 'auto',
        extra,
      }),
    )
    ElMessage.success('品牌配置已保存')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div>
    <PageHeader title="品牌与界面" description="定制组织级的品牌标识、主色与登录页样式">
      <template #actions>
        <el-button type="primary" :loading="saving" :disabled="!canWrite" @click="save">
          保存配置
        </el-button>
      </template>
    </PageHeader>

    <div v-loading="loading" class="brand-layout">
      <el-card shadow="never" class="brand-form-card">
        <el-form label-width="120px" label-position="left">
          <el-form-item label="Logo 地址">
            <el-input
              v-model="form.logo_url"
              placeholder="https://example.com/logo.png"
              clearable
              :disabled="!canWrite"
            />
          </el-form-item>
          <el-form-item label="站点图标地址">
            <el-input
              v-model="form.favicon_url"
              placeholder="https://example.com/favicon.ico"
              clearable
              :disabled="!canWrite"
            />
          </el-form-item>
          <el-form-item label="主色">
            <div class="brand-color-row">
              <el-color-picker v-model="form.primary_color" :disabled="!canWrite" />
              <el-input
                v-model="form.primary_color"
                placeholder="#409eff"
                clearable
                :disabled="!canWrite"
              />
            </div>
          </el-form-item>
          <el-form-item label="登录页背景图">
            <el-input
              v-model="form.login_bg_url"
              placeholder="https://example.com/login-bg.png"
              clearable
              :disabled="!canWrite"
            />
          </el-form-item>
          <el-form-item label="界面主题">
            <el-select
              v-model="form.theme"
              placeholder="跟随系统"
              class="brand-select"
              :disabled="!canWrite"
            >
              <el-option
                v-for="option in THEME_OPTIONS"
                :key="option.value"
                :label="option.label"
                :value="option.value"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="页脚文案">
            <el-input
              v-model="form.footer_text"
              placeholder="如：企智搭 · 内部系统"
              clearable
              :disabled="!canWrite"
            />
          </el-form-item>
          <el-form-item label="自定义 CSS">
            <el-input
              v-model="form.custom_css"
              type="textarea"
              :rows="4"
              placeholder="追加到页面底部的样式"
              :disabled="!canWrite"
            />
          </el-form-item>
          <el-form-item label="自定义 JS">
            <el-input
              v-model="form.custom_js"
              type="textarea"
              :rows="4"
              placeholder="追加到页面底部的脚本"
              :disabled="!canWrite"
            />
          </el-form-item>
          <el-form-item label="扩展配置">
            <el-input
              v-model="form.extra"
              type="textarea"
              :rows="4"
              placeholder="JSON 对象，如 {&quot;tenant&quot;:&quot;default&quot;}"
              :disabled="!canWrite"
            />
          </el-form-item>
        </el-form>
      </el-card>

      <el-card shadow="never" class="brand-preview-card">
        <template #header>效果预览</template>
        <div class="brand-preview">
          <div class="brand-preview-logo">
            <img
              v-if="form.logo_url"
              :src="form.logo_url"
              alt="Logo"
              class="brand-preview-logo-img"
            />
            <span v-else class="brand-preview-logo-text">Logo</span>
          </div>
          <div class="brand-preview-title">控制台标题</div>
          <div class="brand-preview-body">
            <div class="brand-preview-bar" :style="{ background: previewColor }" />
            <div class="brand-preview-bar brand-preview-bar--short" />
            <div class="brand-preview-bar" />
          </div>
          <div class="brand-preview-footer">
            {{ form.footer_text || '（未设置页脚文案）' }}
          </div>
        </div>
        <p class="brand-preview-tip">预览仅用于确认配置内容，实际生效需刷新页面。</p>
      </el-card>
    </div>
  </div>
</template>

<style scoped>
.brand-layout {
  display: flex;
  gap: 16px;
  align-items: flex-start;
  flex-wrap: wrap;
}
.brand-form-card {
  flex: 1 1 520px;
  /* 窄屏不写死最小宽度，让两栏自然堆叠 */
  min-width: 0;
}
.brand-preview-card {
  flex: 0 1 320px;
  min-width: 0;
}
@media (max-width: 767px) {
  .brand-form-card,
  .brand-preview-card {
    flex: 1 1 100%;
  }
}
.brand-color-row {
  display: flex;
  gap: 8px;
  width: 100%;
}
.brand-select {
  width: 100%;
}
.brand-preview {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  padding: 16px;
  background: var(--el-fill-color-lighter);
}
.brand-preview-logo {
  height: 48px;
  display: flex;
  align-items: center;
}
.brand-preview-logo-img {
  max-height: 40px;
  max-width: 160px;
  object-fit: contain;
}
.brand-preview-logo-text {
  font-size: 18px;
  font-weight: 600;
}
.brand-preview-title {
  margin: 12px 0;
  font-size: 15px;
  font-weight: 600;
}
.brand-preview-body {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.brand-preview-bar {
  height: 12px;
  border-radius: 6px;
  opacity: 0.85;
}
.brand-preview-bar--short {
  width: 60%;
  opacity: 0.4;
}
.brand-preview-footer {
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid var(--el-border-color-lighter);
  color: var(--el-text-color-secondary);
  font-size: 12px;
}
.brand-preview-tip {
  margin: 12px 0 0;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}
</style>
