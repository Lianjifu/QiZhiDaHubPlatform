<script setup lang="ts">
/**
 * 公告。
 *
 * 公告可先存草稿，再通过行内「发布」推送到目标成员的站内通知；
 * 目标范围是 JSON 字段，编辑时通过弹窗以 JSON 文本维护。
 */
import { ref } from 'vue'
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import ParamDialog from '@/views/support/components/ParamDialog.vue'
import { announcementsResource, paramDialog, submitParamDialog } from '@/resources/support'

const crudRef = ref<InstanceType<typeof CrudPage> | null>(null)

/** 保存目标范围后刷新列表。 */
async function submitParam(values: Record<string, unknown>): Promise<void> {
  await submitParamDialog(values)
  await crudRef.value?.reload()
}
</script>

<template>
  <div>
    <PageHeader title="公告" description="起草并发布组织级公告，发布后进入成员站内通知" />
    <CrudPage ref="crudRef" :def="announcementsResource" />
    <ParamDialog
      v-model="paramDialog.visible"
      :title="paramDialog.title"
      :submit-text="paramDialog.submitText"
      :fields="paramDialog.fields"
      :initial="paramDialog.initial"
      :on-submit="submitParam"
    />
  </div>
</template>
