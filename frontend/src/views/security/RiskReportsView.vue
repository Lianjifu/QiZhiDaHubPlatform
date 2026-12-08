<script setup lang="ts">
/**
 * 风险报告。
 *
 * 报告的风险发现与指标是 JSON 结构，新建与编辑使用本页弹窗；
 * 草稿状态的报告可以发布，发布前需要二次确认。
 */
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import ResourceFormDialog from '@/views/security/components/ResourceFormDialog.vue'
import { createOne, updateOne } from '@/api/resources'
import { riskReportsResource } from '@/resources/security'
import { hasPermission } from '@/utils/permission'
import type { ResourceDef } from '@/resources/types'

const crudRef = ref<InstanceType<typeof CrudPage> | null>(null)
const formRef = ref<InstanceType<typeof ResourceFormDialog> | null>(null)
const formVisible = ref(false)
const formMode = ref<'create' | 'edit'>('create')
const formInitial = ref<Record<string, unknown>>({})

const canWrite = computed(() => hasPermission('security:risk:write'))

const def = computed<ResourceDef>(() => ({
  ...riskReportsResource,
  creatable: false,
  editable: false,
  rowActions: [
    ...(riskReportsResource.rowActions ?? []),
    {
      label: '编辑',
      type: 'primary',
      permission: 'security:risk:write',
      hidden: (row) => String(row.status) === 'published',
      handler: ({ row }) => openForm('edit', row),
    },
  ],
}))

function openForm(mode: 'create' | 'edit', row?: Record<string, unknown>): void {
  formMode.value = mode
  formInitial.value = row ? { ...row } : {}
  formVisible.value = true
}

async function submitForm(values: Record<string, unknown>): Promise<void> {
  try {
    if (formMode.value === 'create') {
      await createOne(riskReportsResource.path, values)
      ElMessage.success('创建成功')
    } else {
      await updateOne(riskReportsResource.path, String(formInitial.value.id), values)
      ElMessage.success('保存成功')
    }
    formVisible.value = false
    await crudRef.value?.reload()
  } catch {
    // 错误已由请求层提示
  } finally {
    formRef.value?.finish()
  }
}
</script>

<template>
  <div>
    <PageHeader title="风险报告" description="按周期生成的风险评估报告：风险等级、风险发现与指标数据">
      <template #actions>
        <el-button v-if="canWrite" type="primary" @click="openForm('create')">
          新建风险报告
        </el-button>
      </template>
    </PageHeader>

    <CrudPage ref="crudRef" :def="def" />

    <ResourceFormDialog
      ref="formRef"
      v-model="formVisible"
      :title="formMode === 'create' ? '新建风险报告' : '编辑风险报告'"
      :fields="riskReportsResource.fields ?? []"
      :initial="formInitial"
      :mode="formMode"
      @submit="submitForm"
    />
  </div>
</template>
