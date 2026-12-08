<script setup lang="ts">
/**
 * 调用指标看板。
 *
 * 四个指标接口分别返回调用量、延迟、成功率与成本，
 * 这里用 ECharts 呈现趋势与构成，并配合指标卡给出总览。
 */
import { computed, onMounted, ref } from 'vue'
import { httpGet } from '@/api/client'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import EChart from '@/views/observability/components/EChart.vue'
import { hasPermission } from '@/utils/permission'
import { formatCount, formatDuration, formatMoney, formatPercent } from '@/utils/format'
import type { EChartsOption } from 'echarts'
import {
  axisLabelStyle,
  chartColors,
  chartSeries,
  legendTextStyle,
  splitLineStyle,
} from '@/utils/chart'
import { useAppStore } from '@/stores/app'

interface MetricPoint {
  date: string
  value: number
}

interface CallsMetric {
  total_requests: number
  total_tokens: number
  prompt_tokens: number
  completion_tokens: number
  cached_tokens: number
  series: MetricPoint[]
}

interface LatencyMetric {
  avg_ms: number
  p50_ms: number
  p95_ms: number
  p99_ms: number
  avg_ttft_ms: number | null
}

interface SuccessRateMetric {
  total: number
  succeeded: number
  failed: number
  success_rate: number
}

interface CostMetric {
  total_amount: number
  currency: string
  by_model: { model_id: string | null; amount: number }[]
  by_member: { member_id: string | null; amount: number }[]
}

const days = ref(7)
const loading = ref(false)
const calls = ref<CallsMetric | null>(null)
const latency = ref<LatencyMetric | null>(null)
const success = ref<SuccessRateMetric | null>(null)
const cost = ref<CostMetric | null>(null)

/** 成本指标需要额外的成本查看权限。 */
const canReadCost = computed(() => hasPermission('observability:cost:read'))

async function load(): Promise<void> {
  loading.value = true
  const range = { days: days.value }
  const [callData, latencyData, successData, costData] = await Promise.all([
    httpGet<CallsMetric>('/observability/metrics/calls', range).catch(() => null),
    httpGet<LatencyMetric>('/observability/metrics/latency', range).catch(() => null),
    httpGet<SuccessRateMetric>('/observability/metrics/success-rate', range).catch(() => null),
    canReadCost.value
      ? httpGet<CostMetric>('/observability/metrics/cost', range).catch(() => null)
      : Promise.resolve(null),
  ])
  calls.value = callData
  latency.value = latencyData
  success.value = successData
  cost.value = costData
  loading.value = false
}

onMounted(load)

/** 调用趋势：按天聚合的调用量。 */
const app = useAppStore()

const trendPoints = computed<MetricPoint[]>(() => calls.value?.series ?? [])

const trendOption = computed<EChartsOption>(() => ({
  color: chartSeries(app.isDark),
  tooltip: { trigger: 'axis' },
  grid: { left: 48, right: 24, top: 32, bottom: 32 },
  xAxis: {
    type: 'category',
    data: trendPoints.value.map((point) => point.date),
    axisLabel: axisLabelStyle(app.isDark),
    axisLine: { lineStyle: { color: chartColors(app.isDark).grid } },
  },
  yAxis: {
    type: 'value',
    name: '调用量',
    nameTextStyle: axisLabelStyle(app.isDark),
    axisLabel: axisLabelStyle(app.isDark),
    splitLine: splitLineStyle(app.isDark),
  },
  series: [
    {
      name: '调用量',
      type: 'line',
      smooth: true,
      itemStyle: { color: chartColors(app.isDark).brand },
      lineStyle: { color: chartColors(app.isDark).brand },
      areaStyle: { color: chartColors(app.isDark).brand, opacity: 0.12 },
      data: trendPoints.value.map((point) => point.value),
    },
  ],
}))

/** Token 构成：输入、输出与缓存命中部分。 */
const tokenOption = computed<EChartsOption>(() => {
  const data = calls.value
  return {
    color: chartSeries(app.isDark),
    tooltip: { trigger: 'item' },
    legend: { bottom: 0, textStyle: legendTextStyle(app.isDark) },
    series: [
      {
        name: 'Token 构成',
        type: 'pie',
        radius: ['42%', '68%'],
        avoidLabelOverlap: true,
        label: { formatter: '{b}\n{d}%' },
        data: [
          { name: '输入 Token', value: data?.prompt_tokens ?? 0 },
          { name: '输出 Token', value: data?.completion_tokens ?? 0 },
          { name: '缓存 Token', value: data?.cached_tokens ?? 0 },
        ],
      },
    ],
  }
})

/** 延迟分布：平均值与各分位值。 */
const latencyOption = computed<EChartsOption>(() => {
  const data = latency.value
  const labels = ['平均', 'P50', 'P95', 'P99']
  const values = [data?.avg_ms ?? 0, data?.p50_ms ?? 0, data?.p95_ms ?? 0, data?.p99_ms ?? 0]
  if (data?.avg_ttft_ms !== null && data?.avg_ttft_ms !== undefined) {
    labels.push('平均首字')
    values.push(data.avg_ttft_ms)
  }
  return {
    color: chartSeries(app.isDark),
    tooltip: { trigger: 'axis' },
    grid: { left: 56, right: 24, top: 32, bottom: 32 },
    xAxis: {
      type: 'category',
      data: labels,
      axisLabel: axisLabelStyle(app.isDark),
      axisLine: { lineStyle: { color: chartColors(app.isDark).grid } },
    },
    yAxis: {
      type: 'value',
      name: '毫秒',
      nameTextStyle: axisLabelStyle(app.isDark),
      axisLabel: axisLabelStyle(app.isDark),
      splitLine: splitLineStyle(app.isDark),
    },
    series: [
      {
        name: '延迟',
        type: 'bar',
        barMaxWidth: 48,
        itemStyle: { color: chartColors(app.isDark).info, borderRadius: [4, 4, 0, 0] },
        label: { show: true, position: 'top', formatter: '{c}ms' },
        data: values,
      },
    ],
  }
})

/** 成功率：成功与失败请求的占比。 */
const successOption = computed<EChartsOption>(() => {
  const data = success.value
  return {
    color: [chartColors(app.isDark).success, chartColors(app.isDark).danger],
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { bottom: 0, textStyle: legendTextStyle(app.isDark) },
    title: {
      text: formatPercent(data?.success_rate ?? 0),
      left: 'center',
      top: '40%',
      textStyle: { fontSize: 20, fontWeight: 600 },
    },
    series: [
      {
        name: '调用结果',
        type: 'pie',
        radius: ['45%', '70%'],
        label: { show: false },
        data: [
          { name: '成功', value: data?.succeeded ?? 0 },
          { name: '失败', value: data?.failed ?? 0 },
        ],
      },
    ],
  }
})

/** 模型成本构成：按模型聚合的金额，取前 10。 */
const modelCostItems = computed(() =>
  [...(cost.value?.by_model ?? [])]
    .sort((a, b) => b.amount - a.amount)
    .slice(0, 10)
    .map((item) => ({ name: item.model_id || '未标注模型', value: item.amount })),
)

const modelCostOption = computed<EChartsOption>(() => ({
  color: chartSeries(app.isDark),
  tooltip: { trigger: 'item', formatter: '{b}: {c}' },
  legend: { bottom: 0, type: 'scroll', textStyle: legendTextStyle(app.isDark) },
  series: [
    {
      name: '模型成本',
      type: 'pie',
      radius: ['40%', '68%'],
      label: { formatter: '{b}\n{d}%' },
      data: modelCostItems.value,
    },
  ],
}))

/** 成员成本排行：按成员聚合的金额，取前 10。 */
const memberCostItems = computed(() =>
  [...(cost.value?.by_member ?? [])]
    .sort((a, b) => b.amount - a.amount)
    .slice(0, 10)
    .map((item) => ({ name: item.member_id || '未归属成员', value: item.amount })),
)

const memberCostOption = computed<EChartsOption>(() => ({
  color: chartSeries(app.isDark),
  tooltip: { trigger: 'axis' },
  grid: { left: 160, right: 32, top: 16, bottom: 32 },
  xAxis: {
    type: 'value',
    name: '金额',
    nameTextStyle: axisLabelStyle(app.isDark),
    axisLabel: axisLabelStyle(app.isDark),
    splitLine: splitLineStyle(app.isDark),
  },
  yAxis: {
    type: 'category',
    data: [...memberCostItems.value].reverse().map((item) => item.name),
    axisLabel: axisLabelStyle(app.isDark),
    axisLine: { lineStyle: { color: chartColors(app.isDark).grid } },
  },
  series: [
    {
      name: '成员成本',
      type: 'bar',
      barMaxWidth: 24,
      itemStyle: { color: chartColors(app.isDark).brand, borderRadius: [0, 4, 4, 0] },
      data: [...memberCostItems.value].reverse().map((item) => item.value),
    },
  ],
}))
</script>

<template>
  <div v-loading="loading">
    <PageHeader title="调用指标" description="调用量、Token 消耗、延迟、成功率与成本的聚合看板">
      <template #actions>
        <el-select v-model="days" style="width: 140px" @change="load">
          <el-option :value="1" label="近 1 天" />
          <el-option :value="7" label="近 7 天" />
          <el-option :value="30" label="近 30 天" />
          <el-option :value="90" label="近 90 天" />
        </el-select>
        <el-button @click="load">刷新</el-button>
      </template>
    </PageHeader>

    <div class="stat-row">
      <StatCard label="总请求数" :value="formatCount(calls?.total_requests ?? 0)" :hint="`近 ${days} 天`" />
      <StatCard label="总 Token" :value="formatCount(calls?.total_tokens ?? 0)" hint="输入 + 输出" />
      <StatCard
        label="平均延迟"
        :value="formatDuration(latency?.avg_ms ?? 0)"
        :hint="`P95 ${formatDuration(latency?.p95_ms ?? 0)}`"
      />
      <StatCard
        label="成功率"
        :value="formatPercent(success?.success_rate ?? 0)"
        :hint="`成功 ${success?.succeeded ?? 0} / 失败 ${success?.failed ?? 0}`"
        :tone="(success?.success_rate ?? 0) >= 0.99 ? 'success' : 'warning'"
      />
      <StatCard
        v-if="canReadCost"
        label="总成本"
        :value="formatMoney(cost?.total_amount ?? 0, cost?.currency === 'CNY' ? '¥' : '')"
        hint="按成本记录汇总"
      />
    </div>

    <el-row :gutter="16" class="chart-row">
      <el-col :span="16">
        <el-card shadow="never" header="调用趋势">
          <EChart v-if="trendPoints.length" :option="trendOption" />
          <el-empty v-else description="暂无调用趋势数据" />
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="never" header="Token 构成">
          <EChart :option="tokenOption" />
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="chart-row">
      <el-col :span="8">
        <el-card shadow="never" header="延迟分布">
          <EChart :option="latencyOption" />
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="never" header="调用成功率">
          <EChart :option="successOption" />
        </el-card>
      </el-col>
      <el-col v-if="canReadCost" :span="8">
        <el-card shadow="never" header="模型成本构成">
          <EChart v-if="modelCostItems.length" :option="modelCostOption" />
          <el-empty v-else description="暂无成本数据" />
        </el-card>
      </el-col>
    </el-row>

    <el-row v-if="canReadCost" :gutter="16" class="chart-row">
      <el-col :span="24">
        <el-card shadow="never" header="成员成本排行 TOP 10">
          <EChart v-if="memberCostItems.length" :option="memberCostOption" height="360px" />
          <el-empty v-else description="暂无成员成本数据" />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.stat-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 16px;
  margin-bottom: 16px;
}
.chart-row {
  margin-bottom: 16px;
}
</style>
