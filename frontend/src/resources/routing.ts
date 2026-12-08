/** 路由策略域的资源描述符：路由规则、重试降级与熔断策略、灰度发布。 */
import { ElMessage } from 'element-plus'
import { ROUTE_STRATEGY_OPTIONS, STATUS_DICT, STATUS_OPTIONS } from '@/utils/dict'
import type { ResourceDef } from '@/resources/types'

/** 受变更管控资源的统一提示文案。 */
export const CHANGE_CONTROL_MESSAGE =
  '该资源受变更管控，修改需通过「变更申请 → 审批 → 执行」流程完成'

/** 路由策略字典（分发策略）。 */
export const ROUTE_STRATEGY_DICT: Record<string, { label: string; color: string }> = {
  weighted: { label: '加权', color: 'primary' },
  round_robin: { label: '轮询', color: 'primary' },
  failover: { label: '故障转移', color: 'warning' },
  least_cost: { label: '最低成本', color: 'success' },
  lowest_latency: { label: '最低延迟', color: 'success' },
}

/** 路由规则状态字典。 */
export const ROUTE_STATUS_DICT: Record<string, { label: string; color: string }> = {
  enabled: { label: '启用', color: 'success' },
  active: { label: '启用', color: 'success' },
  disabled: { label: '停用', color: 'info' },
  inactive: { label: '停用', color: 'info' },
}

/** 路由规则状态下拉选项。 */
export const ROUTE_STATUS_OPTIONS = [
  { label: '启用', value: 'enabled' },
  { label: '停用', value: 'disabled' },
]

/** 熔断器状态字典。 */
export const BREAKER_STATE_DICT: Record<string, { label: string; color: string }> = {
  closed: { label: '正常', color: 'success' },
  open: { label: '已熔断', color: 'danger' },
  half_open: { label: '半开试探', color: 'warning' },
}

/** 熔断器状态下拉选项。 */
export const BREAKER_STATE_OPTIONS = [
  { label: '正常', value: 'closed' },
  { label: '已熔断', value: 'open' },
  { label: '半开试探', value: 'half_open' },
]

/** 退避策略字典。 */
export const BACKOFF_DICT: Record<string, { label: string; color: string }> = {
  fixed: { label: '固定间隔', color: 'info' },
  linear: { label: '线性退避', color: 'primary' },
  exponential: { label: '指数退避', color: 'warning' },
}

/** 退避策略下拉选项。 */
export const BACKOFF_OPTIONS = [
  { label: '固定间隔', value: 'fixed' },
  { label: '线性退避', value: 'linear' },
  { label: '指数退避', value: 'exponential' },
]

/** 灰度发布状态字典。 */
export const GRAY_STATUS_DICT: Record<string, { label: string; color: string }> = {
  planned: { label: '待发布', color: 'warning' },
  running: { label: '灰度中', color: 'primary' },
  paused: { label: '已暂停', color: 'info' },
  finished: { label: '已完成', color: 'success' },
  rolled_back: { label: '已回滚', color: 'danger' },
}

/** 灰度发布状态下拉选项（与后端 GrayReleaseStatusUpdate 的取值一致）。 */
export const GRAY_STATUS_OPTIONS = [
  { label: '待发布', value: 'planned' },
  { label: '灰度中', value: 'running' },
  { label: '已暂停', value: 'paused' },
  { label: '已完成', value: 'finished' },
  { label: '已回滚', value: 'rolled_back' },
]

/** 受变更管控的行内提示操作。 */
function changeControlAction(): ResourceDef['rowActions'] {
  return [
    {
      label: '变更管控',
      type: 'info',
      handler: () => {
        ElMessage.info(CHANGE_CONTROL_MESSAGE)
      },
    },
  ]
}

export const routesResource: ResourceDef = {
  key: 'routes',
  title: '路由规则',
  path: '/routing/routes',
  permission: { read: 'routing:route:read', write: 'routing:route:write' },
  // 路由规则受变更管控：可以新建，修改与删除须走变更申请流程
  creatable: true,
  editable: false,
  deletable: false,
  columns: [
    { prop: 'code', label: '路由编码', width: 140 },
    { prop: 'name', label: '路由名称', width: 160 },
    { prop: 'priority', label: '优先级', width: 90, type: 'number' },
    { prop: 'strategy', label: '分发策略', width: 120, type: 'tag', dict: ROUTE_STRATEGY_DICT },
    { prop: 'target_type', label: '目标类型', width: 110 },
    { prop: 'target_ids', label: '目标列表', minWidth: 200, type: 'json' },
    { prop: 'fallback_policy_id', label: '降级策略 ID', width: 200 },
    { prop: 'status', label: '状态', width: 100, type: 'tag', dict: ROUTE_STATUS_DICT },
    { prop: 'description', label: '描述', minWidth: 160 },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'name', label: '路由名称', required: true },
    { name: 'code', label: '路由编码', required: true, createOnly: true, tip: '全局唯一，如 chat-default' },
    { name: 'priority', label: '优先级', type: 'number', defaultValue: 0, tip: '数值越小越优先' },
    { name: 'strategy', label: '分发策略', type: 'select', options: ROUTE_STRATEGY_OPTIONS },
    { name: 'target_type', label: '目标类型', defaultValue: 'model', tip: '如 model / virtual_model' },
    {
      name: 'target_ids',
      label: '目标 ID 列表',
      type: 'json',
      tip: 'JSON 数组，如 ["模型A的ID","模型B的ID"]',
    },
    {
      name: 'weights',
      label: '权重配置',
      type: 'json',
      tip: 'JSON 对象，如 {"模型A的ID": 80, "模型B的ID": 20}',
    },
    { name: 'fallback_policy_id', label: '降级策略 ID' },
    {
      name: 'match_conditions',
      label: '匹配条件',
      type: 'json',
      tip: 'JSON 对象，如 {"tenant": "org-1"}',
    },
    { name: 'description', label: '描述', type: 'textarea' },
  ],
  rowActions: changeControlAction(),
}

export const fallbacksResource: ResourceDef = {
  key: 'fallback-policies',
  title: '降级策略',
  path: '/routing/fallback-policies',
  permission: { read: 'routing:fallback:read', write: 'routing:fallback:write' },
  columns: [
    { prop: 'code', label: '策略编码', width: 140 },
    { prop: 'name', label: '策略名称', width: 160 },
    { prop: 'max_retries', label: '最大重试次数', width: 120, type: 'number' },
    { prop: 'retry_status_codes', label: '重试状态码', width: 140, type: 'json' },
    { prop: 'timeout_ms', label: '超时(ms)', width: 110, type: 'number' },
    { prop: 'backoff_strategy', label: '退避策略', width: 110, type: 'tag', dict: BACKOFF_DICT },
    { prop: 'backoff_ms', label: '退避间隔(ms)', width: 130, type: 'number' },
    { prop: 'breaker_threshold', label: '熔断阈值', width: 110, type: 'number' },
    { prop: 'breaker_cooldown_ms', label: '熔断冷却(ms)', width: 140, type: 'number' },
    { prop: 'breaker_state', label: '熔断状态', width: 110, type: 'tag', dict: BREAKER_STATE_DICT },
    { prop: 'order_index', label: '降级顺序', width: 100, type: 'number' },
    { prop: 'status', label: '状态', width: 100, type: 'tag', dict: STATUS_DICT },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'name', label: '策略名称', required: true },
    { name: 'code', label: '策略编码', required: true, createOnly: true },
    { name: 'max_retries', label: '最大重试次数', type: 'number', defaultValue: 1 },
    {
      name: 'retry_status_codes',
      label: '触发重试的状态码',
      type: 'json',
      tip: 'JSON 数组，如 [500, 502, 503]',
    },
    { name: 'timeout_ms', label: '超时时间(ms)', type: 'number', defaultValue: 30000 },
    { name: 'backoff_strategy', label: '退避策略', type: 'select', options: BACKOFF_OPTIONS },
    { name: 'backoff_ms', label: '退避间隔(ms)', type: 'number', defaultValue: 500 },
    { name: 'breaker_threshold', label: '熔断阈值', type: 'number', defaultValue: 5 },
    { name: 'breaker_cooldown_ms', label: '熔断冷却时间(ms)', type: 'number', defaultValue: 30000 },
    { name: 'breaker_state', label: '熔断状态', type: 'select', options: BREAKER_STATE_OPTIONS, editOnly: true },
    { name: 'order_index', label: '降级顺序', type: 'number', defaultValue: 0 },
    { name: 'status', label: '状态', type: 'select', options: STATUS_OPTIONS, editOnly: true },
  ],
}

export const grayReleasesResource: ResourceDef = {
  key: 'gray-releases',
  title: '灰度发布',
  path: '/routing/gray-releases',
  permission: { read: 'routing:gray:read', write: 'routing:gray:write' },
  columns: [
    { prop: 'name', label: '灰度名称', width: 160 },
    { prop: 'route_id', label: '路由 ID', width: 220 },
    { prop: 'target_model_id', label: '目标模型 ID', width: 220 },
    {
      prop: 'traffic_percent',
      label: '流量比例',
      width: 100,
      formatter: (row) => `${row.traffic_percent ?? 0}%`,
    },
    { prop: 'dimension', label: '灰度维度', minWidth: 180, type: 'json' },
    { prop: 'start_at', label: '开始时间', width: 170, type: 'datetime' },
    { prop: 'end_at', label: '结束时间', width: 170, type: 'datetime' },
    { prop: 'status', label: '状态', width: 110, type: 'tag', dict: GRAY_STATUS_DICT },
    { prop: 'description', label: '描述', minWidth: 160 },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'name', label: '灰度名称', required: true },
    { name: 'route_id', label: '路由 ID', required: true, tip: '灰度所依附的路由规则 ID' },
    { name: 'target_model_id', label: '目标模型 ID', required: true },
    {
      name: 'traffic_percent',
      label: '流量比例(%)',
      type: 'number',
      min: 0,
      max: 100,
      defaultValue: 0,
    },
    {
      name: 'dimension',
      label: '灰度维度',
      type: 'json',
      tip: 'JSON 对象，如 {"user_id": "u-1"}',
    },
    { name: 'start_at', label: '开始时间', type: 'datetime' },
    { name: 'end_at', label: '结束时间', type: 'datetime' },
    { name: 'description', label: '描述', type: 'textarea' },
  ],
}
