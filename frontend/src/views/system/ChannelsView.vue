<script setup lang="ts">
/**
 * 通知渠道。
 *
 * 渠道配置是 JSON 字段：新建时随表单填写，编辑时通过「配置参数」弹窗以 JSON 文本维护；
 * 行内「测试」会真实调用后端连通性测试并回显结果。
 */
import { ref } from 'vue'
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import JsonParamsDialog from '@/views/system/components/JsonParamsDialog.vue'
import { channelsResource, paramDialog, submitParamDialog } from '@/resources/system'

const crudRef = ref<InstanceType<typeof CrudPage> | null>(null)

/** 保存参数后刷新列表，让配置列与最近测试时间同步更新。 */
async function submitParam(values: Record<string, unknown>): Promise<void> {
  await submitParamDialog(values)
  await crudRef.value?.reload()
}
</script>

<template>
  <div>
    <PageHeader
      title="通知渠道"
      description="维护告警与站内通知的外部投递渠道，配置为 JSON 参数"
    />
    <CrudPage ref="crudRef" :def="channelsResource" />
    <JsonParamsDialog
      v-model="paramDialog.visible"
      :title="paramDialog.title"
      :submit-text="paramDialog.submitText"
      :fields="paramDialog.fields"
      :initial="paramDialog.initial"
      :on-submit="submitParam"
    />
  </div>
</template>
