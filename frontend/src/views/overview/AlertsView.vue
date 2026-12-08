<script setup lang="ts">
/**
 * 异常与告警。
 *
 * 只读展示告警列表（分页 + 关键字），提供级别与状态筛选，
 * 行内可对告警执行「确认」与「静默」，操作前均有二次确认。
 */
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import PageHeader from '@/components/PageHeader.vue'
import { httpPage } from '@/api/client'
import { hasPermission } from '@/utils/permission'
import { formatDateTime } from '@/utils/format'
import {
  ALERT_STATUS_OPTIONS,
  SEVERITY_OPTIONS,
  alertsResource,
  type AlertItem,
} from '@/resources/overview'
import type { ActionDef } from '@/resources/types'

const rows = ref<AlertItem[]>([])
const total = ref(0)
const loading = ref(false)
const page = ref(1)
const pageSize = ref(20)
const keyword = ref('')
/** 状态筛选（后端列表接口暂无状态过滤参数，仅作用于当前页）。 */
const statusFilter = ref('')
/** 级别筛选（同上，仅作用于当前页）。 */
const severityFilter = ref('')

const columns = alertsResource.columns
const rowActions = alertsResource.rowActions ?? []

async function load(): Promise<void> {
  loading.value = true
  try {
    const data = await httpPage<AlertItem>(alertsResource.path, {
      page: page.value,
      page_size: pageSize.value,
      keyword: keyword.value || undefined,
      sort: 'triggered_at:desc',
    })
    rows.value = data.items ?? []
    total.value = data.total ?? 0
  } catch {
    // 错误已由请求层提示
  } finally {
    loading.value = false
  }
}

onMounted(load)

/** 当前页经过状态与级别筛选后的告警。 */
const visibleRows = computed<AlertItem[]>(() =>
  rows.value.filter((row) => {
    if (statusFilter.value && row.status !== statusFilter.value) return false
    if (severityFilter.value && row.severity !== severityFilter.value) return false
    return true
  }),
)

function search(): void {
  page.value = 1
  void load()
}

function resetFilters(): void {
  keyword.value = ''
  statusFilter.value = ''
  severityFilter.value = ''
  page.value = 1
  void load()
}

function actionVisible(action: ActionDef, row: Record<string, unknown>): boolean {
  if (action.permission && !hasPermission(action.permission)) return false
  if (action.hidden && action.hidden(row)) return false
  return true
}

async function runAction(action: ActionDef, row: Record<string, unknown>): Promise<void> {
  if (action.confirm) {
    try {
      await ElMessageBox.confirm(action.confirm, '操作确认', {
        type: 'warning',
        confirmButtonText: '确定',
        cancelButtonText: '取消',
      })
    } catch {
      return
    }
  }
  if (!action.handler) return
  try {
    await action.handler({
      row,
      reload: load,
      openDialog: () => undefined,
      closeDialog: () => undefined,
    })
    ElMessage.success('操作成功')
  } catch {
    // 错误已由请求层提示
  }
}
</script>

<template>
  <div>
    <PageHeader title="异常与告警" description="查看平台告警并对告警进行确认或静默处理" />

    <el-card shadow="never" class="alerts-card">
      <div class="alerts-toolbar">
        <el-input
          v-model="keyword"
          class="alerts-search"
          :placeholder="alertsResource.searchPlaceholder"
          clearable
          @keyup.enter="search"
        />
        <el-select v-model="severityFilter" class="alerts-filter" placeholder="告警级别" clearable>
          <el-option
            v-for="item in SEVERITY_OPTIONS"
            :key="item.value"
            :label="item.label"
            :value="item.value"
          />
        </el-select>
        <el-select v-model="statusFilter" class="alerts-filter" placeholder="告警状态" clearable>
          <el-option
            v-for="item in ALERT_STATUS_OPTIONS"
            :key="item.value"
            :label="item.label"
            :value="item.value"
          />
        </el-select>
        <el-button type="primary" @click="search">搜索</el-button>
        <el-button @click="resetFilters">重置</el-button>
        <el-button link type="primary" @click="load">刷新</el-button>
        <span class="alerts-tip">
          级别与状态筛选仅作用于当前页（{{ visibleRows.length }} / {{ rows.length }} 条）
        </span>
      </div>

      <el-table v-loading="loading" :data="visibleRows" border stripe row-key="id">
        <el-table-column
          v-for="column in columns"
          :key="column.prop"
          :prop="column.prop"
          :label="column.label"
          :width="column.width"
          :min-width="column.minWidth"
          :show-overflow-tooltip="column.showOverflowTooltip !== false"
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
            <span v-else-if="column.type === 'number'">{{ row[column.prop] ?? '-' }}</span>
            <span v-else-if="column.formatter">{{ column.formatter(row) }}</span>
            <span v-else>{{ row[column.prop] ?? '-' }}</span>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button
              v-for="action in rowActions"
              v-show="actionVisible(action, row)"
              :key="action.label"
              link
              :type="action.type || 'primary'"
              @click="runAction(action, row)"
            >
              {{ action.label }}
            </el-button>
            <span v-if="!rowActions.some((action) => actionVisible(action, row))">-</span>
          </template>
        </el-table-column>

        <template #empty>
          <el-empty description="暂无告警数据" />
        </template>
      </el-table>

      <div class="alerts-pagination">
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
    </el-card>
  </div>
</template>

<style scoped>
.alerts-card {
  background: var(--el-bg-color);
  border-radius: 8px;
}
.alerts-toolbar {
  display: flex;
  gap: 8px;
  align-items: center;
  flex-wrap: wrap;
  margin-bottom: 12px;
}
.alerts-search {
  width: 260px;
}
.alerts-filter {
  width: 140px;
}
.alerts-tip {
  margin-left: auto;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}
.alerts-pagination {
  display: flex;
  justify-content: flex-end;
  margin-top: 12px;
}
</style>
