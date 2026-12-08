/**
 * 安全合规域的资源描述符。
 *
 * 护栏规则、数据合规策略、风险报告是标准可维护资源；
 * 内容审核记录由数据面回写，只提供查看、人工处理与清理。
 */
import { httpPost } from '@/api/client'
import {
  ACTION_OPTIONS,
  RISK_LEVEL_DICT,
  SEVERITY_DICT,
  STATUS_DICT,
  STATUS_OPTIONS,
} from '@/utils/dict'
import type { DictItem } from '@/utils/dict'
import type { ResourceDef } from '@/resources/types'

/** 审核状态字典：pending 待人工处理，auto 机器自动放行。 */
export const REVIEW_STATUS_DICT: Record<string, DictItem> = {
  pending: { label: '待处理', color: 'warning' },
  auto: { label: '自动处理', color: 'info' },
  approved: { label: '已通过', color: 'success' },
  rejected: { label: '已驳回', color: 'danger' },
}

/** 护栏规则作用范围字典。 */
export const GUARDRAIL_SCOPE_DICT: Record<string, DictItem> = {
  both: { label: '输入与输出', color: 'primary' },
  input: { label: '仅输入', color: 'info' },
  output: { label: '仅输出', color: 'info' },
  prompt: { label: '仅输入', color: 'info' },
  response: { label: '仅输出', color: 'info' },
}

/** 护栏规则的严重级别。 */
export const GUARDRAIL_SEVERITY_OPTIONS = [
  { label: '提示', value: 'info' },
  { label: '警告', value: 'warning' },
  { label: '严重', value: 'critical' },
]

/** 风险等级选项。 */
export const RISK_LEVEL_OPTIONS = [
  { label: '低', value: 'low' },
  { label: '中', value: 'medium' },
  { label: '高', value: 'high' },
  { label: '严重', value: 'critical' },
]

export const guardrailsResource: ResourceDef = {
  key: 'guardrail-rules',
  title: '护栏规则',
  path: '/security/guardrail-rules',
  permission: { read: 'security:guardrail:read', write: 'security:guardrail:write' },
  searchPlaceholder: '搜索规则名称 / 编码',
  columns: [
    { prop: 'code', label: '规则编码', width: 160 },
    { prop: 'name', label: '规则名称', width: 180 },
    { prop: 'rule_type', label: '规则类型', width: 140 },
    { prop: 'scope', label: '作用范围', width: 120, type: 'tag', dict: GUARDRAIL_SCOPE_DICT },
    { prop: 'action', label: '命中动作', width: 110, type: 'tag', dict: STATUS_DICT },
    { prop: 'severity', label: '严重级别', width: 110, type: 'tag', dict: SEVERITY_DICT },
    { prop: 'priority', label: '优先级', width: 90, type: 'number' },
    { prop: 'status', label: '状态', width: 100, type: 'tag', dict: STATUS_DICT },
    { prop: 'description', label: '描述', minWidth: 200, showOverflowTooltip: true },
  ],
  fields: [
    { name: 'name', label: '规则名称', required: true, placeholder: '如：敏感信息拦截' },
    {
      name: 'code',
      label: '规则编码',
      required: true,
      createOnly: true,
      tip: '全局唯一，如 sensitive-word',
    },
    {
      name: 'rule_type',
      label: '规则类型',
      required: true,
      createOnly: true,
      placeholder: '如 prompt_injection / jailbreak / sensitive_word / pii',
      tip: '常见取值：prompt_injection（提示注入）、jailbreak（越狱）、sensitive_word（敏感词）、pii（个人信息）',
    },
    {
      name: 'scope',
      label: '作用范围',
      defaultValue: 'both',
      tip: '取值：both（输入与输出）、input（仅输入）、output（仅输出）',
    },
    {
      name: 'pattern',
      label: '匹配模式',
      type: 'json',
      tip: 'JSON 对象，如 {"type":"regex","value":"^ignore previous"}',
    },
    {
      name: 'action',
      label: '命中动作',
      type: 'select',
      options: ACTION_OPTIONS,
      defaultValue: 'warn',
    },
    {
      name: 'severity',
      label: '严重级别',
      type: 'select',
      options: GUARDRAIL_SEVERITY_OPTIONS,
      defaultValue: 'warning',
    },
    { name: 'priority', label: '优先级', type: 'number', defaultValue: 0 },
    { name: 'status', label: '状态', type: 'select', options: STATUS_OPTIONS, editOnly: true },
    { name: 'description', label: '描述', type: 'textarea' },
  ],
}

export const contentReviewsResource: ResourceDef = {
  key: 'content-reviews',
  title: '内容审核',
  path: '/security/content-reviews',
  permission: { read: 'security:review:read', write: 'security:review:write' },
  creatable: false,
  editable: false,
  deletable: true,
  searchPlaceholder: '搜索请求 ID / 风险类别',
  columns: [
    { prop: 'created_at', label: '记录时间', width: 170, type: 'datetime' },
    { prop: 'source_type', label: '来源类型', width: 110 },
    { prop: 'request_id', label: '请求 ID', width: 200 },
    { prop: 'stage', label: '审核阶段', width: 110 },
    { prop: 'model_id', label: '模型 ID', width: 200 },
    { prop: 'risk_category', label: '风险类别', width: 130 },
    { prop: 'risk_level', label: '风险等级', width: 110, type: 'tag', dict: RISK_LEVEL_DICT },
    { prop: 'action', label: '处置动作', width: 110, type: 'tag', dict: STATUS_DICT },
    { prop: 'review_status', label: '审核状态', width: 110, type: 'tag', dict: REVIEW_STATUS_DICT },
    { prop: 'matched_rules', label: '命中规则', minWidth: 180, type: 'json' },
    { prop: 'reviewer_id', label: '审核人', width: 200 },
    { prop: 'reviewed_at', label: '审核时间', width: 170, type: 'datetime' },
  ],
  fields: [],
}

export const dataPoliciesResource: ResourceDef = {
  key: 'data-policies',
  title: '数据合规策略',
  path: '/security/data-policies',
  permission: { read: 'security:data:read', write: 'security:data:write' },
  searchPlaceholder: '搜索策略名称',
  columns: [
    { prop: 'name', label: '策略名称', width: 200 },
    { prop: 'policy_type', label: '策略类型', width: 140 },
    { prop: 'mask_fields', label: '脱敏字段', minWidth: 180, type: 'json' },
    { prop: 'retention_days', label: '留存天数', width: 110, type: 'number' },
    { prop: 'backup_enabled', label: '开启备份', width: 100, type: 'bool' },
    { prop: 'backup_cron', label: '备份计划', width: 150 },
    { prop: 'encryption_algorithm', label: '加密算法', width: 130 },
    { prop: 'status', label: '状态', width: 100, type: 'tag', dict: STATUS_DICT },
    { prop: 'description', label: '描述', minWidth: 200, showOverflowTooltip: true },
  ],
  fields: [
    { name: 'name', label: '策略名称', required: true, placeholder: '如：个人信息脱敏' },
    {
      name: 'policy_type',
      label: '策略类型',
      required: true,
      createOnly: true,
      placeholder: '如 masking / retention / backup / encryption / anonymization',
      tip: '常见取值：masking（脱敏）、retention（留存）、backup（备份）、encryption（加密）、anonymization（匿名化）',
    },
    {
      name: 'scope',
      label: '作用范围',
      type: 'json',
      tip: 'JSON 对象，如 {"models":["gpt-4o"],"org_ids":["..."]}',
    },
    {
      name: 'mask_fields',
      label: '脱敏字段',
      type: 'json',
      tip: 'JSON 数组，如 ["id_card","phone"]',
    },
    { name: 'retention_days', label: '留存天数', type: 'number', min: 1 },
    { name: 'backup_enabled', label: '开启备份', type: 'switch', defaultValue: false },
    { name: 'backup_cron', label: '备份计划', placeholder: '如 0 3 * * *' },
    { name: 'encryption_algorithm', label: '加密算法', placeholder: '如 AES-256' },
    { name: 'encryption_key_id', label: '加密密钥 ID' },
    { name: 'status', label: '状态', type: 'select', options: STATUS_OPTIONS, editOnly: true },
    { name: 'description', label: '描述', type: 'textarea' },
  ],
}

export const riskReportsResource: ResourceDef = {
  key: 'risk-reports',
  title: '风险报告',
  path: '/security/risk-reports',
  permission: { read: 'security:risk:read', write: 'security:risk:write' },
  searchPlaceholder: '搜索报告名称',
  columns: [
    { prop: 'report_name', label: '报告名称', minWidth: 200 },
    { prop: 'report_type', label: '报告类型', width: 140 },
    { prop: 'period_start', label: '统计开始', width: 170, type: 'datetime' },
    { prop: 'period_end', label: '统计结束', width: 170, type: 'datetime' },
    { prop: 'risk_level', label: '风险等级', width: 110, type: 'tag', dict: RISK_LEVEL_DICT },
    { prop: 'status', label: '状态', width: 100, type: 'tag', dict: STATUS_DICT },
    { prop: 'generated_by', label: '生成方', width: 120 },
    { prop: 'published_at', label: '发布时间', width: 170, type: 'datetime' },
    { prop: 'summary', label: '摘要', minWidth: 220, showOverflowTooltip: true },
  ],
  fields: [
    { name: 'report_name', label: '报告名称', required: true, placeholder: '如：2026 年第一季度安全评估' },
    {
      name: 'report_type',
      label: '报告类型',
      required: true,
      createOnly: true,
      placeholder: '如 compliance / security / risk',
      tip: '常见取值：compliance（合规）、security（安全）、risk（风险）',
    },
    { name: 'period_start', label: '统计开始', type: 'datetime', required: true, createOnly: true },
    { name: 'period_end', label: '统计结束', type: 'datetime', required: true, createOnly: true },
    {
      name: 'risk_level',
      label: '风险等级',
      type: 'select',
      options: RISK_LEVEL_OPTIONS,
      defaultValue: 'low',
    },
    { name: 'summary', label: '报告摘要', type: 'textarea' },
    {
      name: 'findings',
      label: '风险发现',
      type: 'json',
      tip: 'JSON 数组，如 [{"level":"high","desc":"..."}]',
    },
    {
      name: 'metrics',
      label: '指标数据',
      type: 'json',
      tip: 'JSON 对象，如 {"high_risk":3,"blocked":12}',
    },
    { name: 'file_url', label: '报告文件地址' },
  ],
  rowActions: [
    {
      label: '发布',
      type: 'success',
      permission: 'security:risk:write',
      confirm: '发布后报告将对组织成员可见，确认发布吗？',
      hidden: (row) => String(row.status) !== 'draft',
      handler: async ({ row, reload }) => {
        await httpPost(`/security/risk-reports/${row.id}/publish`)
        await reload()
      },
    },
  ],
}
