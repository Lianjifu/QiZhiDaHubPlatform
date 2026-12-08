<script setup lang="ts">
/** 空态：一句业务化说明 + 可执行的下一步。 */
withDefaults(
  defineProps<{
    title?: string
    description?: string
    icon?: string
  }>(),
  { title: '暂无数据', description: '', icon: 'DocumentDelete' },
)
</script>

<template>
  <div class="empty-state">
    <span class="empty-icon">
      <el-icon><component :is="icon" /></el-icon>
    </span>
    <div class="empty-title">{{ title }}</div>
    <p v-if="description" class="empty-description">{{ description }}</p>
    <div v-if="$slots.action" class="empty-action">
      <slot name="action" />
    </div>
  </div>
</template>

<style scoped>
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-8) var(--space-4);
  text-align: center;
}
.empty-icon {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: var(--surface-2);
  color: var(--text-muted);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  margin-bottom: var(--space-1);
}
.empty-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
}
.empty-description {
  margin: 0;
  font-size: 13px;
  color: var(--text-muted);
  max-width: 46ch;
}
.empty-action {
  margin-top: var(--space-3);
}
</style>
