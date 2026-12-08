<script setup lang="ts">
/**
 * 通用操作弹窗。
 *
 * 运营支持域的行内操作需要填写少量参数：分派工单要选处理人、解决工单要写处理结果、
 * 公告要维护目标范围，这里用一个弹窗组件统一承载。
 */
import { reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import type { FieldDef, SelectOption } from '@/resources/types'

const props = withDefaults(
  defineProps<{
    modelValue: boolean
    title: string
    fields: FieldDef[]
    initial?: Record<string, unknown>
    submitText?: string
    onSubmit: (values: Record<string, unknown>) => Promise<void>
  }>(),
  { initial: () => ({}), submitText: '确定' },
)

const emit = defineEmits<{ (event: 'update:modelValue', value: boolean): void }>()

const form = reactive<Record<string, unknown>>({})
const submitting = ref(false)

/** 选项归一化：字典形态取键作为取值。 */
function normalizeOptions(options: FieldDef['options']): SelectOption[] {
  if (!options) return []
  if (Array.isArray(options)) return options
  return Object.entries(options).map(([value, item]) => ({
    label: item.label,
    value,
  }))
}

watch(
  () => [props.modelValue, props.initial] as const,
  ([visible]) => {
    if (!visible) return
    Object.keys(form).forEach((key) => delete form[key])
    props.fields.forEach((field) => {
      const value = props.initial[field.name]
      form[field.name] = value === undefined || value === null ? '' : value
    })
  },
  { immediate: true, deep: true },
)

function close(): void {
  emit('update:modelValue', false)
}

async function submit(): Promise<void> {
  const values: Record<string, unknown> = {}
  for (const field of props.fields) {
    const value = form[field.name]
    if (field.required && (value === undefined || value === null || value === '')) {
      ElMessage.warning(`请填写「${field.label}」`)
      return
    }
    if (field.type === 'json') {
      const raw = typeof value === 'string' ? value.trim() : ''
      if (!raw) {
        values[field.name] = null
        continue
      }
      try {
        values[field.name] = JSON.parse(raw)
      } catch {
        ElMessage.warning(`「${field.label}」不是合法的 JSON`)
        return
      }
      continue
    }
    values[field.name] = value === '' ? null : value
  }

  submitting.value = true
  try {
    await props.onSubmit(values)
    close()
  } catch {
    // 错误已由请求层提示，保留弹窗与已填内容
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <el-dialog append-to-body
    :model-value="modelValue"
    :title="title"
    width="560px"
    destroy-on-close
    @update:model-value="close"
  >
    <el-form label-width="100px" label-position="left">
      <el-form-item v-for="field in fields" :key="field.name" :label="field.label">
        <el-input
          v-if="!field.type || ['text', 'password'].includes(field.type)"
          v-model="form[field.name] as string"
          :type="field.type === 'password' ? 'password' : 'text'"
          :placeholder="field.placeholder || `请输入${field.label}`"
          clearable
        />
        <el-input
          v-else-if="field.type === 'textarea'"
          v-model="form[field.name] as string"
          type="textarea"
          :rows="3"
          :placeholder="field.placeholder || `请输入${field.label}`"
        />
        <el-input
          v-else-if="field.type === 'json'"
          v-model="form[field.name] as string"
          type="textarea"
          :rows="4"
          placeholder="JSON 对象，如 {&quot;key&quot;: &quot;value&quot;}"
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
        <div v-if="field.tip" class="param-tip">{{ field.tip }}</div>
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
.param-tip {
  color: var(--el-text-color-secondary);
  font-size: 12px;
  line-height: 1.5;
}
</style>
