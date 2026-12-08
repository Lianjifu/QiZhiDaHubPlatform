<script setup lang="ts">
/**
 * 一次性密钥明文展示弹窗。
 *
 * 后端只在创建与轮换的响应里返回一次明文，关闭后无法再次查看，
 * 因此必须用醒目的方式提示调用方立刻保存。
 */
import { ElMessage } from 'element-plus'

const props = defineProps<{
  modelValue: boolean
  secret: string
  name: string
  scene: 'create' | 'rotate'
}>()

const emit = defineEmits<{ (event: 'update:modelValue', value: boolean): void }>()

function close(): void {
  emit('update:modelValue', false)
}

async function copy(): Promise<void> {
  try {
    await navigator.clipboard.writeText(props.secret)
    ElMessage.success('已复制到剪贴板')
  } catch {
    ElMessage.warning('复制失败，请手动选中密钥文本复制')
  }
}
</script>

<template>
  <el-dialog append-to-body
    :model-value="modelValue"
    :title="scene === 'rotate' ? '密钥已轮换' : '密钥已创建'"
    width="560px"
    destroy-on-close
    @update:model-value="close"
  >
    <el-alert
      type="warning"
      :closable="false"
      title="仅显示一次，请立即保存"
      description="密钥明文不会再次出现在任何查询接口中。离开本弹窗后若未保存，只能重新轮换生成一枚新密钥。"
    />

    <div class="secret-body">
      <div class="secret-name">密钥名称：{{ name || '-' }}</div>
      <div class="secret-value">{{ secret }}</div>
      <div class="secret-actions">
        <el-button type="primary" @click="copy">复制密钥</el-button>
        <el-button @click="close">我已保存</el-button>
      </div>
    </div>
  </el-dialog>
</template>

<style scoped>
.secret-body {
  margin-top: 16px;
}
.secret-name {
  color: var(--el-text-color-secondary);
  font-size: 13px;
  margin-bottom: 8px;
}
.secret-value {
  padding: 12px;
  border-radius: 6px;
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color-lighter);
  font-family: 'SFMono-Regular', Consolas, monospace;
  font-size: 13px;
  word-break: break-all;
  user-select: all;
}
.secret-actions {
  margin-top: 16px;
  display: flex;
  gap: 8px;
}
</style>
