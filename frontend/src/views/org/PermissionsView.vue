<script setup lang="ts">
/** 权限点码表：只读。后端返回全量数组，这里做前端过滤。 */
import { computed, onMounted, ref } from 'vue'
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
    <div class="permission-page">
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

      <el-table v-loading="loading" :data="filtered" border stripe row-key="id">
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
          <el-empty description="暂无权限点" />
        </template>
      </el-table>
    </div>
  </div>
</template>

<style scoped>
.permission-page {
  background: var(--el-bg-color);
  border-radius: 8px;
  padding: 16px;
}
.permission-toolbar {
  display: flex;
  gap: 8px;
  align-items: center;
  margin-bottom: 12px;
}
.permission-search {
  width: 280px;
}
.permission-count {
  margin-left: auto;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
</style>
