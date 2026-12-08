<script setup lang="ts">
/**
 * 护栏规则。
 *
 * 规则匹配模式是 JSON 结构，通用表单无法直接编辑对象，
 * 因此这里用自己的弹窗（复用 FormDialog）承载新建与编辑。
 */
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import ResourceFormDialog from '@/views/security/components/ResourceFormDialog.vue'
import { createOne, updateOne } from '@/api/resources'
import { guardrailsResource } from '@/resources/security'
import { hasPermission } from '@/utils/permission'
import type { ResourceDef } from '@/resources/types'

const crudRef = ref<InstanceType<typeof CrudPage> | null>(null)
const formRef = ref<InstanceType<typeof ResourceFormDialog> | null>(null)
const formVisible = ref(false)
const formMode = ref<'create' | 'edit'>('create')
const formInitial = ref<Record<string, unknown>>({})

const canWrite = computed(() => hasPermission('security:guardrail:write'))

const def = computed<ResourceDef>(() => ({
  ...guardrailsResource,
  // 新建与编辑走本页弹窗，屏蔽通用表单的入口
  creatable: false,
  editable: false,
  rowActions: [
    {
      label: '编辑',
      type: 'primary',
      permission: 'security:guardrail:write',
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
      await createOne(guardrailsResource.path, values)
      ElMessage.success('创建成功')
    } else {
      await updateOne(guardrailsResource.path, String(formInitial.value.id), values)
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
    <PageHeader title="护栏规则" description="提示注入、越狱、敏感词与个人信息等 AI 特有安全策略">
      <template #actions>
        <el-button v-if="canWrite" type="primary" @click="openForm('create')">
          新建护栏规则
        </el-button>
      </template>
    </PageHeader>

    <CrudPage ref="crudRef" :def="def" />

    <ResourceFormDialog
      ref="formRef"
      v-model="formVisible"
      :title="formMode === 'create' ? '新建护栏规则' : '编辑护栏规则'"
      :fields="guardrailsResource.fields ?? []"
      :initial="formInitial"
      :mode="formMode"
      @submit="submitForm"
    />
  </div>
</template>
