<script setup lang="ts">
/** 总览指标卡。 */
defineProps<{
  label: string
  value: string | number
  hint?: string
  tone?: 'default' | 'success' | 'warning' | 'danger'
}>()
</script>

<template>
  <div class="stat-card" :class="`stat-card--${tone ?? 'default'}`">
    <div class="stat-label">{{ label }}</div>
    <div class="stat-value">{{ value }}</div>
    <div v-if="hint" class="stat-hint">{{ hint }}</div>
  </div>
</template>

<style scoped>
.stat-card {
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-left: 3px solid var(--el-color-primary);
  border-radius: 8px;
  padding: 16px 18px;
}
.stat-card--success {
  border-left-color: var(--el-color-success);
}
.stat-card--warning {
  border-left-color: var(--el-color-warning);
}
.stat-card--danger {
  border-left-color: var(--el-color-danger);
}
.stat-label {
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
.stat-value {
  font-size: 26px;
  font-weight: 600;
  margin-top: 6px;
  line-height: 1.2;
}
.stat-hint {
  color: var(--el-text-color-secondary);
  font-size: 12px;
  margin-top: 6px;
}
</style>
