<script setup lang="ts">
/**
 * 运营总览。
 *
 * 顶部为核心运营指标（当日调用量、成功率、延迟、成本、成员与配额），
 * 下方为运营趋势（调用量 / Token 消耗）、配额使用率、告警级别分布与单次调用平均 Token。
 */
import { computed, onMounted, ref, watch } from 'vue'
import type { EChartsOption } from 'echarts'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import BaseChart from '@/views/overview/components/BaseChart.vue'
import { httpGet, httpPage } from '@/api/client'
import { SEVERITY_DICT } from '@/utils/dict'
import { formatCount, formatDuration, formatMoney, formatPercent } from '@/utils/format'
import { axisLabelStyle, chartColors, legendTextStyle, splitLineStyle } from '@/utils/chart'
import { useAppStore } from '@/stores/app'
import type { AlertItem, DashboardSummary, TrendPoint, TrendResponse } from '@/resources/overview'

const app = useAppStore()

/** 告警级别对应的图表配色，与 el-tag 保持一致。 */
function severityColor(severity: string, palette: ReturnType<typeof chartColors>): string {
  if (severity === 'critical') return palette.danger
  if (severity === 'warning') return palette.warning
  return palette.neutral
}

const loading = ref(false)
const trendLoading = ref(false)
/** 趋势统计窗口（天）。 */
const days = ref(7)
const summary = ref<DashboardSummary | null>(null)
const callSeries = ref<TrendPoint[]>([])
const tokenSeries = ref<TrendPoint[]>([])
const alertRows = ref<AlertItem[]>([])
const alertTotal = ref(0)

async function load(): Promise<void> {
  loading.value = true
  try {
    const [data, calls, tokens, alerts] = await Promise.all([
      httpGet<DashboardSummary>('/overview/dashboard'),
      httpGet<TrendResponse>('/overview/trend', { metric: 'calls', days: days.value }),
      httpGet<TrendResponse>('/overview/trend', { metric: 'tokens', days: days.value }),
      httpPage<AlertItem>('/overview/alerts', { page: 1, page_size: 200 }),
    ])
    summary.value = data
    callSeries.value = calls.series ?? []
    tokenSeries.value = tokens.series ?? []
    alertRows.value = alerts.items ?? []
    alertTotal.value = alerts.total ?? 0
  } catch {
    // 错误已由请求层提示
  } finally {
    loading.value = false
  }
}

async function loadTrend(): Promise<void> {
  trendLoading.value = true
  try {
    const [calls, tokens] = await Promise.all([
      httpGet<TrendResponse>('/overview/trend', { metric: 'calls', days: days.value }),
      httpGet<TrendResponse>('/overview/trend', { metric: 'tokens', days: days.value }),
    ])
    callSeries.value = calls.series ?? []
    tokenSeries.value = tokens.series ?? []
  } catch {
    // 错误已由请求层提示
  } finally {
    trendLoading.value = false
  }
}

onMounted(load)
watch(days, () => {
  void loadTrend()
})

// ------------------------------------------------------------ 指标

const currencySymbol = computed(() => {
  const currency = summary.value?.currency ?? 'CNY'
  return currency === 'CNY' ? '¥' : `${currency} `
})

const successTone = computed<'success' | 'warning' | 'danger'>(() => {
  const rate = summary.value?.success_rate ?? 0
  if (rate >= 0.99) return 'success'
  if (rate >= 0.95) return 'warning'
  return 'danger'
})

const quotaTone = computed<'default' | 'warning' | 'danger'>(() => {
  const ratio = summary.value?.quota_usage_ratio ?? 0
  if (ratio >= 0.9) return 'danger'
  if (ratio >= 0.75) return 'warning'
  return 'default'
})

const alertTone = computed<'default' | 'danger'>(() =>
  (summary.value?.active_alerts ?? 0) > 0 ? 'danger' : 'default',
)

// ------------------------------------------------------------ 趋势

/** 两条曲线的日期并集，按时间升序。 */
const trendDates = computed<string[]>(() => {
  const dates = new Set<string>()
  callSeries.value.forEach((point) => dates.add(point.date))
  tokenSeries.value.forEach((point) => dates.add(point.date))
  return [...dates].sort()
})

const callMap = computed<Map<string, number>>(
  () => new Map(callSeries.value.map((point) => [point.date, point.value])),
)

const tokenMap = computed<Map<string, number>>(
  () => new Map(tokenSeries.value.map((point) => [point.date, point.value])),
)

const trendOption = computed<EChartsOption>(() => {
  const palette = chartColors(app.isDark)
  return {
  tooltip: { trigger: 'axis' },
  legend: { data: ['调用量', 'Token 消耗'], bottom: 0, textStyle: legendTextStyle(app.isDark) },
  grid: { left: 56, right: 60, top: 40, bottom: 56 },
  xAxis: {
    type: 'category',
    data: trendDates.value,
    axisLabel: { hideOverlap: true, ...axisLabelStyle(app.isDark) },
    axisLine: { lineStyle: { color: palette.grid } },
  },
  yAxis: [
    {
      type: 'value',
      name: '调用量',
      minInterval: 1,
      nameTextStyle: axisLabelStyle(app.isDark),
      axisLabel: axisLabelStyle(app.isDark),
      splitLine: splitLineStyle(app.isDark),
    },
    {
      type: 'value',
      name: 'Token',
      nameTextStyle: axisLabelStyle(app.isDark),
      axisLabel: axisLabelStyle(app.isDark),
      splitLine: { show: false },
    },
  ],
  series: [
    {
      name: '调用量',
      type: 'bar',
      itemStyle: { color: palette.brand, borderRadius: [4, 4, 0, 0] },
      data: trendDates.value.map((date) => callMap.value.get(date) ?? 0),
    },
    {
      name: 'Token 消耗',
      type: 'line',
      yAxisIndex: 1,
      smooth: true,
      itemStyle: { color: palette.info },
      lineStyle: { color: palette.info },
      areaStyle: { color: palette.info, opacity: 0.08 },
      data: trendDates.value.map((date) => tokenMap.value.get(date) ?? 0),
    },
  ],
  }
})

/** 单次调用的平均 Token 消耗。 */
const avgTokensOption = computed<EChartsOption>(() => {
  const palette = chartColors(app.isDark)
  return {
  tooltip: {
    trigger: 'axis',
    valueFormatter: (value) => (value === null || value === undefined ? '-' : String(value)),
  },
  grid: { left: 56, right: 24, top: 32, bottom: 40 },
  xAxis: {
    type: 'category',
    data: trendDates.value,
    axisLabel: { hideOverlap: true, ...axisLabelStyle(app.isDark) },
    axisLine: { lineStyle: { color: palette.grid } },
  },
  yAxis: {
    type: 'value',
    name: 'Token/次',
    nameTextStyle: axisLabelStyle(app.isDark),
    axisLabel: axisLabelStyle(app.isDark),
    splitLine: splitLineStyle(app.isDark),
  },
  series: [
    {
      name: '单次调用平均 Token',
      type: 'line',
      smooth: true,
      itemStyle: { color: palette.warning },
      lineStyle: { color: palette.warning },
      areaStyle: { color: palette.warning, opacity: 0.1 },
      data: trendDates.value.map((date) => {
        const calls = callMap.value.get(date) ?? 0
        if (calls <= 0) return null
        return Math.round((tokenMap.value.get(date) ?? 0) / calls)
      }),
    },
  ],
  }
})

/** 配额使用率仪表盘。 */
const quotaOption = computed<EChartsOption>(() => {
  const percent = Math.round((summary.value?.quota_usage_ratio ?? 0) * 100)
  const palette = chartColors(app.isDark)
  const color = percent >= 90 ? palette.danger : percent >= 75 ? palette.warning : palette.brand
  return {
    series: [
      {
        type: 'gauge',
        startAngle: 210,
        endAngle: -30,
        min: 0,
        max: 100,
        radius: '90%',
        progress: { show: true, width: 16, itemStyle: { color } },
        axisLine: { lineStyle: { width: 16, color: [[1, palette.grid]] } },
        pointer: { width: 5 },
        axisTick: { show: false },
        splitLine: { length: 12 },
        axisLabel: { distance: 18, formatter: '{value}%' },
        detail: {
          valueAnimation: true,
          fontSize: 26,
          offsetCenter: [0, '65%'],
          formatter: '{value}%',
        },
        title: { show: true, offsetCenter: [0, '88%'], fontSize: 13 },
        data: [{ value: percent, name: '配额使用率' }],
      },
    ],
  }
})

/** 告警级别分布。 */
const severityOption = computed<EChartsOption>(() => {
  const palette = chartColors(app.isDark)
  const counts = new Map<string, number>()
  alertRows.value.forEach((alert) => {
    const key = alert.severity || 'info'
    counts.set(key, (counts.get(key) ?? 0) + 1)
  })
  const data = [...counts.entries()].map(([severity, value]) => ({
    name: SEVERITY_DICT[severity]?.label ?? severity,
    value,
    itemStyle: { color: severityColor(severity, palette) },
  }))
  return {
    tooltip: { trigger: 'item', formatter: '{b}：{c} 条（{d}%）' },
    legend: { bottom: 0 },
    series: [
      {
        type: 'pie',
        radius: ['45%', '68%'],
        center: ['50%', '45%'],
        avoidLabelOverlap: true,
        label: { formatter: '{b}\n{c} 条' },
        data,
      },
    ],
  }
})

/** 分布统计是否只覆盖了部分告警。 */
const severityCoverage = computed(() =>
  alertTotal.value > alertRows.value.length
    ? `基于最近 ${alertRows.value.length} 条告警（共 ${alertTotal.value} 条）`
    : `基于全部 ${alertTotal.value} 条告警`,
)
</script>

<template>
  <div v-loading="loading">
    <PageHeader title="运营总览" description="查看当日运营指标与近期的调用、成本与告警分布">
      <template #actions>
        <el-radio-group v-model="days" size="small">
          <el-radio-button :value="7">近 7 天</el-radio-button>
          <el-radio-button :value="14">近 14 天</el-radio-button>
          <el-radio-button :value="30">近 30 天</el-radio-button>
        </el-radio-group>
        <el-button type="primary" plain @click="load">刷新</el-button>
      </template>
    </PageHeader>

    <el-row :gutter="12" class="stat-grid">
      <el-col :xs="24" :sm="12" :lg="8" :xl="6">
        <StatCard
          label="今日调用量"
          :value="formatCount(summary?.total_requests ?? 0)"
          hint="自今日 0 点起累计的调用次数"
        />
      </el-col>
      <el-col :xs="24" :sm="12" :lg="8" :xl="6">
        <StatCard
          label="调用成功率"
          :value="formatPercent(summary?.success_rate ?? 0)"
          :tone="successTone"
          hint="成功调用数 / 总调用数"
        />
      </el-col>
      <el-col :xs="24" :sm="12" :lg="8" :xl="6">
        <StatCard
          label="平均延迟"
          :value="formatDuration(summary?.avg_latency_ms ?? 0)"
          :hint="`P95 延迟 ${formatDuration(summary?.p95_latency_ms ?? 0)}`"
        />
      </el-col>
      <el-col :xs="24" :sm="12" :lg="8" :xl="6">
        <StatCard
          label="今日 Token 消耗"
          :value="formatCount(summary?.total_tokens ?? 0)"
          hint="输入与输出 Token 合计"
        />
      </el-col>
      <el-col :xs="24" :sm="12" :lg="8" :xl="6">
        <StatCard
          label="今日成本"
          :value="formatMoney(summary?.total_cost ?? 0, currencySymbol)"
          :hint="`币种 ${summary?.currency ?? 'CNY'}`"
        />
      </el-col>
      <el-col :xs="24" :sm="12" :lg="8" :xl="6">
        <StatCard
          label="活跃成员"
          :value="summary?.active_members ?? 0"
          hint="状态为正常的成员数"
        />
      </el-col>
      <el-col :xs="24" :sm="12" :lg="8" :xl="6">
        <StatCard
          label="已发布虚拟模型"
          :value="summary?.active_virtual_models ?? 0"
          hint="对外提供服务的虚拟模型数"
        />
      </el-col>
      <el-col :xs="24" :sm="12" :lg="8" :xl="6">
        <StatCard
          label="活跃告警"
          :value="summary?.active_alerts ?? 0"
          :tone="alertTone"
          hint="未处理与已确认的告警数"
        />
      </el-col>
      <el-col :xs="24" :sm="12" :lg="8" :xl="6">
        <StatCard
          label="配额使用率"
          :value="formatPercent(summary?.quota_usage_ratio ?? 0)"
          :tone="quotaTone"
          hint="已用额度 / 总额度"
        />
      </el-col>
    </el-row>

    <el-row :gutter="12">
      <el-col :xs="24" :lg="16">
        <el-card shadow="never" class="chart-card">
          <template #header>
            <div class="card-header">
              <span>调用量与 Token 消耗趋势</span>
              <span v-loading="trendLoading" class="card-header-extra">近 {{ days }} 天</span>
            </div>
          </template>
          <BaseChart :option="trendOption" height="340px" />
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="8">
        <el-card shadow="never" class="chart-card">
          <template #header>
            <div class="card-header"><span>配额使用率</span></div>
          </template>
          <BaseChart :option="quotaOption" height="340px" />
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="12">
      <el-col :xs="24" :lg="12">
        <el-card shadow="never" class="chart-card">
          <template #header>
            <div class="card-header">
              <span>告警级别分布</span>
              <span class="card-header-extra">{{ severityCoverage }}</span>
            </div>
          </template>
          <BaseChart :option="severityOption" height="300px" />
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="12">
        <el-card shadow="never" class="chart-card">
          <template #header>
            <div class="card-header">
              <span>单次调用平均 Token</span>
              <span class="card-header-extra">近 {{ days }} 天</span>
            </div>
          </template>
          <BaseChart :option="avgTokensOption" height="300px" />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.stat-grid {
  margin-bottom: 12px;
}
.stat-grid :deep(.el-col) {
  margin-bottom: 12px;
}
.chart-card {
  margin-bottom: 12px;
}
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 14px;
  font-weight: 600;
}
.card-header-extra {
  color: var(--el-text-color-secondary);
  font-size: 12px;
  font-weight: 400;
}
</style>
