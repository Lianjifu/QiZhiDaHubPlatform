<script setup lang="ts">
/** 发票管理：开具、作废与按用量出账。 */
import { reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import CrudPage from '@/components/CrudPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { httpPost } from '@/api/client'
import { invoicesResource, setOrgViewHooks } from '@/resources/org'

interface GeneratedInvoice {
  id: string
  invoice_no: string
  amount: number
  tax_amount: number
  total_amount: number
  period_start: string
  period_end: string
}

const crudRef = ref<InstanceType<typeof CrudPage> | null>(null)
const generateVisible = ref(false)
const generating = ref(false)
const generated = ref<GeneratedInvoice | null>(null)

function isoDate(date: Date): string {
  const pad = (value: number): string => String(value).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

const generateForm = reactive({
  period_start: isoDate(new Date(new Date().getFullYear(), new Date().getMonth(), 1)),
  period_end: isoDate(new Date()),
  tax_rate: 0.06,
})

setOrgViewHooks({
  openGenerateInvoice: () => {
    generated.value = null
    generateVisible.value = true
  },
})

async function submitGenerate(): Promise<void> {
  if (!generateForm.period_start || !generateForm.period_end) {
    ElMessage.warning('请选择账期起止日期')
    return
  }
  if (generateForm.period_start > generateForm.period_end) {
    ElMessage.warning('账期开始日期不能晚于结束日期')
    return
  }
  generating.value = true
  try {
    const result = await httpPost<GeneratedInvoice>('/org/invoices/generate-from-usage', {
      period_start: generateForm.period_start,
      period_end: generateForm.period_end,
      tax_rate: generateForm.tax_rate,
    })
    generated.value = result
    ElMessage.success('已按用量生成发票草稿')
    await crudRef.value?.reload()
  } finally {
    generating.value = false
  }
}
</script>

<template>
  <div>
    <PageHeader title="发票" description="账单与用量同源，按期间用量出账后可开具" />
    <CrudPage ref="crudRef" :def="invoicesResource" />

    <el-dialog append-to-body v-model="generateVisible" title="按用量出账" width="560px" destroy-on-close>
      <el-alert
        type="info"
        show-icon
        :closable="false"
        title="按用量出账"
        description="汇总所选期间内未出账的成本记录生成发票草稿，并把对应成本记录标记为已出账。"
      />
      <el-form label-width="100px" class="generate-form" @submit.prevent>
        <el-form-item label="账期开始" required>
          <el-date-picker
            v-model="generateForm.period_start"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="选择开始日期"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="账期结束" required>
          <el-date-picker
            v-model="generateForm.period_end"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="选择结束日期"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="税率">
          <el-input-number
            v-model="generateForm.tax_rate"
            :min="0"
            :max="1"
            :step="0.01"
            :precision="2"
            controls-position="right"
          />
          <span class="generate-tip">0.06 表示 6%</span>
        </el-form-item>
      </el-form>

      <div v-if="generated" class="generate-result">
        <div>发票号：{{ generated.invoice_no }}</div>
        <div>
          金额 {{ generated.amount }} / 税额 {{ generated.tax_amount }} / 合计
          {{ generated.total_amount }}
        </div>
      </div>

      <template #footer>
        <el-button @click="generateVisible = false">关闭</el-button>
        <el-button type="primary" :loading="generating" @click="submitGenerate">生成发票</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.generate-form {
  margin-top: 12px;
}
.generate-tip {
  margin-left: 10px;
  color: var(--el-text-color-secondary);
  font-size: 12px;
}
.generate-result {
  padding: 12px;
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  background: var(--el-fill-color-light);
  font-size: 13px;
  line-height: 1.8;
}
</style>
