/** 概览域（运营总览 / 异常与告警）的描述符与数据类型。 */
import { httpPost } from '@/api/client'
import { SEVERITY_DICT, STATUS_DICT } from '@/utils/dict'
import type { ResourceDef } from '@/resources/types'

/** 告警级别筛选项。 */
export const SEVERITY_OPTIONS = [
  { label: '提示', value: 'info' },
  { label: '警告', value: 'warning' },
  { label: '严重', value: 'critical' },
]

/** 告警状态筛选项。 */
export const ALERT_STATUS_OPTIONS = [
  { label: '未处理', value: 'open' },
  { label: '已确认', value: 'acked' },
  { label: '已静默', value: 'silenced' },
  { label: '已解决', value: 'resolved' },
]

/** 告警类型（后端取自告警规则的指标名）中文映射。 */
const ALERT_TYPE_LABELS: Record<string, string> = {
  error_rate: '错误率',
  latency: '响应延迟',
  p95_latency: 'P95 延迟',
  cost: '成本',
  token_usage: 'Token 用量',
  quota: '额度',
}

/** 告警类型展示：命中映射则给中文，否则原样返回。 */
export function alertTypeLabel(value: unknown): string {
  const key = String(value ?? '')
  if (!key) return '-'
  return ALERT_TYPE_LABELS[key] ?? key
}

/** 告警实例。 */
export interface AlertItem {
  id: string
  rule_id: string | null
  alert_type: string
  severity: string
  title: string
  description: string | null
  status: string
  resource_type: string | null
  resource_id: string | null
  metric_value: number | null
  threshold: number | null
  triggered_at: string
  acked_by: string | null
  acked_at: string | null
  silenced_until: string | null
  resolved_at: string | null
  created_at: string
}

/** 运营数据总览。 */
export interface DashboardSummary {
  total_requests: number
  success_rate: number
  avg_latency_ms: number
  p95_latency_ms: number
  total_tokens: number
  total_cost: number
  currency: string
  active_alerts: number
  active_virtual_models: number
  active_members: number
  quota_usage_ratio: number
}

/** 趋势曲线上的一个点。 */
export interface TrendPoint {
  date: string
  value: number
}

/** 运营趋势。 */
export interface TrendResponse {
  metric: string
  days: number
  series: TrendPoint[]
}

/** 告警列表资源（只读 + 行内确认/静默）。 */
export const alertsResource: ResourceDef = {
  key: 'alerts',
  title: '告警',
  path: '/overview/alerts',
  permission: { read: 'overview:read' },
  creatable: false,
  editable: false,
  deletable: false,
  /** 告警为系统产生，页面不提供表单。 */
  fields: [],
  searchPlaceholder: '搜索告警标题或告警类型',
  columns: [
    { prop: 'severity', label: '级别', width: 90, type: 'tag', dict: SEVERITY_DICT },
    { prop: 'title', label: '告警标题', minWidth: 220 },
    { prop: 'alert_type', label: '告警类型', width: 120, formatter: (row) => alertTypeLabel(row.alert_type) },
    { prop: 'status', label: '状态', width: 100, type: 'tag', dict: STATUS_DICT },
    { prop: 'resource_type', label: '对象类型', width: 120 },
    { prop: 'metric_value', label: '指标值', width: 110, type: 'number' },
    { prop: 'threshold', label: '阈值', width: 110, type: 'number' },
    { prop: 'triggered_at', label: '触发时间', width: 170, type: 'datetime' },
    { prop: 'acked_at', label: '确认时间', width: 170, type: 'datetime' },
    { prop: 'silenced_until', label: '静默至', width: 170, type: 'datetime' },
    { prop: 'description', label: '描述', minWidth: 240 },
  ],
  rowActions: [
    {
      label: '确认',
      type: 'primary',
      permission: 'overview:alert:ack',
      confirm: '确认后该告警将被标记为「已确认」，确认继续吗？',
      hidden: (row) => row.status === 'acked' || row.status === 'resolved',
      handler: async ({ row, reload }) => {
        await httpPost(`/overview/alerts/${row.id}/ack`, { comment: null })
        await reload()
      },
    },
    {
      label: '静默',
      type: 'info',
      permission: 'overview:alert:ack',
      confirm: '静默后该告警在 30 分钟内不再提醒，确认静默吗？',
      hidden: (row) => row.status === 'resolved',
      handler: async ({ row, reload }) => {
        await httpPost(`/overview/alerts/${row.id}/silence`, { minutes: 30 })
        await reload()
      },
    },
  ],
}
