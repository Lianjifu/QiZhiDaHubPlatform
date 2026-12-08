<script setup lang="ts">
/**
 * 站内通知。
 *
 * 成员收件箱：只读展示发给自己与面向全员的通知，未读加高亮，
 * 支持单条「标记已读」与「全部标记已读」，顶部展示未读数量。
 */
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import EmptyState from '@/components/EmptyState.vue'
import PageHeader from '@/components/PageHeader.vue'
import { httpGet, httpPage, httpPost } from '@/api/client'
import { formatDateTime } from '@/utils/format'
import {
  NOTIFICATION_CATEGORY_DICT,
  NOTIFICATION_LEVEL_DICT,
  notificationsResource,
} from '@/resources/support'

const rows = ref<Record<string, unknown>[]>([])
const total = ref(0)
const loading = ref(false)
const page = ref(1)
const pageSize = ref(20)
const keyword = ref('')
/** 未读通知数，来自 /support/notifications/unread-count。 */
const unreadCount = ref(0)

const columns = notificationsResource.columns ?? []

async function load(): Promise<void> {
  loading.value = true
  try {
    const data = await httpPage<Record<string, unknown>>(notificationsResource.path, {
      page: page.value,
      page_size: pageSize.value,
      keyword: keyword.value || undefined,
    })
    rows.value = data.items ?? []
    total.value = data.total ?? 0
  } catch {
    // 错误已由请求层提示
  } finally {
    loading.value = false
  }
}

async function loadUnreadCount(): Promise<void> {
  try {
    const data = await httpGet<{ count?: number }>('/support/notifications/unread-count')
    unreadCount.value = data.count ?? 0
  } catch {
    // 错误已由请求层提示
  }
}

onMounted(() => {
  void load()
  void loadUnreadCount()
})

function search(): void {
  page.value = 1
  void load()
}

function resetSearch(): void {
  keyword.value = ''
  page.value = 1
  void load()
}

/** 未读行高亮。 */
function rowClassName({ row }: { row: Record<string, unknown> }): string {
  return row.is_read ? '' : 'notification-row--unread'
}

async function markRead(row: Record<string, unknown>): Promise<void> {
  await httpPost(`/support/notifications/${row.id}/read`)
  ElMessage.success('已标记为已读')
  await load()
  await loadUnreadCount()
}

async function markAllRead(): Promise<void> {
  try {
    await ElMessageBox.confirm('确认将全部未读通知标记为已读吗？', '全部标记已读', {
      type: 'warning',
      confirmButtonText: '标记已读',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  const data = await httpPost<{ count?: number }>('/support/notifications/read-all')
  ElMessage.success(`已标记 ${data.count ?? 0} 条通知为已读`)
  await load()
  await loadUnreadCount()
}
</script>

<template>
  <div>
    <PageHeader title="站内通知" description="告警、公告、订阅与账单事件的个人收件箱">
      <template #actions>
        <el-tag :type="unreadCount > 0 ? 'danger' : 'info'" effect="dark" size="large">
          未读 {{ unreadCount }} 条
        </el-tag>
        <el-button type="primary" :disabled="unreadCount === 0" @click="markAllRead">
          全部标记已读
        </el-button>
      </template>
    </PageHeader>

    <div class="notification-card saas-card">
      <div class="notification-toolbar">
        <el-input
          v-model="keyword"
          class="notification-search"
          placeholder="搜索通知标题"
          clearable
          @keyup.enter="search"
        />
        <el-button type="primary" @click="search">搜索</el-button>
        <el-button @click="resetSearch">重置</el-button>
      </div>

      <el-table
        v-loading="loading"
        :data="rows"
        row-key="id"
        class="notification-grid"
        :row-class-name="rowClassName"
      >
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
              v-if="column.prop === 'category'"
              :type="(NOTIFICATION_CATEGORY_DICT[String(row[column.prop])]?.color ?? 'info') as never"
              disable-transitions
            >
              {{ NOTIFICATION_CATEGORY_DICT[String(row[column.prop])]?.label ?? row[column.prop] ?? '-' }}
            </el-tag>
            <el-tag
              v-else-if="column.prop === 'level'"
              :type="(NOTIFICATION_LEVEL_DICT[String(row[column.prop])]?.color ?? 'info') as never"
              disable-transitions
            >
              {{ NOTIFICATION_LEVEL_DICT[String(row[column.prop])]?.label ?? row[column.prop] ?? '-' }}
            </el-tag>
            <span v-else-if="column.type === 'datetime'">{{
              formatDateTime(row[column.prop] as string)
            }}</span>
            <span v-else-if="column.type === 'bool'">
              {{ row[column.prop] ? '已读' : '未读' }}
            </span>
            <span v-else>{{ row[column.prop] ?? '-' }}</span>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="130" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="!row.is_read"
              link
              type="primary"
              @click="markRead(row)"
            >
              标记已读
            </el-button>
            <span v-else>-</span>
          </template>
        </el-table-column>

        <template #empty>
          <EmptyState title="暂无通知" description="新的告警、公告与账单事件会出现在这里。" />
        </template>
      </el-table>

      <div class="notification-pagination">
        <span class="notification-total">共 {{ total }} 条</span>
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50, 100]"
          layout="sizes, prev, pager, next, jumper"
          @current-change="load"
          @size-change="search"
        />
      </div>
    </div>
  </div>
</template>

<style scoped>
.notification-card {
  overflow: hidden;
}
.notification-toolbar {
  display: flex;
  gap: var(--space-2);
  align-items: center;
  padding: var(--space-4) var(--space-5);
  border-bottom: 1px solid color-mix(in srgb, var(--border) 78%, transparent);
}
.notification-search {
  width: 260px;
}
.notification-pagination {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  padding: var(--space-3) var(--space-5);
  border-top: 1px solid color-mix(in srgb, var(--border) 78%, transparent);
}
.notification-total {
  font-size: 12.5px;
  color: var(--text-muted);
}
:deep(.notification-row--unread) {
  background: var(--el-color-warning-light-9) !important;
  font-weight: 500;
}
</style>
