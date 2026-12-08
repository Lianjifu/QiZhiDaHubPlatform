<script setup lang="ts">
/**
 * 行内操作按钮组。
 *
 * 单独抽成子组件，而不是直接写在表格列插槽里：Element Plus 的列插槽在定义阶段
 * 会先用空行渲染一次，Vue 3.5 的列表缓存会让插槽内 v-for 生成的按钮闭包一直
 * 持有那个空行，点击时取不到行数据。放进子组件后每行各有一个实例，缓存互不影响。
 */
import { hasPermission } from '@/utils/permission'
import type { ActionDef } from '@/resources/types'

const props = withDefaults(
  defineProps<{
    row: Record<string, unknown>
    /** 资源自定义的行内操作 */
    actions?: ActionDef[]
    /** 是否提供「编辑」入口 */
    editable?: boolean
    /** 是否提供「删除」入口 */
    deletable?: boolean
    /** 当前用户是否有写权限 */
    canWrite?: boolean
    /** 没有可用操作时的占位 */
    emptyText?: string
  }>(),
  {
    actions: () => [],
    editable: false,
    deletable: false,
    canWrite: false,
    emptyText: '-',
  },
)

const emit = defineEmits<{
  (event: 'edit', row: Record<string, unknown>): void
  (event: 'remove', row: Record<string, unknown>): void
  (event: 'run-action', action: ActionDef, row: Record<string, unknown>): void
}>()

/** 权限点与业务条件都满足才显示。 */
function actionVisible(action: ActionDef): boolean {
  if (action.permission && !hasPermission(action.permission)) return false
  if (action.hidden && action.hidden(props.row)) return false
  return true
}

const visibleActions = () => props.actions.filter(actionVisible)

/** 点击时再取当前行，避免列表刷新后闭包持有旧行对象。 */
function triggerEdit(): void {
  emit('edit', props.row)
}

function triggerRemove(): void {
  emit('remove', props.row)
}

function triggerAction(action: ActionDef): void {
  emit('run-action', action, props.row)
}
</script>

<template>
  <div class="row-actions">
    <el-button v-if="editable && canWrite" link type="primary" @click="triggerEdit">
      编辑
    </el-button>
    <el-button v-if="deletable && canWrite" link type="danger" @click="triggerRemove">
      删除
    </el-button>
    <el-button
      v-for="action in actions"
      v-show="actionVisible(action)"
      :key="action.label"
      link
      :type="action.type || 'primary'"
      @click="triggerAction(action)"
    >
      {{ action.label }}
    </el-button>
    <span
      v-if="!(editable && canWrite) && !(deletable && canWrite) && visibleActions().length === 0"
      class="row-actions-empty"
    >
      {{ emptyText }}
    </span>
  </div>
</template>

<style scoped>
.row-actions {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}
.row-actions-empty {
  color: var(--text-muted);
}
</style>
