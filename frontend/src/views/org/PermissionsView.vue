<script setup lang="ts">
/** 权限点码表：只读。后端返回全量数组，这里做前端过滤。 */
import { computed, onMounted, ref } from 'vue'
import EmptyState from '@/components/EmptyState.vue'
import PageHeader from '@/components/PageHeader.vue'
import { httpGet } from '@/api/client'
import { permissionsResource } from '@/resources/org'

interface PermissionItem {
  id: string
  code: string
  name: string
  module: string
  description: string | null
}

const rows = ref<PermissionItem[]>([])
const loading = ref(false)
const keyword = ref('')

const filtered = computed(() => {
  const key = keyword.value.trim().toLowerCase()
  if (!key) return rows.value
  return rows.value.filter(
    (item) =>
      item.code.toLowerCase().includes(key) ||
      item.name.toLowerCase().includes(key) ||
      item.module.toLowerCase().includes(key),
  )
})

async function load(): Promise<void> {
  loading.value = true
  try {
    rows.value = (await httpGet<PermissionItem[]>(permissionsResource.path)) ?? []
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  load().catch(() => undefined)
})
</script>

<template>
  <div>
    <PageHeader title="权限点码表" description="控制面的权限来源，角色通过绑定权限点获得能力" />
    <div class="permission-page saas-card">
      <div class="permission-toolbar">
        <el-input
          v-model="keyword"
          class="permission-search"
          placeholder="搜索权限码 / 名称 / 模块"
          clearable
        />
        <el-button type="primary" @click="load">刷新</el-button>
        <span class="permission-count">共 {{ filtered.length }} 个权限点</span>
      </div>

      <el-table v-loading="loading" :data="filtered" row-key="id">
        <el-table-column
          v-for="column in permissionsResource.columns"
          :key="column.prop"
          :prop="column.prop"
          :label="column.label"
          :width="column.width"
          :min-width="column.minWidth"
          show-overflow-tooltip
        >
          <template #default="{ row }">{{ row[column.prop] ?? '-' }}</template>
        </el-table-column>
        <template #empty>
          <EmptyState title="暂无权限点" description="权限点由后端内置，刷新后仍为空说明服务未初始化。" />
        </template>
      </el-table>
    </div>
  </div>
</template>

<style scoped>
.permission-page {
  overflow: hidden;
}
.permission-toolbar {
  display: flex;
  gap: var(--space-2);
  align-items: center;
  padding: var(--space-4) var(--space-5);
  border-bottom: 1px solid color-mix(in srgb, var(--border) 78%, transparent);
}
.permission-search {
  width: 280px;
}
.permission-count {
  margin-left: auto;
  color: var(--text-muted);
  font-size: 12.5px;
}
</style>
