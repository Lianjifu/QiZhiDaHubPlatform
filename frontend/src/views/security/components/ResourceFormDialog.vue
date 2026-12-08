<script setup lang="ts">
/**
 * 资源表单弹窗。
 *
 * 在通用 FormDialog 之上做两件事：
 * 1. 把后端返回的 JSON 对象序列化成文本，便于在 textarea 中编辑；
 * 2. 提交时把 JSON 文本交回 FormDialog 解析成对象（FormDialog 内置校验）。
 */
import { computed, ref } from 'vue'
import FormDialog from '@/components/FormDialog.vue'
import type { FieldDef } from '@/resources/types'

const props = withDefaults(
  defineProps<{
    modelValue: boolean
    title: string
    fields: FieldDef[]
    initial?: Record<string, unknown>
    mode?: 'create' | 'edit'
    width?: string
    submitText?: string
  }>(),
  {
    initial: () => ({}),
    mode: 'create',
    width: '680px',
    submitText: '保存',
  },
)

const emit = defineEmits<{
  (event: 'update:modelValue', value: boolean): void
  (event: 'submit', values: Record<string, unknown>): void
}>()

const formRef = ref<InstanceType<typeof FormDialog> | null>(null)

/** JSON 字段在编辑态需要以文本呈现。 */
const stringifiedInitial = computed<Record<string, unknown>>(() => {
  const result: Record<string, unknown> = { ...props.initial }
  props.fields.forEach((field) => {
    if (field.type !== 'json') return
    const value = result[field.name]
    if (value !== undefined && value !== null && typeof value === 'object') {
      result[field.name] = JSON.stringify(value, null, 2)
    }
  })
  return result
})

function close(): void {
  emit('update:modelValue', false)
}

function submit(values: Record<string, unknown>): void {
  emit('submit', values)
}

/** 关闭弹窗并复位提交状态（父组件在请求结束后调用）。 */
function finish(): void {
  formRef.value?.finish()
}

defineExpose({ finish })
</script>

<template>
  <FormDialog
    ref="formRef"
    :model-value="modelValue"
    :title="title"
    :fields="fields"
    :initial="stringifiedInitial"
    :mode="mode"
    :width="width"
    :submit-text="submitText"
    @update:model-value="close"
    @submit="submit"
  />
</template>
