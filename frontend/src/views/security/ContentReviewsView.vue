<script setup lang="ts">
/**
 * 内容审核记录。
 *
 * 记录由数据面回写，只读展示；命中拦截或高风险的记录需要人工复核，
 * 复核完成后提交处理结论（通过 / 驳回）。
 */
import { computed, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { httpPost } from '@/api/client'
import { contentReviewsResource } from '@/resources/security'
import { REVIEW_DECISION_OPTIONS } from '@/utils/dict'
import type { ResourceDef } from '@/resources/types'

interface ReviewRow {
  id?: string
  request_id?: string
  risk_category?: string
  risk_level?: string
  matched_rules?: string[]
}

const crudRef = ref<InstanceType<typeof CrudPage> | null>(null)

/** 人工处理弹窗状态 */
const decisionVisible = ref(false)
const decisionRow = ref<ReviewRow>({})
const decision = ref('approved')
const comment = ref('')
const submitting = ref(false)

const def = computed<ResourceDef>(() => ({
  ...contentReviewsResource,
  rowActions: [
    {
      label: '处理',
      type: 'primary',
      permission: 'security:review:write',
      hidden: (row) => String(row.review_status) !== 'pending',
      handler: ({ row }) => openDecision(row),
    },
  ],
}))

function openDecision(row: Record<string, unknown>): void {
  decisionRow.value = row as ReviewRow
  decision.value = 'approved'
  comment.value = ''
  decisionVisible.value = true
}

async function submitDecision(): Promise<void> {
  const label = decision.value === 'approved' ? '通过' : '驳回'
  try {
    await ElMessageBox.confirm(
      `确认将该审核记录标记为「${label}」吗？提交后不可撤销。`,
      '处理确认',
      {
        type: 'warning',
        confirmButtonText: '确认提交',
        cancelButtonText: '取消',
      },
    )
  } catch {
    return
  }
  submitting.value = true
  try {
    await httpPost(`/security/content-reviews/${String(decisionRow.value.id)}/review`, {
      decision: decision.value,
      comment: comment.value || undefined,
    })
    ElMessage.success('处理完成')
    decisionVisible.value = false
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
      title="内容审核"
      description="网关回传的内容安全审核记录：风险类别、命中规则与处置动作，待处理记录需人工复核"
    />

    <CrudPage ref="crudRef" :def="def" />

    <el-dialog append-to-body
      v-model="decisionVisible"
      title="处理内容审核"
      width="520px"
      destroy-on-close
    >
      <el-descriptions :column="1" border size="small" class="review-meta">
        <el-descriptions-item label="请求 ID">
          {{ decisionRow.request_id || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="风险类别">
          {{ decisionRow.risk_category || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="风险等级">
          {{ decisionRow.risk_level || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="命中规则">
          {{ decisionRow.matched_rules?.join('、') || '-' }}
        </el-descriptions-item>
      </el-descriptions>

      <el-form label-width="80px" class="review-form">
        <el-form-item label="审核结论">
          <el-radio-group v-model="decision">
            <el-radio
              v-for="option in REVIEW_DECISION_OPTIONS"
              :key="option.value"
              :value="option.value"
            >
              {{ option.label }}
            </el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="处理备注">
          <el-input v-model="comment" type="textarea" :rows="3" placeholder="可填写处理说明" />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="decisionVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitDecision">
          提交处理
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.review-meta {
  margin-bottom: 16px;
}
</style>
