<script setup lang="ts">
/** 算力额度页。额度受变更管控，页面提供新建与用量查看入口。 */
import { ref } from 'vue'
import { httpGet } from '@/api/client'
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { formatDateTime } from '@/utils/format'
import { quotasResource } from '@/resources/traffic'
import type { ResourceDef } from '@/resources/types'

interface QuotaUsage {
  quota_id: string
  limit_value: number
  used_value: number
  usage_ratio: number
  reset_at?: string | null
}

/** 用量抽屉 */
const usageVisible = ref(false)
const usageLoading = ref(false)
const usage = ref<QuotaUsage | null>(null)
const current = ref<Record<string, unknown>>({})

const def: ResourceDef = {
  ...quotasResource,
  rowActions: [
    {
      label: '查看用量',
      type: 'primary',
      handler: async ({ row }) => {
        current.value = row
        usage.value = null
        usageVisible.value = true
        usageLoading.value = true
        try {
          usage.value = await httpGet<QuotaUsage>(`/traffic/quotas/${row.id}/usage`)
        } catch {
          // 错误已由请求层提示
          usage.value = null
        } finally {
          usageLoading.value = false
        }
      },
    },
    ...(quotasResource.rowActions ?? []),
  ],
}

const usedPercent = (value: QuotaUsage | null): number => {
  if (!value) return 0
  return Math.min(Math.round(value.usage_ratio * 100), 100)
}
</script>

<template>
  <div>
    <PageHeader
      title="算力额度"
      description="为组织、部门、成员或虚拟模型分配算力额度并跟踪使用情况。该资源受变更管控，修改需通过「变更申请 → 审批 → 执行」流程完成"
    />
    <el-alert
      class="governance-alert"
      type="warning"
      show-icon
      :closable="false"
      title="算力额度已纳入变更管控"
      description="直接编辑或删除会被后端拒绝，请在「变更申请 → 审批 → 执行」流程中发起变更，审批通过后由执行流程落地。"
    />
    <CrudPage :def="def" />

    <el-drawer v-model="usageVisible" title="额度使用情况" size="420px">
      <el-skeleton v-if="usageLoading" :rows="4" animated />
      <el-descriptions v-else-if="usage" :column="1" border>
        <el-descriptions-item label="额度 ID">{{ usage.quota_id }}</el-descriptions-item>
        <el-descriptions-item label="归属对象">
          {{ current.target_type }} / {{ current.target_id ?? '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="额度上限">{{ usage.limit_value }}</el-descriptions-item>
        <el-descriptions-item label="已用额度">{{ usage.used_value }}</el-descriptions-item>
        <el-descriptions-item label="使用率">
          <el-progress :percentage="usedPercent(usage)" :stroke-width="14" />
        </el-descriptions-item>
        <el-descriptions-item label="下次重置">
          {{ formatDateTime(usage.reset_at ?? null) }}
        </el-descriptions-item>
      </el-descriptions>
      <el-empty v-else description="暂无用量数据" />
    </el-drawer>
  </div>
</template>

<style scoped>
.governance-alert {
  margin-bottom: 12px;
}
</style>
