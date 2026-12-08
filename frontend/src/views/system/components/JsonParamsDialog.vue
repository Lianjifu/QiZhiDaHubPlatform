<script setup lang="ts">
/**
 * JSON 参数弹窗。
 *
 * 平台设置域的配置型字段（渠道参数、告警范围、密钥授权范围）都是 JSON，
 * 这里统一用文本框编辑并做 JSON 校验，避免把对象直接塞进表单控件。
 */
import { reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'

const props = withDefaults(
  defineProps<{
    modelValue: boolean
    title: string
    fields: { name: string; label: string; tip?: string; required?: boolean }[]
    initial?: Record<string, string>
    submitText?: string
    onSubmit: (values: Record<string, unknown>) => Promise<void>
  }>(),
  { initial: () => ({}), submitText: '保存' },
)

const emit = defineEmits<{ (event: 'update:modelValue', value: boolean): void }>()

const form = reactive<Record<string, string>>({})
const submitting = ref(false)

watch(
  () => [props.modelValue, props.initial] as const,
  ([visible]) => {
    if (!visible) return
    Object.keys(form).forEach((key) => delete form[key])
    props.fields.forEach((field) => {
      form[field.name] = props.initial[field.name] ?? ''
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
    const raw = (form[field.name] ?? '').trim()
    if (!raw) {
      if (field.required) {
        ElMessage.warning(`请填写「${field.label}」`)
        return
      }
      values[field.name] = null
      continue
    }
    try {
      values[field.name] = JSON.parse(raw)
    } catch {
      ElMessage.warning(`「${field.label}」不是合法的 JSON`)
      return
    }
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
    width="620px"
    destroy-on-close
    @update:model-value="close"
  >
    <el-form label-width="110px" label-position="left">
      <el-form-item v-for="field in fields" :key="field.name" :label="field.label">
        <el-input
          v-model="form[field.name]"
          type="textarea"
          :rows="4"
          placeholder="JSON 对象，如 {&quot;key&quot;: &quot;value&quot;}"
        />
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
