<script setup lang="ts">
/** 灰度发布页。除标准 CRUD 外，支持通过 /gray-releases/{id}/status 变更灰度状态。 */
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { httpPost } from '@/api/client'
import { GRAY_STATUS_OPTIONS, grayReleasesResource } from '@/resources/routing'
import type { ResourceDef } from '@/resources/types'

const crudRef = ref<InstanceType<typeof CrudPage> | null>(null)

/** 状态变更弹窗 */
const statusVisible = ref(false)
const submitting = ref(false)
const current = ref<Record<string, unknown>>({})
const nextStatus = ref('running')

const def: ResourceDef = {
  ...grayReleasesResource,
  rowActions: [
    {
      label: '变更状态',
      type: 'primary',
      handler: ({ row }) => {
        current.value = row
        nextStatus.value = String(row.status ?? 'planned')
        statusVisible.value = true
      },
    },
  ],
}

async function submitStatus(): Promise<void> {
  submitting.value = true
  try {
    await httpPost(`/routing/gray-releases/${current.value.id}/status`, {
      status: nextStatus.value,
    })
    ElMessage.success('灰度状态已更新')
    statusVisible.value = false
    await crudRef.value?.reload()
  } catch {
    // 错误已由请求层提示
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div>
    <PageHeader
      title="灰度发布"
      description="把部分流量按比例切到新模型，支持按维度灰度并随时暂停或回滚"
    />
    <CrudPage ref="crudRef" :def="def" />

    <el-dialog append-to-body v-model="statusVisible" title="变更灰度状态" width="480px">
      <el-form label-width="110px">
        <el-form-item label="灰度发布">
          <span>{{ current.name }}</span>
        </el-form-item>
        <el-form-item label="当前状态">
          <el-tag disable-transitions>{{ current.status }}</el-tag>
        </el-form-item>
        <el-form-item label="目标状态">
          <el-select v-model="nextStatus" style="width: 100%">
            <el-option
              v-for="option in GRAY_STATUS_OPTIONS"
              :key="option.value"
              :label="option.label"
              :value="option.value"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="statusVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitStatus">确认变更</el-button>
      </template>
    </el-dialog>
  </div>
</template>
