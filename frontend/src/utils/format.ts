/** 展示层格式化工具：时间、金额、数字。 */

const pad = (value: number): string => String(value).padStart(2, '0')

/** ISO 字符串 → `YYYY-MM-DD HH:mm:ss`，非法值原样返回。 */
export function formatDateTime(value?: string | null): string {
  if (!value) return '-'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return (
    `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ` +
    `${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`
  )
}

/** ISO 字符串 → `YYYY-MM-DD`。 */
export function formatDate(value?: string | null): string {
  if (!value) return '-'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

/** 金额展示，保留两位小数并加千分位。 */
export function formatMoney(value?: number | null, currency = '¥'): string {
  if (value === null || value === undefined) return '-'
  const fixed = Number(value).toFixed(2)
  const [int, dec] = fixed.split('.')
  const grouped = int.replace(/\B(?=(\d{3})+(?!\d))/g, ',')
  return `${currency}${grouped}.${dec}`
}

/** 大数字缩写：12345 → 1.2万。 */
export function formatCount(value?: number | null): string {
  if (value === null || value === undefined) return '-'
  if (Math.abs(value) >= 10000) return `${(value / 10000).toFixed(1)}万`
  return String(value)
}

/** 毫秒 → `123ms` / `1.2s`。 */
export function formatDuration(ms?: number | null): string {
  if (ms === null || ms === undefined) return '-'
  return ms >= 1000 ? `${(ms / 1000).toFixed(2)}s` : `${ms}ms`
}

/** 百分比：0.1234 → 12.34%。 */
export function formatPercent(value?: number | null, digits = 2): string {
  if (value === null || value === undefined) return '-'
  return `${(value * 100).toFixed(digits)}%`
}

/** JSON 字段的紧凑展示。 */
export function formatJson(value: unknown): string {
  if (value === null || value === undefined) return '-'
  if (typeof value === 'string') return value
  return JSON.stringify(value)
}
