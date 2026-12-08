<script setup lang="ts">
/** 页头：标题、一句说明与右侧操作区。 */
defineProps<{ title: string; description?: string }>()
</script>

<template>
  <header class="page-header">
    <div class="page-header-text">
      <h1>{{ title }}</h1>
      <p v-if="description">{{ description }}</p>
    </div>
    <div class="page-header-actions">
      <slot name="actions" />
    </div>
  </header>
</template>

<style scoped>
.page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-4);
  margin-bottom: var(--space-5);
}
.page-header-text h1 {
  margin: 0;
  font-size: 19px;
  font-weight: 650;
  letter-spacing: -0.01em;
  color: var(--text);
}
.page-header-text p {
  margin: 5px 0 0;
  color: var(--text-muted);
  font-size: 13px;
  max-width: 76ch;
}
.page-header-actions {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  flex: none;
  flex-wrap: wrap;
}
/* 窄屏：标题与操作区上下排，操作按钮可换行 */
@media (max-width: 767px) {
  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: var(--space-3);
  }
  .page-header-actions {
    width: 100%;
    justify-content: flex-start;
  }
}
</style>
