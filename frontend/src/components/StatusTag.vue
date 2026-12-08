<script setup lang="ts">
/** 状态胶囊：淡底 + 同色系文字。 */
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    label: string
    tone?: 'brand' | 'success' | 'warning' | 'danger' | 'info' | 'purple' | 'neutral'
  }>(),
  { tone: 'neutral' },
)

const toneClass = computed(() => `status-tag--${props.tone}`)
</script>

<template>
  <span class="status-tag" :class="toneClass">{{ label }}</span>
</template>

<style scoped>
.status-tag {
  display: inline-flex;
  align-items: center;
  height: 21px;
  padding: 0 9px;
  border-radius: var(--radius-full);
  font-size: 12px;
  font-weight: 550;
  line-height: 1;
  white-space: nowrap;
}
.status-tag--brand {
  background: var(--brand-light);
  color: var(--brand-hover);
}
.status-tag--success {
  background: var(--success-bg);
  color: var(--success-fg);
}
.status-tag--warning {
  background: var(--warning-bg);
  color: var(--warning-fg);
}
.status-tag--danger {
  background: var(--danger-bg);
  color: var(--danger-fg);
}
.status-tag--info {
  background: var(--info-bg);
  color: var(--info-fg);
}
.status-tag--purple {
  background: var(--purple-bg);
  color: var(--purple-fg);
}
.status-tag--neutral {
  background: var(--surface-3);
  color: var(--text-secondary);
}
</style>
