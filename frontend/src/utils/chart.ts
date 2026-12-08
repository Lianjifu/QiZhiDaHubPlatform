/**
 * 图表配色。
 *
 * ECharts 走 canvas，无法直接读 CSS 变量，这里镜像设计令牌里的 `--chart-*`
 * 与品牌色，改主题时只改这一处。
 */
export const CHART_COLORS = {
  brand: '#4f46e5',
  info: '#0ea5e9',
  success: '#10b981',
  warning: '#f59e0b',
  danger: '#ef4444',
  purple: '#8b5cf6',
  neutral: '#94a3b8',
  grid: '#e2e8f0',
  text: '#64748b',
} as const

/** 分类色序：饼图与多系列按序取色。 */
export const CHART_SERIES = [
  CHART_COLORS.brand,
  CHART_COLORS.info,
  CHART_COLORS.success,
  CHART_COLORS.warning,
  CHART_COLORS.purple,
  CHART_COLORS.neutral,
] as const

/** 坐标轴刻度文字。 */
export const axisLabelStyle = { color: CHART_COLORS.text }

/** 网格分割线。 */
export const splitLineStyle = { lineStyle: { color: CHART_COLORS.grid } }

/** 图例文字。 */
export const legendTextStyle = { color: CHART_COLORS.text }
