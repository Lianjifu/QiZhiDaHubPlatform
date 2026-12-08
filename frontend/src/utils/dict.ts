/** 枚举字典：状态码 → 中文标签与标签颜色。 */

export type DictItem = { label: string; color: string }

/** 通用状态字典（多个实体共用同一套状态机取值）。 */
export const STATUS_DICT: Record<string, DictItem> = {
  active: { label: '启用', color: 'success' },
  inactive: { label: '停用', color: 'info' },
  disabled: { label: '禁用', color: 'info' },
  revoked: { label: '已吊销', color: 'danger' },
  expired: { label: '已过期', color: 'info' },
  pending: { label: '待处理', color: 'warning' },
  draft: { label: '草稿', color: 'info' },
  published: { label: '已发布', color: 'success' },
  scheduled: { label: '已排期', color: 'warning' },
  withdrawn: { label: '已撤回', color: 'info' },
  issued: { label: '已开具', color: 'success' },
  paid: { label: '已支付', color: 'success' },
  void: { label: '已作废', color: 'danger' },
  refunded: { label: '已退款', color: 'warning' },
  unbilled: { label: '未出账', color: 'info' },
  billed: { label: '已出账', color: 'success' },
  settled: { label: '已结算', color: 'success' },
  open: { label: '未处理', color: 'warning' },
  acked: { label: '已确认', color: 'success' },
  silenced: { label: '已静默', color: 'info' },
  resolved: { label: '已解决', color: 'success' },
  closed: { label: '已关闭', color: 'info' },
  processing: { label: '处理中', color: 'primary' },
  approved: { label: '已通过', color: 'success' },
  rejected: { label: '已驳回', color: 'danger' },
  applied: { label: '已执行', color: 'success' },
  reverted: { label: '已回滚', color: 'info' },
  auto: { label: '自动处理', color: 'info' },
  block: { label: '拦截', color: 'danger' },
  warn: { label: '告警', color: 'warning' },
  pass: { label: '放行', color: 'success' },
  mask: { label: '脱敏', color: 'primary' },
  replace: { label: '替换', color: 'primary' },
}

/** 取字典项；未知取值原样作为标签。 */
export function dictItem(value?: string | null, dict: Record<string, DictItem> = STATUS_DICT): DictItem {
  if (!value) return { label: '-', color: 'info' }
  return dict[value] ?? { label: value, color: 'info' }
}

/** 风险等级字典。 */
export const RISK_LEVEL_DICT: Record<string, DictItem> = {
  low: { label: '低', color: 'success' },
  medium: { label: '中', color: 'warning' },
  high: { label: '高', color: 'danger' },
  critical: { label: '严重', color: 'danger' },
}

/** 告警级别字典。 */
export const SEVERITY_DICT: Record<string, DictItem> = {
  info: { label: '提示', color: 'info' },
  warning: { label: '警告', color: 'warning' },
  critical: { label: '严重', color: 'danger' },
}

/** 布尔字典。 */
export const BOOL_DICT: Record<string, DictItem> = {
  true: { label: '是', color: 'success' },
  false: { label: '否', color: 'info' },
}

/** 表单下拉选项：与后端枚举一一对应。 */

export const STATUS_OPTIONS = [
  { label: '启用', value: 'active' },
  { label: '停用', value: 'inactive' },
  { label: '禁用', value: 'disabled' },
  { label: '待处理', value: 'pending' },
  { label: '已归档', value: 'archived' },
]

export const ORG_STATUS_OPTIONS = [
  { label: '正常', value: 'active' },
  { label: '已暂停', value: 'suspended' },
  { label: '已关闭', value: 'closed' },
]

export const MEMBER_STATUS_OPTIONS = [
  { label: '正常', value: 'active' },
  { label: '已禁用', value: 'disabled' },
  { label: '待激活', value: 'pending' },
]

export const VIRTUAL_MODEL_STATUS_OPTIONS = [
  { label: '草稿', value: 'draft' },
  { label: '已发布', value: 'published' },
  { label: '已禁用', value: 'disabled' },
]

export const ROUTE_STRATEGY_OPTIONS = [
  { label: '加权', value: 'weighted' },
  { label: '轮询', value: 'round_robin' },
  { label: '故障转移', value: 'failover' },
  { label: '最低成本', value: 'least_cost' },
  { label: '最低延迟', value: 'lowest_latency' },
]

export const SUBSCRIPTION_STATUS_OPTIONS = [
  { label: '待生效', value: 'pending' },
  { label: '生效中', value: 'active' },
  { label: '已到期', value: 'expired' },
  { label: '已取消', value: 'canceled' },
]

export const INVOICE_STATUS_OPTIONS = [
  { label: '草稿', value: 'draft' },
  { label: '已开具', value: 'issued' },
  { label: '已支付', value: 'paid' },
  { label: '已作废', value: 'void' },
  { label: '已退款', value: 'refunded' },
]

export const CHANGE_STATUS_OPTIONS = [
  { label: '草稿', value: 'draft' },
  { label: '待审批', value: 'pending' },
  { label: '已通过', value: 'approved' },
  { label: '已驳回', value: 'rejected' },
  { label: '已执行', value: 'applied' },
  { label: '已回滚', value: 'reverted' },
]

export const TICKET_STATUS_OPTIONS = [
  { label: '待处理', value: 'open' },
  { label: '待跟进', value: 'pending' },
  { label: '处理中', value: 'processing' },
  { label: '已解决', value: 'resolved' },
  { label: '已关闭', value: 'closed' },
]

export const TICKET_PRIORITY_OPTIONS = [
  { label: '低', value: 'low' },
  { label: '中', value: 'medium' },
  { label: '高', value: 'high' },
  { label: '紧急', value: 'urgent' },
]

export const ACTION_OPTIONS = [
  { label: '放行', value: 'pass' },
  { label: '告警', value: 'warn' },
  { label: '拦截', value: 'block' },
  { label: '脱敏', value: 'mask' },
  { label: '替换', value: 'replace' },
]

export const REVIEW_DECISION_OPTIONS = [
  { label: '通过', value: 'approved' },
  { label: '驳回', value: 'rejected' },
]

export const BILLING_CYCLE_OPTIONS = [
  { label: '按月', value: 'monthly' },
  { label: '按年', value: 'yearly' },
]

export const PROTOCOL_OPTIONS = [
  { label: 'OpenAI 兼容', value: 'openai-compatible' },
  { label: 'Anthropic 原生', value: 'anthropic' },
  { label: '自定义', value: 'custom' },
]
