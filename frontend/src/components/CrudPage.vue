<script setup lang="ts">
/**
 * 通用 CRUD 页面。
 *
 * 由资源描述符驱动：搜索、表格、分页、新建、编辑、删除与自定义操作，
 * 新增一个标准资源只需写一份 `ResourceDef`。
 */
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import EmptyState from '@/components/EmptyState.vue'
import FormDialog from '@/components/FormDialog.vue'
import RowActions from '@/components/RowActions.vue'
import { createOne, deleteOne, fetchList, updateOne } from '@/api/resources'
import { hasPermission } from '@/utils/permission'
import type { ActionContext, ActionDef, ResourceDef } from '@/resources/types'
import {
  formatDate,
  formatDateTime,
  formatDuration,
  formatJson,
  formatMoney,
  formatPercent,
} from '@/utils/format'

const props = defineProps<{ def: ResourceDef }>()

const rows = ref<Record<string, unknown>[]>([])
const total = ref(0)
const loading = ref(false)
const page = ref(1)
const pageSize = ref(20)
const keyword = ref('')
/** 排序，格式 `字段:asc|desc`，与后端 `PageParams.sort` 对齐 */
const sort = ref<string | undefined>(undefined)

/** 主表单弹窗（新建 / 编辑） */
const formVisible = ref(false)
const formMode = ref<'create' | 'edit'>('create')
const formInitial = ref<Record<string, unknown>>({})
const formRef = ref<InstanceType<typeof FormDialog> | null>(null)

/** 额外弹窗的可见状态与触发行数据 */
const dialogState = ref<Record<string, { visible: boolean; row: Record<string, unknown> }>>({})

const canWrite = computed(
  () => !props.def.permission.write || hasPermission(props.def.permission.write),
)

const visibleDialogDefs = computed(() => props.def.dialogs ?? [])

/** 操作列宽度按按钮个数算，避免「重置密码」这类长文案被固定列截断。 */
const actionColumnWidth = computed(() => {
  const custom = props.def.rowActions?.length ?? 0
  const editable = props.def.editable !== false ? 64 : 0
  const deletable = props.def.deletable !== false ? 64 : 0
  return 100 + editable + deletable + custom * 76
})

/** 首屏加载时用骨架屏代替表格，避免转圈 */
const showSkeleton = computed(() => loading.value && rows.value.length === 0)

async function load(): Promise<void> {
  loading.value = true
  try {
    const data = await fetchList<Record<string, unknown>>(props.def.path, {
      page: page.value,
      page_size: pageSize.value,
      keyword: keyword.value || undefined,
      sort: sort.value ?? (props.def.defaultSort ? `${props.def.defaultSort}:desc` : undefined),
    })
    rows.value = data?.items ?? []
    total.value = data?.total ?? 0
  } catch {
    // 错误已由请求层提示；保留既有数据，页面继续可用
  } finally {
    loading.value = false
  }
}

onMounted(load)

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

function resetSearch(): void {
  keyword.value = ''
  page.value = 1
  void load()
}

function openCreate(): void {
  formMode.value = 'create'
  formInitial.value = {}
  formVisible.value = true
}

function openEdit(row: Record<string, unknown>): void {
  formMode.value = 'edit'
  formInitial.value = { ...row }
  formVisible.value = true
}

async function submitForm(values: Record<string, unknown>): Promise<void> {
  try {
    let result: unknown
    if (formMode.value === 'create') {
      result = await createOne(props.def.path, values)
      ElMessage.success('创建成功')
    } else {
      result = await updateOne(props.def.path, String(formInitial.value.id), values)
      ElMessage.success('保存成功')
    }
    props.def.afterSubmit?.(result, formMode.value)
    formVisible.value = false
    await load()
  } catch {
    // 错误已由请求层提示
  } finally {
    formRef.value?.finish()
  }
}

async function remove(row: Record<string, unknown>): Promise<void> {
  try {
    await ElMessageBox.confirm('删除后不可恢复，确认删除该记录吗？', '删除确认', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await deleteOne(props.def.path, String(row.id))
    ElMessage.success('删除成功')
    await load()
  } catch {
    // 错误已由请求层提示
  }
}

function openDialog(key: string, row: Record<string, unknown> = {}): void {
  dialogState.value = { ...dialogState.value, [key]: { visible: true, row } }
}

function closeDialog(key: string): void {
  const current = dialogState.value[key]
  dialogState.value = { ...dialogState.value, [key]: { visible: false, row: current?.row ?? {} } }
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
  const context: ActionContext = {
    row,
    reload: load,
    openDialog,
    closeDialog: () => closeDialog(action.dialog ?? ''),
  }
  if (action.handler) await action.handler(context)
}

function actionVisible(action: ActionDef, row: Record<string, unknown>): boolean {
  if (action.permission && !hasPermission(action.permission)) return false
  if (action.hidden && action.hidden(row)) return false
  return true
}

async function submitDialog(
  dialogKey: string,
  values: Record<string, unknown>,
): Promise<void> {
  const def = visibleDialogDefs.value.find((item) => item.key === dialogKey)
  if (!def) return
  const payload = def.transform ? def.transform(values) : values
  await def.onSubmit(payload, {
    row: dialogState.value[dialogKey]?.row ?? {},
    reload: load,
    openDialog,
    closeDialog: () => closeDialog(dialogKey),
  })
  closeDialog(dialogKey)
}

defineExpose({ reload: load })
</script>

<template>
  <div class="crud-page saas-card">
    <div class="crud-toolbar">
      <el-input
        v-model="keyword"
        class="crud-search"
        :placeholder="def.searchPlaceholder || '搜索关键字'"
        clearable
        @keyup.enter="search"
      />
      <el-button type="primary" plain @click="search">搜索</el-button>
      <el-button text @click="resetSearch">重置</el-button>
      <div class="crud-toolbar-right">
        <el-button
          v-for="action in def.toolbarActions ?? []"
          v-show="actionVisible(action, {})"
          :key="action.label"
          :type="action.type || 'default'"
          @click="action.dialog ? openDialog(action.dialog) : runAction(action, {})"
        >
          {{ action.label }}
        </el-button>
        <el-button v-if="def.creatable !== false && canWrite" type="primary" @click="openCreate">
          新建{{ def.title }}
        </el-button>
      </div>
    </div>

    <!-- 首屏骨架屏 -->
    <div v-if="showSkeleton" class="crud-skeleton">
      <el-skeleton v-for="index in 6" :key="index" animated>
        <template #template>
          <el-skeleton-item variant="text" style="width: 60%" />
        </template>
      </el-skeleton>
    </div>

    <el-table
      v-show="!showSkeleton"
      v-loading="loading"
      :data="rows"
      row-key="id"
      class="crud-table"
      @sort-change="handleSortChange"
    >
      <el-table-column
        v-for="column in def.columns"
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

      <el-table-column label="操作" :width="actionColumnWidth" fixed="right">
        <template #default="{ row }">
          <RowActions
            :row="row"
            :actions="def.rowActions ?? []"
            :editable="def.editable !== false"
            :deletable="def.deletable !== false"
            :can-write="canWrite"
            @edit="openEdit"
            @remove="remove"
            @run-action="(action, actionRow) => runAction(action, actionRow)"
          />
        </template>
      </el-table-column>

      <template #empty>
        <EmptyState
          :title="`暂无${def.title}数据`"
          description="可以新建一条记录，或调整筛选条件后重试。"
        >
          <template v-if="def.creatable !== false && canWrite" #action>
            <el-button type="primary" @click="openCreate">新建{{ def.title }}</el-button>
          </template>
        </EmptyState>
      </template>
    </el-table>

    <div class="crud-footer">
      <span class="crud-total">共 {{ total }} 条</span>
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

    <FormDialog
      ref="formRef"
      v-model="formVisible"
      :title="`${formMode === 'create' ? '新建' : '编辑'}${def.title}`"
      :fields="def.fields ?? []"
      :width="def.dialogWidth"
      :mode="formMode"
      :initial="formInitial"
      @submit="submitForm"
    />

    <FormDialog
      v-for="dialog in visibleDialogDefs"
      :key="dialog.key"
      :model-value="Boolean(dialogState[dialog.key]?.visible)"
      :title="dialog.title"
      :fields="dialog.fields"
      :initial="dialogState[dialog.key]?.row ?? {}"
      :width="dialog.width"
      :submit-text="dialog.submitText"
      @update:model-value="closeDialog(dialog.key)"
      @submit="(values) => submitDialog(dialog.key, values)"
    />
  </div>
</template>

<style scoped>
.crud-page {
  overflow: hidden;
}
.crud-toolbar {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-4) var(--space-5);
  border-bottom: 1px solid color-mix(in srgb, var(--border) 78%, transparent);
  flex-wrap: wrap;
}
.crud-search {
  width: 240px;
}
.crud-toolbar-right {
  margin-left: auto;
  display: flex;
  gap: var(--space-2);
}
.crud-table {
  width: 100%;
}
.crud-skeleton {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  padding: var(--space-5);
}
.crud-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  padding: var(--space-3) var(--space-5);
  border-top: 1px solid color-mix(in srgb, var(--border) 78%, transparent);
}
.crud-total {
  font-size: 12.5px;
  color: var(--text-muted);
}
</style>
