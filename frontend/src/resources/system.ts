/**
 * 平台设置域的资源描述符。
 *
 * 覆盖品牌与界面定制、通知渠道、告警规则与开放平台密钥。
 *
 * JSON 型字段（渠道配置、告警范围、密钥授权范围等）在新建时随主表单填写，
 * 在编辑时改由「参数」弹窗单独维护：主表单回填的是对象，
 * 直接放进文本框会显示成 `[object Object]`，弹窗里统一先转成 JSON 文本再让用户编辑。
 */
import { reactive } from 'vue'
import { ElMessageBox } from 'element-plus'
import { httpDelete, httpPost, httpPut } from '@/api/client'
import type { DictItem } from '@/utils/dict'
import type { ResourceDef } from '@/resources/types'

// ---------------------------------------------------------------- 字典
/** 通用资源状态（对齐后端 ResourceStatus）。 */
export const RESOURCE_STATUS_DICT: Record<string, DictItem> = {
  active: { label: '启用', color: 'success' },
  inactive: { label: '停用', color: 'info' },
  disabled: { label: '禁用', color: 'info' },
  pending: { label: '待处理', color: 'warning' },
  archived: { label: '已归档', color: 'info' },
}

/** 通知渠道类型（对齐后端投递实现支持的类型）。 */
export const CHANNEL_TYPE_DICT: Record<string, DictItem> = {
  email: { label: '邮件', color: 'primary' },
  webhook: { label: 'Webhook', color: 'success' },
  dingtalk: { label: '钉钉', color: 'warning' },
  feishu: { label: '飞书', color: 'warning' },
  wecom: { label: '企业微信', color: 'warning' },
}

/** 告警比较符。 */
export const COMPARATOR_OPTIONS = [
  { label: '大于', value: 'gt' },
  { label: '大于等于', value: 'gte' },
  { label: '小于', value: 'lt' },
  { label: '小于等于', value: 'lte' },
  { label: '等于', value: 'eq' },
]

/** 告警级别（对齐后端 AlertSeverity）。 */
export const ALERT_SEVERITY_DICT: Record<string, DictItem> = {
  info: { label: '提示', color: 'info' },
  warning: { label: '警告', color: 'warning' },
  critical: { label: '严重', color: 'danger' },
}

/** 密钥状态。 */
export const API_KEY_STATUS_DICT: Record<string, DictItem> = {
  active: { label: '有效', color: 'success' },
  revoked: { label: '已吊销', color: 'danger' },
  expired: { label: '已过期', color: 'info' },
  disabled: { label: '已禁用', color: 'info' },
}

// ---------------------------------------------------------------- 工具
/** 对象 / 数组转成可编辑的 JSON 文本。 */
export function toJsonText(value: unknown): string {
  if (value === undefined || value === null || value === '') return ''
  if (typeof value === 'string') return value
  return JSON.stringify(value, null, 2)
}

// ---------------------------------------------------------------- 明文展示
/** 一次性明文密钥的展示状态，由视图绑定弹窗。 */
export interface ApiKeySecretReveal {
  visible: boolean
  key: string
  name: string
  scene: 'create' | 'rotate'
}

export const apiKeySecret = reactive<ApiKeySecretReveal>({
  visible: false,
  key: '',
  name: '',
  scene: 'create',
})

/**
 * 记录一次性返回的密钥明文。
 *
 * 后端只在创建与轮换的响应里返回明文，错过这次就只能再轮换一次，因此必须弹窗展示。
 */
export function revealApiKeySecret(result: unknown, scene: 'create' | 'rotate'): void {
  const data = (result ?? {}) as { key?: string; name?: string }
  if (!data.key) return
  apiKeySecret.key = data.key
  apiKeySecret.name = data.name ?? ''
  apiKeySecret.scene = scene
  apiKeySecret.visible = true
}

// ---------------------------------------------------------------- JSON 参数弹窗
/** 弹窗字段描述（全部为 JSON 字段）。 */
export interface JsonParamField {
  name: string
  label: string
  tip?: string
  required?: boolean
}

/** 一类 JSON 参数弹窗：标题、字段、初值与提交逻辑。 */
export interface SystemParamDialog {
  title: string
  submitText?: string
  fields: JsonParamField[]
  /** 行数据转成弹窗初值（JSON 文本）。 */
  initial: (row: Record<string, unknown>) => Record<string, string>
  /** 提交：把解析后的值写回后端。 */
  submit: (values: Record<string, unknown>, row: Record<string, unknown>) => Promise<void>
}

export const SYSTEM_PARAM_DIALOGS: Record<string, SystemParamDialog> = {
  'channel-config': {
    title: '配置渠道参数',
    submitText: '保存配置',
    fields: [
      {
        name: 'config',
        label: '配置参数',
        required: true,
        tip: 'JSON 对象，如 {"url":"https://example.com/hook"}；邮件渠道需配置 host / port / to',
      },
    ],
    initial: (row) => ({ config: toJsonText(row.config) }),
    submit: async (values, row) => {
      await httpPut(`/system/notify-channels/${row.id}`, { config: values.config })
    },
  },
  'alert-rule-params': {
    title: '规则参数',
    submitText: '保存参数',
    fields: [
      {
        name: 'scope',
        label: '适用范围',
        tip: 'JSON 对象，如 {"organization_id":"xxx"}；留空表示全组织',
      },
      {
        name: 'channel_ids',
        label: '通知渠道 ID',
        tip: 'JSON 数组，如 ["渠道ID1","渠道ID2"]；留空则走默认渠道',
      },
      {
        name: 'notify_target',
        label: '通知对象',
        tip: 'JSON 对象，如 {"member_ids":["成员ID"]}',
      },
    ],
    initial: (row) => ({
      scope: toJsonText(row.scope),
      channel_ids: toJsonText(row.channel_ids),
      notify_target: toJsonText(row.notify_target),
    }),
    submit: async (values, row) => {
      await httpPut(`/system/alert-rules/${row.id}`, {
        scope: values.scope,
        channel_ids: values.channel_ids,
        notify_target: values.notify_target,
      })
    },
  },
}

/** 弹窗状态，由视图绑定弹窗组件。 */
export const paramDialog = reactive({
  visible: false,
  key: '',
  title: '',
  submitText: '保存',
  fields: [] as JsonParamField[],
  initial: {} as Record<string, string>,
  row: {} as Record<string, unknown>,
})

/** 打开某个 JSON 参数弹窗。 */
export function openParamDialog(key: string, row: Record<string, unknown>): void {
  const def = SYSTEM_PARAM_DIALOGS[key]
  if (!def) return
  paramDialog.key = key
  paramDialog.title = def.title
  paramDialog.submitText = def.submitText ?? '保存'
  paramDialog.fields = def.fields
  paramDialog.initial = def.initial(row)
  paramDialog.row = row
  paramDialog.visible = true
}

/** 提交当前打开的参数弹窗。 */
export async function submitParamDialog(values: Record<string, unknown>): Promise<void> {
  const def = SYSTEM_PARAM_DIALOGS[paramDialog.key]
  if (!def) return
  await def.submit(values, paramDialog.row)
}

// ---------------------------------------------------------------- 通知渠道
export interface NotifyChannelItem {
  id: string
  name: string
  channel_type: string
  config?: Record<string, unknown> | null
  status: string
  is_default: boolean
  last_test_at?: string | null
  created_at: string
}

export const channelsResource: ResourceDef = {
  key: 'notify-channels',
  title: '通知渠道',
  path: '/system/notify-channels',
  permission: { read: 'system:channel:read', write: 'system:channel:write' },
  searchPlaceholder: '搜索渠道名称',
  columns: [
    { prop: 'name', label: '渠道名称', width: 160 },
    { prop: 'channel_type', label: '渠道类型', width: 120, type: 'tag', dict: CHANNEL_TYPE_DICT },
    { prop: 'config', label: '配置参数', minWidth: 240, type: 'json' },
    { prop: 'status', label: '状态', width: 100, type: 'tag', dict: RESOURCE_STATUS_DICT },
    { prop: 'is_default', label: '默认渠道', width: 100, type: 'bool' },
    { prop: 'last_test_at', label: '最近测试', width: 170, type: 'datetime' },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'name', label: '渠道名称', required: true, placeholder: '如：运维值班群' },
    {
      name: 'channel_type',
      label: '渠道类型',
      type: 'select',
      options: CHANNEL_TYPE_DICT,
      required: true,
      createOnly: true,
      tip: '渠道类型创建后不可更改',
    },
    {
      name: 'config',
      label: '配置参数',
      type: 'json',
      required: true,
      createOnly: true,
      tip: 'JSON 对象，如 {"url":"https://example.com/hook"}；邮件渠道需配置 host / port / to',
    },
    { name: 'secret', label: '密钥或口令', type: 'password', tip: '如 Webhook 签名、邮箱口令' },
    { name: 'is_default', label: '设为默认渠道', type: 'switch', defaultValue: false },
    { name: 'status', label: '状态', type: 'select', options: RESOURCE_STATUS_DICT, editOnly: true },
  ],
  rowActions: [
    {
      label: '测试',
      permission: 'system:channel:write',
      type: 'success',
      handler: async ({ row }) => {
        const result = await httpPost<Record<string, unknown>>(
          `/system/notify-channels/${row.id}/test`,
        )
        await ElMessageBox.alert(
          `渠道类型：${String(result.channel_type ?? '-')}<br/>配置校验：${
            result.config_valid ? '通过' : '未通过'
          }<br/>测试时间：${String(result.tested_at ?? '-')}`,
          '渠道测试结果',
          { dangerouslyUseHTMLString: true, type: 'success' },
        )
      },
    },
    {
      label: '配置参数',
      permission: 'system:channel:write',
      handler: ({ row }) => {
        openParamDialog('channel-config', row)
      },
    },
  ],
}

// ---------------------------------------------------------------- 告警规则
export interface AlertRuleItem {
  id: string
  name: string
  metric: string
  comparator: string
  threshold: number
  duration_seconds: number
  severity: string
  enabled: boolean
  channel_ids?: string[] | null
  created_at: string
}

export const alertRulesResource: ResourceDef = {
  key: 'alert-rules',
  title: '告警规则',
  path: '/system/alert-rules',
  permission: { read: 'system:alert:read', write: 'system:alert:write' },
  searchPlaceholder: '搜索规则名称或指标',
  columns: [
    { prop: 'name', label: '规则名称', width: 160 },
    { prop: 'metric', label: '监控指标', width: 140 },
    { prop: 'comparator', label: '比较符', width: 90 },
    { prop: 'threshold', label: '阈值', width: 100, type: 'number' },
    { prop: 'duration_seconds', label: '持续时长(秒)', width: 120, type: 'number' },
    { prop: 'severity', label: '告警级别', width: 100, type: 'tag', dict: ALERT_SEVERITY_DICT },
    { prop: 'enabled', label: '是否启用', width: 100, type: 'bool' },
    { prop: 'channel_ids', label: '通知渠道', minWidth: 200, type: 'json' },
    { prop: 'silence_window_minutes', label: '静默窗口(分)', width: 120, type: 'number' },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'name', label: '规则名称', required: true, placeholder: '如：网关 5xx 错误率' },
    {
      name: 'metric',
      label: '监控指标',
      required: true,
      createOnly: true,
      tip: '指标编码，如 error_rate / latency / qps / cost',
    },
    { name: 'comparator', label: '比较符', type: 'select', options: COMPARATOR_OPTIONS },
    { name: 'threshold', label: '阈值', type: 'number', defaultValue: 0 },
    { name: 'duration_seconds', label: '持续时长（秒）', type: 'number', defaultValue: 60 },
    { name: 'severity', label: '告警级别', type: 'select', options: ALERT_SEVERITY_DICT },
    {
      name: 'scope',
      label: '适用范围',
      type: 'json',
      createOnly: true,
      tip: 'JSON 对象，如 {"organization_id":"xxx"}；留空表示全组织',
    },
    {
      name: 'channel_ids',
      label: '通知渠道 ID',
      type: 'json',
      createOnly: true,
      tip: 'JSON 数组，如 ["渠道ID1","渠道ID2"]；留空则走默认渠道',
    },
    {
      name: 'notify_target',
      label: '通知对象',
      type: 'json',
      createOnly: true,
      tip: 'JSON 对象，如 {"member_ids":["成员ID"]}',
    },
    { name: 'silence_window_minutes', label: '静默窗口（分钟）', type: 'number', defaultValue: 30 },
    { name: 'enabled', label: '是否启用', type: 'switch', defaultValue: true, editOnly: true },
    { name: 'description', label: '说明', type: 'textarea' },
  ],
  rowActions: [
    {
      label: '规则参数',
      permission: 'system:alert:write',
      handler: ({ row }) => {
        openParamDialog('alert-rule-params', row)
      },
    },
  ],
}

// ---------------------------------------------------------------- 开放平台密钥
export interface ApiKeyItem {
  id: string
  name: string
  key_prefix: string
  scopes?: string[] | null
  status: string
  expires_at?: string | null
  last_used_at?: string | null
  last_used_ip?: string | null
  created_at: string
}

export const apiKeysResource: ResourceDef = {
  key: 'api-keys',
  title: '开放平台密钥',
  path: '/system/api-keys',
  permission: { read: 'system:apikey:read', write: 'system:apikey:write' },
  searchPlaceholder: '搜索密钥名称或前缀',
  columns: [
    { prop: 'name', label: '密钥名称', width: 160 },
    { prop: 'key_prefix', label: '密钥前缀', width: 140 },
    { prop: 'scopes', label: '授权范围', minWidth: 180, type: 'json' },
    { prop: 'status', label: '状态', width: 100, type: 'tag', dict: API_KEY_STATUS_DICT },
    { prop: 'expires_at', label: '过期时间', width: 170, type: 'datetime' },
    { prop: 'last_used_at', label: '最近使用', width: 170, type: 'datetime' },
    { prop: 'last_used_ip', label: '最近来源 IP', width: 140 },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'name', label: '密钥名称', required: true, placeholder: '如：数据平台接入' },
    {
      name: 'scopes',
      label: '授权范围',
      type: 'json',
      createOnly: true,
      tip: 'JSON 数组，如 ["chat:completions"]；留空表示不额外限制',
    },
    { name: 'quota_id', label: '绑定额度 ID', tip: '可选，绑定后按额度计费与限流' },
    { name: 'rate_limit_rule_id', label: '绑定限流规则 ID' },
    { name: 'expires_at', label: '过期时间', type: 'datetime' },
    { name: 'status', label: '状态', type: 'select', options: API_KEY_STATUS_DICT, editOnly: true },
  ],
  /**
   * 密钥的修改受变更管控（后端会拒绝直接更新），
   * 因此不提供编辑入口；名称与授权范围等调整走「变更申请 → 审批 → 执行」流程。
   */
  editable: false,
  /** 吊销走独立操作，删除按钮不展示：吊销是密钥泄露后的应急止血通道，需要明确提示。 */
  deletable: false,
  afterSubmit: (result, mode) => {
    if (mode === 'create') revealApiKeySecret(result, 'create')
  },
  rowActions: [
    {
      label: '轮换',
      permission: 'system:apikey:rotate',
      type: 'warning',
      confirm: '轮换会立即作废当前密钥并生成新密钥，调用方必须同步更新密钥。确认轮换吗？',
      handler: async ({ row }) => {
        const result = await httpPost<Record<string, unknown>>(`/system/api-keys/${row.id}/rotate`)
        revealApiKeySecret(result, 'rotate')
      },
    },
    {
      label: '吊销',
      permission: 'system:apikey:write',
      type: 'danger',
      confirm:
        '吊销后该密钥立即失效，调用方会全部收到鉴权失败，且无法恢复。吊销是密钥泄露后的应急止血通道，确认吊销吗？',
      handler: async ({ row, reload }) => {
        await httpDelete(`/system/api-keys/${row.id}`)
        await reload()
      },
    },
  ],
}
