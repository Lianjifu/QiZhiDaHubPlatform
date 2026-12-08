<script setup lang="ts">
/** 指标卡：标签在上、数值突出、辅助说明在下；悬停时投影加深。 */
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    label: string
    value: string | number
    hint?: string
    tone?: 'default' | 'success' | 'warning' | 'danger'
    icon?: string
  }>(),
  { tone: 'default', hint: '', icon: '' },
)

const toneClass = computed(() => `stat-card--${props.tone}`)
</script>

<template>
  <div class="stat-card saas-card" :class="toneClass">
    <div class="stat-head">
      <span class="stat-label">{{ label }}</span>
      <span v-if="icon" class="stat-icon">
        <el-icon><component :is="icon" /></el-icon>
      </span>
    </div>
    <div class="stat-value">{{ value }}</div>
    <div v-if="hint" class="stat-hint">{{ hint }}</div>
  </div>
</template>

<style scoped>
.stat-card {
  padding: var(--space-4) var(--space-5);
}
.stat-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
}
.stat-label {
  font-size: 12.5px;
  color: var(--text-muted);
}
.stat-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 26px;
  height: 26px;
  border-radius: var(--radius-md);
  background: var(--brand-light);
  color: var(--brand);
  font-size: 14px;
}
.stat-value {
  margin-top: var(--space-2);
  font-size: 26px;
  font-weight: 650;
  line-height: 1.2;
  letter-spacing: -0.02em;
  color: var(--text);
  font-variant-numeric: tabular-nums;
}
.stat-hint {
  margin-top: 5px;
  font-size: 12px;
  color: var(--text-muted);
}
.stat-card--success .stat-icon {
  background: var(--success-bg);
  color: var(--success);
}
.stat-card--success .stat-value {
  color: var(--success);
}
.stat-card--warning .stat-icon {
  background: var(--warning-bg);
  color: var(--warning);
}
.stat-card--warning .stat-value {
  color: var(--warning);
}
.stat-card--danger .stat-icon {
  background: var(--danger-bg);
  color: var(--danger);
}
.stat-card--danger .stat-value {
  color: var(--danger);
}
</style>
