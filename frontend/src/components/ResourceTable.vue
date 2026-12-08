<script setup lang="ts">
/** 只读列表：审计日志、调用明细、权限码表等无写入语义的资源。 */
import { onMounted, ref, watch } from 'vue'
import { fetchList } from '@/api/resources'
import {
  formatDate,
  formatDateTime,
  formatDuration,
  formatJson,
  formatMoney,
  formatPercent,
} from '@/utils/format'
import type { ColumnDef } from '@/resources/types'

const props = withDefaults(
  defineProps<{
    path: string
    columns: ColumnDef[]
    /** 额外的固定查询参数 */
    params?: Record<string, unknown>
    showSearch?: boolean
    searchPlaceholder?: string
  }>(),
  { params: () => ({}), showSearch: true, searchPlaceholder: '搜索关键字' },
)

const rows = ref<Record<string, unknown>[]>([])
const total = ref(0)
const loading = ref(false)
const page = ref(1)
const pageSize = ref(20)
const keyword = ref('')
/** 排序，格式 `字段:asc|desc`，与后端 `PageParams.sort` 对齐 */
const sort = ref<string | undefined>(undefined)

async function load(): Promise<void> {
  loading.value = true
  try {
    const data = await fetchList<Record<string, unknown>>(props.path, {
      ...props.params,
      page: page.value,
      page_size: pageSize.value,
      keyword: keyword.value || undefined,
      sort: sort.value,
    })
    rows.value = data.items ?? []
    total.value = data.total ?? 0
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch(
  () => props.params,
  () => {
    page.value = 1
    void load()
  },
  { deep: true },
)

function search(): void {
  page.value = 1
  void load()
}

/** 表头排序交给后端，前端不自行排序。 */
function handleSortChange(payload: { prop: string | null; order: string | null }): void {
  // Element Plus 的方向是 ascending / descending，后端只认 asc / desc
  const direction =
    payload.order === 'ascending' ? 'asc' : payload.order === 'descending' ? 'desc' : null
  sort.value = payload.prop && direction ? `${payload.prop}:${direction}` : undefined
  page.value = 1
  void load()
}
</script>

<template>
  <div class="resource-table">
    <div v-if="showSearch" class="resource-toolbar">
      <el-input
        v-model="keyword"
        class="resource-search"
        :placeholder="searchPlaceholder"
        clearable
        @keyup.enter="search"
      />
      <el-button type="primary" @click="search">搜索</el-button>
    </div>

    <el-table
      v-loading="loading"
      :data="rows"
      border
      stripe
      row-key="id"
      @sort-change="handleSortChange"
    >
      <el-table-column
        v-for="column in columns"
        :key="column.prop"
        :prop="column.prop"
        :label="column.label"
        :width="column.width"
        :min-width="column.minWidth"
        :show-overflow-tooltip="column.showOverflowTooltip !== false"
        :sortable="column.sortable === false ? false : 'custom'"
      >
        <template #default="{ row }">
          <el-tag
            v-if="column.type === 'tag'"
            :type="(column.dict?.[String(row[column.prop])]?.color ?? 'info') as never"
            disable-transitions
          >
            {{ column.dict?.[String(row[column.prop])]?.label ?? row[column.prop] ?? '-' }}
          </el-tag>
          <span v-else-if="column.type === 'datetime'">{{
            formatDateTime(row[column.prop] as string)
          }}</span>
          <span v-else-if="column.type === 'date'">{{ formatDate(row[column.prop] as string) }}</span>
          <span v-else-if="column.type === 'money'">{{ formatMoney(row[column.prop] as number) }}</span>
          <span v-else-if="column.type === 'number'">{{ row[column.prop] ?? '-' }}</span>
          <span v-else-if="column.type === 'bool'">{{ row[column.prop] ? '是' : '否' }}</span>
          <span v-else-if="column.type === 'json'">{{ formatJson(row[column.prop] as never) }}</span>
          <span v-else-if="column.type === 'duration'">{{
            formatDuration(row[column.prop] as number)
          }}</span>
          <span v-else-if="column.type === 'percent'">{{
            formatPercent(row[column.prop] as number)
          }}</span>
          <span v-else-if="column.formatter">{{ column.formatter(row) }}</span>
          <span v-else>{{ row[column.prop] ?? '-' }}</span>
        </template>
      </el-table-column>
      <template #empty>
        <el-empty description="暂无数据" />
      </template>
    </el-table>

    <div class="resource-pagination">
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next, jumper"
        @current-change="load"
        @size-change="search"
      />
    </div>
  </div>
</template>

<style scoped>
.resource-table {
  background: var(--el-bg-color);
  border-radius: 8px;
  padding: 16px;
}
.resource-toolbar {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}
.resource-search {
  width: 260px;
}
.resource-pagination {
  display: flex;
  justify-content: flex-end;
  margin-top: 12px;
}
</style>
