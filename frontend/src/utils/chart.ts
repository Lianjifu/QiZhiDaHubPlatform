/**
 * 图表配色。
 *
 * ECharts 走 canvas，无法直接读 CSS 变量，这里镜像设计令牌里的 `--chart-*`
 * 与品牌色，并按深浅主题各给一套；改主题时只改这一处。
 */
export interface ChartPalette {
  brand: string
  info: string
  success: string
  warning: string
  danger: string
  purple: string
  neutral: string
  grid: string
  text: string
}

const LIGHT: ChartPalette = {
  brand: '#4f46e5',
  info: '#0ea5e9',
  success: '#10b981',
  warning: '#f59e0b',
  danger: '#ef4444',
  purple: '#8b5cf6',
  neutral: '#94a3b8',
  grid: '#e2e8f0',
  text: '#64748b',
}

const DARK: ChartPalette = {
  brand: '#6366f1',
  info: '#38bdf8',
  success: '#34d399',
  warning: '#fbbf24',
  danger: '#f87171',
  purple: '#a78bfa',
  neutral: '#64748b',
  grid: '#2a3654',
  text: '#8896b3',
}

/** 按主题取色。 */
export function chartColors(dark: boolean): ChartPalette {
  return dark ? DARK : LIGHT
}

/** 分类色序：饼图与多系列按序取色。 */
export function chartSeries(dark: boolean): string[] {
  const palette = chartColors(dark)
  return [
    palette.brand,
    palette.info,
    palette.success,
    palette.warning,
    palette.purple,
    palette.neutral,
  ]
}

/** 坐标轴刻度文字。 */
export function axisLabelStyle(dark: boolean): { color: string } {
  return { color: chartColors(dark).text }
}

/** 网格分割线。 */
export function splitLineStyle(dark: boolean): { lineStyle: { color: string } } {
  return { lineStyle: { color: chartColors(dark).grid } }
}

/** 图例文字。 */
export function legendTextStyle(dark: boolean): { color: string } {
  return { color: chartColors(dark).text }
}
