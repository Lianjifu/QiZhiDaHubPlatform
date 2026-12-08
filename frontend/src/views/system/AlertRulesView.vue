<script setup lang="ts">
/**
 * 告警规则。
 *
 * 适用范围、通知渠道与通知对象都是 JSON 字段：新建时随表单填写，
 * 编辑时通过「规则参数」弹窗以 JSON 文本维护。
 */
import { ref } from 'vue'
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import JsonParamsDialog from '@/views/system/components/JsonParamsDialog.vue'
import { alertRulesResource, paramDialog, submitParamDialog } from '@/resources/system'

const crudRef = ref<InstanceType<typeof CrudPage> | null>(null)

/** 保存参数后刷新列表。 */
async function submitParam(values: Record<string, unknown>): Promise<void> {
  await submitParamDialog(values)
  await crudRef.value?.reload()
}
</script>

<template>
  <div>
    <PageHeader title="告警规则" description="配置指标阈值、告警级别与通知对象" />
    <CrudPage ref="crudRef" :def="alertRulesResource" />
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
