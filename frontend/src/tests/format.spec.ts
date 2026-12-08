import { describe, expect, it } from 'vitest'
import {
  formatCount,
  formatDate,
  formatDateTime,
  formatDuration,
  formatJson,
  formatMoney,
  formatPercent,
} from '@/utils/format'

describe('format', () => {
  it('格式化金额并加千分位', () => {
    expect(formatMoney(1234.5)).toBe('¥1,234.50')
    expect(formatMoney(0)).toBe('¥0.00')
    expect(formatMoney(null)).toBe('-')
  })

  it('格式化日期时间', () => {
    expect(formatDateTime('2026-12-08T03:04:05Z')).toMatch(/^\d{4}-\d{2}-\d{2} /)
    expect(formatDate('2026-12-08')).toMatch(/^\d{4}-\d{2}-\d{2}$/)
    expect(formatDateTime(null)).toBe('-')
    expect(formatDateTime('不是日期')).toBe('不是日期')
  })

  it('格式化数值与耗时', () => {
    expect(formatCount(12345)).toBe('1.2万')
    expect(formatCount(999)).toBe('999')
    expect(formatDuration(500)).toBe('500ms')
    expect(formatDuration(1500)).toBe('1.50s')
    expect(formatPercent(0.1234)).toBe('12.34%')
  })

  it('格式化 JSON 字段', () => {
    expect(formatJson({ a: 1 })).toBe('{"a":1}')
    expect(formatJson('text')).toBe('text')
    expect(formatJson(null)).toBe('-')
  })
})
