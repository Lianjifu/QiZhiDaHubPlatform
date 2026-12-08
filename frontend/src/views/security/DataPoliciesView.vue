<script setup lang="ts">
/**
 * 数据合规策略。
 *
 * 作用范围与脱敏字段都是 JSON 结构，使用本页弹窗承载新建与编辑。
 */
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import ResourceFormDialog from '@/views/security/components/ResourceFormDialog.vue'
import { createOne, updateOne } from '@/api/resources'
import { dataPoliciesResource } from '@/resources/security'
import { hasPermission } from '@/utils/permission'
import type { ResourceDef } from '@/resources/types'

const crudRef = ref<InstanceType<typeof CrudPage> | null>(null)
const formRef = ref<InstanceType<typeof ResourceFormDialog> | null>(null)
const formVisible = ref(false)
const formMode = ref<'create' | 'edit'>('create')
const formInitial = ref<Record<string, unknown>>({})

const canWrite = computed(() => hasPermission('security:data:write'))

const def = computed<ResourceDef>(() => ({
  ...dataPoliciesResource,
  creatable: false,
  editable: false,
  rowActions: [
    {
      label: '编辑',
      type: 'primary',
      permission: 'security:data:write',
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
      await createOne(dataPoliciesResource.path, values)
      ElMessage.success('创建成功')
    } else {
      await updateOne(dataPoliciesResource.path, String(formInitial.value.id), values)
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
    <PageHeader title="数据合规策略" description="脱敏、留存、备份与加密策略，约束数据在平台内的使用方式">
      <template #actions>
        <el-button v-if="canWrite" type="primary" @click="openForm('create')">
          新建数据合规策略
        </el-button>
      </template>
    </PageHeader>

    <CrudPage ref="crudRef" :def="def" />

    <ResourceFormDialog
      ref="formRef"
      v-model="formVisible"
      :title="formMode === 'create' ? '新建数据合规策略' : '编辑数据合规策略'"
      :fields="dataPoliciesResource.fields ?? []"
      :initial="formInitial"
      :mode="formMode"
      @submit="submitForm"
    />
  </div>
</template>
