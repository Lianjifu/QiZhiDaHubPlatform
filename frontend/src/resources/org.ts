/** 组织与账户域的资源描述符。 */
import { ElMessage } from 'element-plus'
import { httpPost } from '@/api/client'
import {
  BILLING_CYCLE_OPTIONS,
  MEMBER_STATUS_OPTIONS,
  ORG_STATUS_OPTIONS,
  STATUS_OPTIONS,
  SUBSCRIPTION_STATUS_OPTIONS,
} from '@/utils/dict'
import type { ResourceDef } from '@/resources/types'

/** 组织状态字典（STATUS_DICT 里没有 suspended）。 */
const ORG_STATUS_DICT = {
  active: { label: '正常', color: 'success' },
  suspended: { label: '已暂停', color: 'warning' },
  closed: { label: '已关闭', color: 'info' },
}

/** 订阅状态字典（STATUS_DICT 里没有 canceled）。 */
const SUBSCRIPTION_STATUS_DICT = {
  pending: { label: '待生效', color: 'warning' },
  active: { label: '生效中', color: 'success' },
  expired: { label: '已到期', color: 'info' },
  canceled: { label: '已取消', color: 'info' },
}

/** 角色作用域字典。 */
const ROLE_SCOPE_DICT = {
  platform: { label: '平台级', color: 'warning' },
  org: { label: '组织级', color: 'primary' },
}

/**
 * 页面级回调。
 *
 * 资源描述符里只声明「做什么」，弹窗长什么样、提交到哪里由页面决定；
 * 页面在 setup 里注册自己的打开动作，避免描述符反向依赖视图。
 */
export interface OrgViewHooks {
  /** 打开邀请成员弹窗 */
  openInvite?: () => void
  /** 打开批量导入成员弹窗 */
  openBatchImport?: () => void
  /** 打开重置密码弹窗 */
  openResetPassword?: (row: Record<string, unknown>) => void
  /** 打开角色权限设置弹窗 */
  openRolePermissions?: (row: Record<string, unknown>) => void
  /** 打开按用量出账弹窗 */
  openGenerateInvoice?: () => void
}

let hooks: OrgViewHooks = {}

/** 页面注册自己的弹窗打开动作（同一时刻只有一个页面在用）。 */
export function setOrgViewHooks(next: OrgViewHooks): void {
  hooks = next
}

// ---------------------------------------------------------------- 组织
export const organizationsResource: ResourceDef = {
  key: 'organizations',
  title: '组织',
  path: '/org/organizations',
  permission: { read: 'org:organization:read', write: 'org:organization:write' },
  searchPlaceholder: '搜索组织名称 / 编码',
  columns: [
    { prop: 'name', label: '组织名称', minWidth: 180 },
    { prop: 'code', label: '组织编码', width: 160 },
    { prop: 'status', label: '状态', width: 100, type: 'tag', dict: ORG_STATUS_DICT },
    { prop: 'contact_name', label: '联系人', width: 130 },
    { prop: 'contact_email', label: '联系邮箱', minWidth: 200 },
    { prop: 'owner_member_id', label: '拥有者 ID', minWidth: 180 },
    { prop: 'description', label: '描述', minWidth: 200 },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'name', label: '组织名称', required: true },
    { name: 'code', label: '组织编码', required: true, createOnly: true, tip: '全局唯一' },
    { name: 'description', label: '描述', type: 'textarea' },
    { name: 'contact_name', label: '联系人' },
    { name: 'contact_email', label: '联系邮箱' },
    { name: 'settings', label: '扩展配置', type: 'json', tip: 'JSON 对象' },
    { name: 'status', label: '状态', type: 'select', options: ORG_STATUS_OPTIONS, editOnly: true },
  ],
}

// ---------------------------------------------------------------- 部门
export const departmentsResource: ResourceDef = {
  key: 'departments',
  title: '部门',
  path: '/org/departments',
  permission: { read: 'org:department:read', write: 'org:department:write' },
  searchPlaceholder: '搜索部门名称 / 编码',
  columns: [
    { prop: 'name', label: '部门名称', minWidth: 180 },
    { prop: 'code', label: '部门编码', width: 150 },
    { prop: 'parent_id', label: '上级部门 ID', minWidth: 180 },
    { prop: 'path', label: '层级路径', minWidth: 200 },
    { prop: 'level', label: '层级', width: 90, type: 'number' },
    { prop: 'leader_member_id', label: '负责人 ID', minWidth: 180 },
    { prop: 'sort_order', label: '排序', width: 90, type: 'number' },
    { prop: 'status', label: '状态', width: 100, type: 'tag' },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'name', label: '部门名称', required: true },
    { name: 'code', label: '部门编码', required: true, createOnly: true },
    { name: 'parent_id', label: '上级部门 ID', tip: '留空表示顶级部门' },
    { name: 'leader_member_id', label: '负责人成员 ID' },
    { name: 'sort_order', label: '排序', type: 'number', defaultValue: 0 },
    { name: 'status', label: '状态', type: 'select', options: STATUS_OPTIONS, editOnly: true },
  ],
}

// ---------------------------------------------------------------- 成员
export const membersResource: ResourceDef = {
  key: 'members',
  title: '成员',
  path: '/org/members',
  permission: { read: 'org:member:read', write: 'org:member:write' },
  searchPlaceholder: '搜索用户名 / 邮箱 / 姓名',
  columns: [
    { prop: 'username', label: '用户名', width: 150 },
    { prop: 'display_name', label: '姓名', width: 140 },
    { prop: 'email', label: '邮箱', minWidth: 200 },
    { prop: 'phone', label: '手机号', width: 140 },
    { prop: 'job_title', label: '职位', width: 140 },
    { prop: 'department_id', label: '部门 ID', minWidth: 180 },
    { prop: 'status', label: '状态', width: 100, type: 'tag' },
    { prop: 'is_super_admin', label: '超管', width: 90, type: 'bool' },
    { prop: 'last_login_at', label: '最近登录', width: 170, type: 'datetime' },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'username', label: '用户名', required: true, createOnly: true, tip: '全局唯一' },
    { name: 'display_name', label: '姓名', required: true },
    { name: 'email', label: '邮箱', required: true },
    { name: 'password', label: '初始密码', type: 'password', required: true, createOnly: true, tip: '至少 8 位' },
    { name: 'phone', label: '手机号' },
    { name: 'department_id', label: '部门 ID' },
    { name: 'job_title', label: '职位' },
    {
      name: 'role_ids',
      label: '角色 ID',
      type: 'json',
      tip: 'JSON 数组，如 ["<角色ID>"]；编辑时留空表示不调整',
    },
    { name: 'status', label: '状态', type: 'select', options: MEMBER_STATUS_OPTIONS, editOnly: true },
  ],
  toolbarActions: [
    {
      label: '邀请成员',
      type: 'primary',
      permission: 'org:member:invite',
      handler: () => {
        hooks.openInvite?.()
      },
    },
    {
      label: '批量导入',
      permission: 'org:member:import',
      handler: () => {
        hooks.openBatchImport?.()
      },
    },
  ],
  rowActions: [
    {
      label: '禁用',
      type: 'danger',
      permission: 'org:member:write',
      hidden: (row) => row.status !== 'active',
      confirm: '禁用后该成员将无法登录控制台，确认禁用吗？',
      handler: async ({ row, reload }) => {
        await httpPost(`/org/members/${row.id}/disable`)
        ElMessage.success('成员已禁用')
        await reload()
      },
    },
    {
      label: '启用',
      type: 'success',
      permission: 'org:member:write',
      hidden: (row) => row.status === 'active',
      confirm: '确认重新启用该成员吗？',
      handler: async ({ row, reload }) => {
        await httpPost(`/org/members/${row.id}/enable`)
        ElMessage.success('成员已启用')
        await reload()
      },
    },
    {
      label: '重置密码',
      type: 'warning',
      permission: 'org:member:write',
      hidden: (row) => Boolean(row.is_super_admin),
      handler: (ctx) => {
        hooks.openResetPassword?.(ctx.row)
      },
    },
  ],
}

// ---------------------------------------------------------------- 角色与权限
export const rolesResource: ResourceDef = {
  key: 'roles',
  title: '角色',
  path: '/org/roles',
  permission: { read: 'org:role:read', write: 'org:role:write' },
  searchPlaceholder: '搜索角色编码 / 名称',
  columns: [
    { prop: 'code', label: '角色编码', width: 170 },
    { prop: 'name', label: '角色名称', width: 160 },
    { prop: 'scope', label: '作用域', width: 100, type: 'tag', dict: ROLE_SCOPE_DICT },
    { prop: 'is_system', label: '内置角色', width: 100, type: 'bool' },
    { prop: 'description', label: '描述', minWidth: 220 },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'code', label: '角色编码', required: true, createOnly: true },
    { name: 'name', label: '角色名称', required: true },
    { name: 'description', label: '描述', type: 'textarea' },
    {
      name: 'permission_ids',
      label: '权限点 ID',
      type: 'json',
      createOnly: true,
      tip: 'JSON 数组；更推荐创建后用「设置权限」可视化勾选',
    },
    { name: 'status', label: '状态', type: 'select', options: STATUS_OPTIONS, editOnly: true },
  ],
  rowActions: [
    {
      label: '设置权限',
      type: 'primary',
      permission: 'org:role:write',
      hidden: (row) => Boolean(row.is_system),
      handler: (ctx) => {
        hooks.openRolePermissions?.(ctx.row)
      },
    },
  ],
}

/**
 * 权限点码表：只读。
 * 后端返回的是全量数组而不是分页结构，所以这里只提供列定义，
 * 页面自行拉取并做前端过滤。
 */
export const permissionsResource: ResourceDef = {
  key: 'permissions',
  title: '权限点',
  path: '/org/permissions',
  permission: { read: 'org:role:read' },
  creatable: false,
  editable: false,
  deletable: false,
  columns: [
    { prop: 'code', label: '权限码', width: 240 },
    { prop: 'name', label: '权限名称', width: 200 },
    { prop: 'module', label: '所属模块', width: 140 },
    { prop: 'description', label: '描述', minWidth: 220 },
  ],
  fields: [],
}

// ---------------------------------------------------------------- 套餐
export const plansResource: ResourceDef = {
  key: 'plans',
  title: '套餐',
  path: '/org/plans',
  permission: { read: 'org:billing:read', write: 'org:billing:write' },
  searchPlaceholder: '搜索套餐编码 / 名称',
  columns: [
    { prop: 'code', label: '套餐编码', width: 150 },
    { prop: 'name', label: '套餐名称', width: 160 },
    { prop: 'price_monthly', label: '月单价', width: 130, type: 'money' },
    { prop: 'price_yearly', label: '年单价', width: 130, type: 'money' },
    { prop: 'currency', label: '币种', width: 80 },
    { prop: 'included_tokens', label: '含 token', width: 130, type: 'number' },
    { prop: 'included_requests', label: '含请求数', width: 130, type: 'number' },
    { prop: 'is_default', label: '默认套餐', width: 100, type: 'bool' },
    { prop: 'sort_order', label: '排序', width: 90, type: 'number' },
    { prop: 'status', label: '状态', width: 100, type: 'tag' },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'code', label: '套餐编码', required: true, createOnly: true },
    { name: 'name', label: '套餐名称', required: true },
    { name: 'description', label: '描述', type: 'textarea' },
    { name: 'price_monthly', label: '月单价', type: 'number', defaultValue: 0 },
    { name: 'price_yearly', label: '年单价', type: 'number', defaultValue: 0 },
    { name: 'currency', label: '币种', defaultValue: 'CNY' },
    { name: 'included_tokens', label: '含 token 数', type: 'number', defaultValue: 0 },
    { name: 'included_requests', label: '含请求数', type: 'number', defaultValue: 0 },
    { name: 'features', label: '功能清单', type: 'json', tip: 'JSON 对象' },
    { name: 'is_default', label: '默认套餐', type: 'switch', defaultValue: false },
    { name: 'sort_order', label: '排序', type: 'number', defaultValue: 0 },
    { name: 'status', label: '状态', type: 'select', options: STATUS_OPTIONS, editOnly: true },
  ],
}

// ---------------------------------------------------------------- 订阅
export const subscriptionsResource: ResourceDef = {
  key: 'subscriptions',
  title: '订阅',
  path: '/org/subscriptions',
  permission: { read: 'org:billing:read', write: 'org:billing:write' },
  searchPlaceholder: '订阅暂不支持关键字搜索',
  columns: [
    { prop: 'plan_id', label: '套餐 ID', minWidth: 200 },
    { prop: 'status', label: '状态', width: 110, type: 'tag', dict: SUBSCRIPTION_STATUS_DICT },
    { prop: 'billing_cycle', label: '计费周期', width: 110 },
    { prop: 'start_at', label: '开始时间', width: 170, type: 'datetime' },
    { prop: 'end_at', label: '到期时间', width: 170, type: 'datetime' },
    { prop: 'auto_renew', label: '自动续费', width: 100, type: 'bool' },
    { prop: 'renew_remind_days', label: '续费提醒(天)', width: 120, type: 'number' },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'plan_id', label: '套餐 ID', required: true },
    { name: 'billing_cycle', label: '计费周期', type: 'select', options: BILLING_CYCLE_OPTIONS },
    { name: 'start_at', label: '开始时间', type: 'datetime', required: true },
    { name: 'end_at', label: '到期时间', type: 'datetime', required: true },
    { name: 'auto_renew', label: '自动续费', type: 'switch', defaultValue: true },
    { name: 'renew_remind_days', label: '续费提醒提前天数', type: 'number', defaultValue: 7 },
    { name: 'status', label: '状态', type: 'select', options: SUBSCRIPTION_STATUS_OPTIONS, editOnly: true },
  ],
  rowActions: [
    {
      label: '续费',
      type: 'success',
      permission: 'org:billing:write',
      confirm: '确认续费吗？续费将按计费周期顺延订阅有效期（按月顺延 1 个月，按年顺延 12 个月）。',
      handler: async ({ row, reload }) => {
        await httpPost(`/org/subscriptions/${row.id}/renew`)
        ElMessage.success('续费成功')
        await reload()
      },
    },
  ],
}

// ---------------------------------------------------------------- 发票
export const invoicesResource: ResourceDef = {
  key: 'invoices',
  title: '发票',
  path: '/org/invoices',
  permission: { read: 'org:billing:read', write: 'org:billing:write' },
  searchPlaceholder: '搜索发票号',
  columns: [
    { prop: 'invoice_no', label: '发票号', width: 200 },
    { prop: 'subscription_id', label: '订阅 ID', minWidth: 200 },
    { prop: 'amount', label: '金额', width: 130, type: 'money' },
    { prop: 'tax_amount', label: '税额', width: 120, type: 'money' },
    { prop: 'total_amount', label: '价税合计', width: 130, type: 'money' },
    { prop: 'currency', label: '币种', width: 80 },
    { prop: 'status', label: '状态', width: 100, type: 'tag' },
    { prop: 'period_start', label: '账期开始', width: 120, type: 'date' },
    { prop: 'period_end', label: '账期结束', width: 120, type: 'date' },
    { prop: 'issued_at', label: '开具时间', width: 170, type: 'datetime' },
    { prop: 'paid_at', label: '支付时间', width: 170, type: 'datetime' },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'subscription_id', label: '订阅 ID', required: true },
    { name: 'amount', label: '金额', type: 'number', defaultValue: 0 },
    { name: 'tax_amount', label: '税额', type: 'number', defaultValue: 0 },
    { name: 'currency', label: '币种', defaultValue: 'CNY' },
    { name: 'period_start', label: '账期开始', type: 'datetime', required: true },
    { name: 'period_end', label: '账期结束', type: 'datetime', required: true },
  ],
  toolbarActions: [
    {
      label: '按用量出账',
      type: 'primary',
      permission: 'org:billing:write',
      handler: () => {
        hooks.openGenerateInvoice?.()
      },
    },
  ],
  rowActions: [
    {
      label: '开具',
      type: 'success',
      permission: 'org:billing:write',
      hidden: (row) => row.status !== 'draft',
      confirm: '开具后发票不可再修改金额，确认开具吗？',
      handler: async ({ row, reload }) => {
        await httpPost(`/org/invoices/${row.id}/issue`)
        ElMessage.success('发票已开具')
        await reload()
      },
    },
    {
      label: '作废',
      type: 'danger',
      permission: 'org:billing:write',
      hidden: (row) => row.status === 'paid' || row.status === 'void',
      confirm: '作废后该发票不能再用于报销与结算，确认作废吗？',
      handler: async ({ row, reload }) => {
        await httpPost(`/org/invoices/${row.id}/void`)
        ElMessage.success('发票已作废')
        await reload()
      },
    },
  ],
}
