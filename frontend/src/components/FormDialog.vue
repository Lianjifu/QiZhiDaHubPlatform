<script setup lang="ts">
/** 通用表单弹窗：按字段描述符渲染，校验必填后提交。 */
import { computed, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import type { FieldDef, SelectOption } from '@/resources/types'

const props = withDefaults(
  defineProps<{
    modelValue: boolean
    title: string
    fields?: FieldDef[]
    width?: string
    mode?: 'create' | 'edit'
    initial?: Record<string, unknown>
    submitText?: string
  }>(),
  {
    width: '640px',
    mode: 'create',
    fields: () => [],
    initial: () => ({}),
    submitText: '确定',
  },
)

const emit = defineEmits<{
  (event: 'update:modelValue', value: boolean): void
  (event: 'submit', values: Record<string, unknown>): void
}>()

const form = reactive<Record<string, unknown>>({})
const submitting = ref(false)

/** 后端返回的 ISO 时间 → `YYYY-MM-DDTHH:mm:ss`。 */
function normalizeDateTime(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  const pad = (n: number) => String(n).padStart(2, '0')
  return (
    `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}` +
    `T${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`
  )
}

/** 选项归一化：字典形态取键作为取值。 */
function normalizeOptions(options: FieldDef['options']): SelectOption[] {
  if (!options) return []
  if (Array.isArray(options)) return options
  return Object.entries(options).map(([value, item]) => ({
    label: item.label,
    value,
  }))
}

const visibleFields = computed(() =>
  (props.fields ?? []).filter((field) => {
    if (field.createOnly && props.mode === 'edit') return false
    if (field.editOnly && props.mode === 'create') return false
    return true
  }),
)

function reset(): void {
  Object.keys(form).forEach((key) => delete form[key])
  visibleFields.value.forEach((field) => {
    const initial = props.initial[field.name]
    let value: unknown
    if (initial !== undefined && initial !== null) {
      value = initial
    } else if (field.defaultValue !== undefined) {
      value = field.defaultValue
    } else if (field.type === 'switch') {
      value = false
    }
    // JSON 字段在输入框里以文本呈现，回填时序列化
    if (field.type === 'json' && value !== undefined && typeof value !== 'string') {
      value = JSON.stringify(value, null, 2)
    }
    // 日期时间统一成选择器要求的格式
    if (field.type === 'datetime' && typeof value === 'string') {
      value = normalizeDateTime(value)
    }
    form[field.name] = value
  })
}

watch(
  () => [props.modelValue, props.mode, props.initial] as const,
  ([visible]) => {
    if (visible) reset()
    else submitting.value = false
  },
  { immediate: true, deep: true },
)

function close(): void {
  emit('update:modelValue', false)
}

function submit(): void {
  for (const field of visibleFields.value) {
    if (!field.required) continue
    const value = form[field.name]
    const empty =
      value === undefined ||
      value === null ||
      value === '' ||
      (Array.isArray(value) && value.length === 0)
    if (empty) {
      ElMessage.warning(`请填写「${field.label}」`)
      return
    }
  }

  const payload: Record<string, unknown> = {}
  visibleFields.value.forEach((field) => {
    let value = form[field.name]
    if (field.type === 'json') {
      if (value === undefined || value === '') {
        value = undefined
      } else if (typeof value === 'string') {
        try {
          value = JSON.parse(value)
        } catch {
          ElMessage.warning(`「${field.label}」不是合法的 JSON`)
          return
        }
      }
    }
    if (value === undefined) return
    payload[field.name] = value
  })

  submitting.value = true
  emit('submit', payload)
}

/** 供父组件在提交成功后关闭弹窗 */
function finish(): void {
  submitting.value = false
  close()
}

defineExpose({ finish, submitting })
</script>

<template>
  <el-dialog append-to-body
    :model-value="modelValue"
    :title="title"
    :width="width"
    class="form-dialog"
    align-center
    destroy-on-close
    @update:model-value="close"
  >
    <el-form label-position="top" @submit.prevent="submit">
      <el-form-item v-for="field in visibleFields" :key="field.name" :label="field.label">
        <el-input
          v-if="!field.type || ['text', 'password'].includes(field.type)"
          v-model="form[field.name] as string"
          :type="field.type === 'password' ? 'password' : 'text'"
          :placeholder="field.placeholder || `请输入${field.label}`"
          show-password
          :disabled="mode === 'edit' && field.disabledOnEdit"
          clearable
        />
        <el-input
          v-else-if="field.type === 'textarea'"
          v-model="form[field.name] as string"
          type="textarea"
          :rows="3"
          :placeholder="field.placeholder || `请输入${field.label}`"
        />
        <el-input-number
          v-else-if="field.type === 'number'"
          v-model="form[field.name] as number"
          :min="field.min"
          :max="field.max"
          :step="0.01"
          controls-position="right"
        />
        <el-select
          v-else-if="field.type === 'select'"
          v-model="form[field.name] as never"
          :placeholder="field.placeholder || `请选择${field.label}`"
          clearable
          filterable
          style="width: 100%"
        >
          <el-option
            v-for="option in normalizeOptions(field.options)"
            :key="String(option.value)"
            :label="option.label"
            :value="option.value"
          />
        </el-select>
        <el-switch
          v-else-if="field.type === 'switch'"
          v-model="form[field.name] as boolean"
          :active-value="true"
          :inactive-value="false"
        />
        <el-date-picker
          v-else-if="field.type === 'date'"
          v-model="form[field.name] as never"
          type="date"
          value-format="YYYY-MM-DD"
          :placeholder="field.placeholder || `请选择${field.label}`"
          style="width: 100%"
        />
        <el-date-picker
          v-else-if="field.type === 'datetime'"
          v-model="form[field.name] as never"
          type="datetime"
          value-format="YYYY-MM-DDTHH:mm:ss"
          :placeholder="field.placeholder || `请选择${field.label}`"
          style="width: 100%"
        />
        <el-input
          v-else-if="field.type === 'json'"
          v-model="form[field.name] as string"
          type="textarea"
          :rows="4"
          placeholder="JSON，如 {&quot;key&quot;: &quot;value&quot;}"
        />
        <span v-else>{{ form[field.name] ?? '-' }}</span>
        <div v-if="field.tip" class="field-tip">{{ field.tip }}</div>
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="close">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="submit">
        {{ submitText }}
      </el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.field-tip {
  margin-top: 5px;
  color: var(--text-muted);
  font-size: 12px;
  line-height: 1.5;
}
</style>
