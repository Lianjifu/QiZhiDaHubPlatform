/** 流量管控域的资源描述符：限流规则、算力额度、缓存策略、网关实例。 */
import { ElMessage } from 'element-plus'
import { STATUS_DICT, STATUS_OPTIONS } from '@/utils/dict'
import type { ResourceDef } from '@/resources/types'

/** 受变更管控资源的统一提示文案。 */
export const CHANGE_CONTROL_MESSAGE =
  '该资源受变更管控，修改需通过「变更申请 → 审批 → 执行」流程完成'

/** 限流维度字典。 */
export const RATE_LIMIT_SCOPE_DICT: Record<string, { label: string; color: string }> = {
  organization: { label: '组织', color: 'primary' },
  tenant: { label: '租户', color: 'primary' },
  department: { label: '部门', color: 'primary' },
  member: { label: '成员', color: 'info' },
  api_key: { label: 'API Key', color: 'info' },
  route: { label: '路由', color: 'info' },
  model: { label: '模型', color: 'info' },
  virtual_model: { label: '虚拟模型', color: 'info' },
}

/** 限流维度下拉选项。 */
export const RATE_LIMIT_SCOPE_OPTIONS = [
  { label: '组织', value: 'organization' },
  { label: '租户', value: 'tenant' },
  { label: '部门', value: 'department' },
  { label: '成员', value: 'member' },
  { label: 'API Key', value: 'api_key' },
  { label: '路由', value: 'route' },
  { label: '模型', value: 'model' },
  { label: '虚拟模型', value: 'virtual_model' },
]

/** 额度归属对象类型字典。 */
export const QUOTA_TARGET_DICT: Record<string, { label: string; color: string }> = {
  organization: { label: '组织', color: 'primary' },
  tenant: { label: '租户', color: 'primary' },
  department: { label: '部门', color: 'primary' },
  member: { label: '成员', color: 'info' },
  api_key: { label: 'API Key', color: 'info' },
  virtual_model: { label: '虚拟模型', color: 'info' },
}

/** 额度归属对象类型下拉选项。 */
export const QUOTA_TARGET_OPTIONS = [
  { label: '组织', value: 'organization' },
  { label: '租户', value: 'tenant' },
  { label: '部门', value: 'department' },
  { label: '成员', value: 'member' },
  { label: 'API Key', value: 'api_key' },
  { label: '虚拟模型', value: 'virtual_model' },
]

/** 额度类型字典。 */
export const QUOTA_TYPE_DICT: Record<string, { label: string; color: string }> = {
  token: { label: 'Token', color: 'primary' },
  request: { label: '请求次数', color: 'primary' },
  cost: { label: '金额', color: 'warning' },
  gpu: { label: '算力时长', color: 'warning' },
}

/** 额度类型下拉选项。 */
export const QUOTA_TYPE_OPTIONS = [
  { label: 'Token', value: 'token' },
  { label: '请求次数', value: 'request' },
  { label: '金额', value: 'cost' },
  { label: '算力时长', value: 'gpu' },
]

/** 额度重置周期字典。 */
export const RESET_CYCLE_DICT: Record<string, { label: string; color: string }> = {
  daily: { label: '每日', color: 'info' },
  weekly: { label: '每周', color: 'info' },
  monthly: { label: '每月', color: 'primary' },
  quarterly: { label: '每季度', color: 'primary' },
  yearly: { label: '每年', color: 'primary' },
}

/** 额度重置周期下拉选项。 */
export const RESET_CYCLE_OPTIONS = [
  { label: '每日', value: 'daily' },
  { label: '每周', value: 'weekly' },
  { label: '每月', value: 'monthly' },
  { label: '每季度', value: 'quarterly' },
  { label: '每年', value: 'yearly' },
]

/** 超额处理策略字典。 */
export const OVERAGE_POLICY_DICT: Record<string, { label: string; color: string }> = {
  notify: { label: '仅通知', color: 'info' },
  throttle: { label: '限速', color: 'warning' },
  reject: { label: '拒绝', color: 'danger' },
}

/** 超额处理策略下拉选项。 */
export const OVERAGE_POLICY_OPTIONS = [
  { label: '仅通知', value: 'notify' },
  { label: '限速', value: 'throttle' },
  { label: '拒绝', value: 'reject' },
]

/** 缓存模式字典。 */
export const CACHE_MODE_DICT: Record<string, { label: string; color: string }> = {
  exact: { label: '精确匹配', color: 'primary' },
  semantic: { label: '语义相似', color: 'success' },
}

/** 缓存模式下拉选项。 */
export const CACHE_MODE_OPTIONS = [
  { label: '精确匹配', value: 'exact' },
  { label: '语义相似', value: 'semantic' },
]

/** 网关实例健康状态字典。 */
export const INSTANCE_STATUS_DICT: Record<string, { label: string; color: string }> = {
  healthy: { label: '健康', color: 'success' },
  draining: { label: '下线中', color: 'warning' },
  unhealthy: { label: '异常', color: 'danger' },
  offline: { label: '离线', color: 'info' },
}

/** 网关实例健康状态下拉选项。 */
export const INSTANCE_STATUS_OPTIONS = [
  { label: '健康', value: 'healthy' },
  { label: '下线中', value: 'draining' },
  { label: '异常', value: 'unhealthy' },
  { label: '离线', value: 'offline' },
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

export const rateLimitsResource: ResourceDef = {
  key: 'rate-limit-rules',
  title: '限流规则',
  path: '/traffic/rate-limit-rules',
  permission: { read: 'traffic:ratelimit:read', write: 'traffic:ratelimit:write' },
  columns: [
    { prop: 'name', label: '规则名称', width: 160 },
    { prop: 'scope', label: '限流维度', width: 120, type: 'tag', dict: RATE_LIMIT_SCOPE_DICT },
    { prop: 'limit_value', label: '限流阈值', width: 110, type: 'number' },
    { prop: 'window_seconds', label: '时间窗口(秒)', width: 120, type: 'number' },
    { prop: 'route_id', label: '关联路由 ID', width: 200 },
    { prop: 'dimension', label: '限流维度参数', minWidth: 180, type: 'json' },
    { prop: 'priority', label: '优先级', width: 90, type: 'number' },
    { prop: 'status', label: '状态', width: 100, type: 'tag', dict: STATUS_DICT },
    { prop: 'description', label: '描述', minWidth: 160 },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'name', label: '规则名称', required: true },
    { name: 'scope', label: '限流维度', type: 'select', options: RATE_LIMIT_SCOPE_OPTIONS, required: true },
    { name: 'limit_value', label: '限流阈值', type: 'number', required: true, min: 0, tip: '窗口内允许的最大请求数' },
    { name: 'window_seconds', label: '时间窗口(秒)', type: 'number', defaultValue: 60 },
    { name: 'route_id', label: '关联路由 ID' },
    {
      name: 'dimension',
      label: '限流维度参数',
      type: 'json',
      tip: 'JSON 对象，如 {"api_key": "ak-001"}',
    },
    { name: 'priority', label: '优先级', type: 'number', defaultValue: 0 },
    { name: 'description', label: '描述', type: 'textarea' },
    { name: 'status', label: '状态', type: 'select', options: STATUS_OPTIONS, editOnly: true },
  ],
}

export const quotasResource: ResourceDef = {
  key: 'quotas',
  title: '算力额度',
  path: '/traffic/quotas',
  permission: { read: 'traffic:quota:read', write: 'traffic:quota:write' },
  // 算力额度受变更管控：可以新建，修改与删除须走变更申请流程
  creatable: true,
  editable: false,
  deletable: false,
  columns: [
    { prop: 'target_type', label: '归属类型', width: 120, type: 'tag', dict: QUOTA_TARGET_DICT },
    { prop: 'target_id', label: '归属对象 ID', width: 220 },
    { prop: 'quota_type', label: '额度类型', width: 120, type: 'tag', dict: QUOTA_TYPE_DICT },
    { prop: 'limit_value', label: '额度上限', width: 110, type: 'number' },
    { prop: 'used_value', label: '已用额度', width: 110, type: 'number' },
    {
      prop: 'usage',
      label: '使用率',
      width: 100,
      formatter: (row) => {
        const limit = Number(row.limit_value ?? 0)
        const used = Number(row.used_value ?? 0)
        if (!limit) return '-'
        return `${((used / limit) * 100).toFixed(2)}%`
      },
    },
    { prop: 'reset_cycle', label: '重置周期', width: 110, type: 'tag', dict: RESET_CYCLE_DICT },
    { prop: 'reset_at', label: '下次重置时间', width: 170, type: 'datetime' },
    { prop: 'overage_policy', label: '超额策略', width: 110, type: 'tag', dict: OVERAGE_POLICY_DICT },
    { prop: 'status', label: '状态', width: 100, type: 'tag', dict: STATUS_DICT },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'target_type', label: '归属类型', type: 'select', options: QUOTA_TARGET_OPTIONS, required: true },
    { name: 'target_id', label: '归属对象 ID' },
    { name: 'quota_type', label: '额度类型', type: 'select', options: QUOTA_TYPE_OPTIONS, required: true },
    { name: 'limit_value', label: '额度上限', type: 'number', required: true, min: 0 },
    { name: 'reset_cycle', label: '重置周期', type: 'select', options: RESET_CYCLE_OPTIONS },
    {
      name: 'overage_policy',
      label: '超额策略',
      type: 'select',
      options: OVERAGE_POLICY_OPTIONS,
      defaultValue: 'notify',
    },
    { name: 'reset_at', label: '下次重置时间', type: 'datetime' },
    { name: 'status', label: '状态', type: 'select', options: STATUS_OPTIONS, editOnly: true },
  ],
  rowActions: changeControlAction(),
}

export const cachesResource: ResourceDef = {
  key: 'cache-policies',
  title: '缓存策略',
  path: '/traffic/cache-policies',
  permission: { read: 'traffic:cache:read', write: 'traffic:cache:write' },
  columns: [
    { prop: 'name', label: '策略名称', width: 160 },
    { prop: 'mode', label: '缓存模式', width: 110, type: 'tag', dict: CACHE_MODE_DICT },
    { prop: 'enabled', label: '是否启用', width: 100, type: 'bool' },
    { prop: 'ttl_seconds', label: '过期时间(秒)', width: 130, type: 'number' },
    { prop: 'similarity_threshold', label: '相似度阈值', width: 120, type: 'number' },
    { prop: 'scope', label: '作用范围', minWidth: 180, type: 'json' },
    { prop: 'bypass_conditions', label: '绕过条件', minWidth: 180, type: 'json' },
    { prop: 'status', label: '状态', width: 100, type: 'tag', dict: STATUS_DICT },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'name', label: '策略名称', required: true },
    { name: 'mode', label: '缓存模式', type: 'select', options: CACHE_MODE_OPTIONS },
    { name: 'enabled', label: '启用缓存', type: 'switch', defaultValue: true },
    { name: 'ttl_seconds', label: '过期时间(秒)', type: 'number', defaultValue: 300 },
    {
      name: 'similarity_threshold',
      label: '相似度阈值',
      type: 'number',
      tip: '语义缓存模式下的相似度下限，取值 0~1',
    },
    { name: 'scope', label: '作用范围', type: 'json', tip: 'JSON 对象，如 {"route_id": "r-1"}' },
    {
      name: 'bypass_conditions',
      label: '绕过条件',
      type: 'json',
      tip: 'JSON 对象，如 {"has_tool_call": true}',
    },
    { name: 'status', label: '状态', type: 'select', options: STATUS_OPTIONS, editOnly: true },
  ],
}

export const instancesResource: ResourceDef = {
  key: 'gateway-instances',
  title: '网关实例',
  path: '/traffic/gateway-instances',
  // 后端未单独设置网关实例的写权限点，写操作沿用读权限点
  permission: { read: 'traffic:instance:read', write: 'traffic:instance:read' },
  columns: [
    { prop: 'instance_id', label: '实例 ID', width: 160 },
    { prop: 'name', label: '实例名称', width: 160 },
    { prop: 'version', label: '版本', width: 110 },
    { prop: 'endpoint', label: '接入地址', minWidth: 220 },
    { prop: 'status', label: '健康状态', width: 110, type: 'tag', dict: INSTANCE_STATUS_DICT },
    { prop: 'config_version', label: '配置版本', width: 110, type: 'number' },
    { prop: 'last_heartbeat_at', label: '最近心跳', width: 170, type: 'datetime' },
    { prop: 'instance_meta', label: '实例信息', minWidth: 180, type: 'json' },
  ],
  fields: [
    { name: 'instance_id', label: '实例 ID', required: true, createOnly: true },
    { name: 'name', label: '实例名称', required: true },
    { name: 'version', label: '版本' },
    { name: 'endpoint', label: '接入地址', placeholder: 'http://10.0.0.1:8080' },
    { name: 'instance_meta', label: '实例信息', type: 'json', tip: 'JSON 对象，如 {"zone": "cn-north"}' },
    { name: 'status', label: '健康状态', type: 'select', options: INSTANCE_STATUS_OPTIONS, editOnly: true },
  ],
}
