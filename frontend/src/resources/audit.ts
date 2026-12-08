/** 变更与审计域的资源描述符。 */
import { ElMessage, ElMessageBox } from 'element-plus'
import { httpPost } from '@/api/client'
import { STATUS_DICT } from '@/utils/dict'
import type { ResourceDef } from '@/resources/types'

/**
 * 变更类型：与后端可自动执行的目标一致
 * （app/services/audit.py 的 `_TARGETS`：route / quota / apikey / credential / plan）。
 * 其余类型后端无法自动执行，只能登记后人工处理。
 */
export const CHANGE_TYPE_OPTIONS = [
  { label: '路由规则（route）', value: 'route' },
  { label: '算力额度（quota）', value: 'quota' },
  { label: '访问密钥（apikey）', value: 'apikey' },
  { label: '厂商凭证（credential）', value: 'credential' },
  { label: '套餐（plan）', value: 'plan' },
  { label: '其他（仅登记，需人工处理）', value: 'other' },
]

const CHANGE_TYPE_LABEL: Record<string, string> = Object.fromEntries(
  CHANGE_TYPE_OPTIONS.map((item) => [String(item.value), item.label]),
)

/** 变更类型中文名，未知取值原样返回。 */
export function changeTypeLabel(value?: unknown): string {
  const key = value === undefined || value === null ? '' : String(value)
  if (!key) return '-'
  return CHANGE_TYPE_LABEL[key] ?? key
}

/** 审计日志的执行结果字典。 */
const AUDIT_RESULT_DICT = {
  success: { label: '成功', color: 'success' },
  failure: { label: '失败', color: 'danger' },
}

/**
 * 审计日志：只读资源。
 * 审计日志由中间件在业务写操作成功后落库，任何人都不允许新增、编辑或删除，
 * 因此这里只提供列表列定义，页面用 ResourceTable 渲染。
 */
export const auditLogsResource: ResourceDef = {
  key: 'audit-logs',
  title: '审计日志',
  path: '/audit/logs',
  permission: { read: 'audit:log:read' },
  creatable: false,
  editable: false,
  deletable: false,
  searchPlaceholder: '搜索操作 / 资源类型',
  columns: [
    { prop: 'created_at', label: '发生时间', width: 170, type: 'datetime' },
    { prop: 'actor_type', label: '操作人类型', width: 110 },
    { prop: 'actor_id', label: '操作人 ID', minWidth: 180 },
    { prop: 'action', label: '操作', width: 200 },
    { prop: 'resource_type', label: '资源类型', width: 140 },
    { prop: 'resource_id', label: '资源 ID', minWidth: 180 },
    { prop: 'method', label: '方法', width: 90 },
    { prop: 'path', label: '请求路径', minWidth: 220 },
    { prop: 'ip', label: '来源 IP', width: 140 },
    { prop: 'result', label: '结果', width: 90, type: 'tag', dict: AUDIT_RESULT_DICT },
    { prop: 'error_message', label: '错误信息', minWidth: 200 },
    { prop: 'before', label: '变更前', minWidth: 200, type: 'json' },
    { prop: 'after', label: '变更后', minWidth: 200, type: 'json' },
    { prop: 'request_id', label: '请求 ID', minWidth: 180 },
  ],
  fields: [],
}

/** 审批意见输入框：既是二次确认，也允许补充说明。 */
async function promptComment(title: string, placeholder: string): Promise<string | null> {
  try {
    const result = await ElMessageBox.prompt(placeholder, title, {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      inputPlaceholder: placeholder,
      inputValidator: (value: string) =>
        value && value.length > 500 ? '审批意见不能超过 500 字' : true,
    })
    return result.value?.trim() ? result.value.trim() : ''
  } catch {
    // 用户取消
    return null
  }
}

/**
 * 变更申请：事前关卡。
 * 闭环为 draft → pending → approved → applied → reverted（驳回走 rejected），
 * 行内操作按当前状态显隐，每一步都先二次确认。
 */
export const changeRequestsResource: ResourceDef = {
  key: 'change-requests',
  title: '变更申请',
  path: '/audit/change-requests',
  permission: { read: 'audit:change:read', write: 'audit:change:write' },
  searchPlaceholder: '搜索标题 / 变更类型',
  columns: [
    { prop: 'title', label: '标题', minWidth: 200 },
    {
      prop: 'change_type',
      label: '变更类型',
      width: 150,
      formatter: (row) => changeTypeLabel(row.change_type),
    },
    { prop: 'resource_type', label: '资源类型', width: 130 },
    { prop: 'resource_id', label: '资源 ID', minWidth: 180 },
    { prop: 'status', label: '状态', width: 110, type: 'tag', dict: STATUS_DICT },
    { prop: 'applicant_id', label: '申请人 ID', minWidth: 180 },
    { prop: 'approver_id', label: '审批人 ID', minWidth: 180 },
    { prop: 'reason', label: '变更原因', minWidth: 200 },
    { prop: 'before_snapshot', label: '变更前快照', minWidth: 220, type: 'json' },
    { prop: 'after_snapshot', label: '变更后快照', minWidth: 220, type: 'json' },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
    { prop: 'applied_at', label: '执行时间', width: 170, type: 'datetime' },
    { prop: 'reverted_at', label: '回滚时间', width: 170, type: 'datetime' },
  ],
  fields: [
    {
      name: 'change_type',
      label: '变更类型',
      type: 'select',
      options: CHANGE_TYPE_OPTIONS,
      required: true,
      createOnly: true,
      tip: '只有路由、额度、密钥、凭证、套餐支持自动执行与回滚',
    },
    { name: 'title', label: '标题', required: true },
    { name: 'resource_type', label: '资源类型', createOnly: true, tip: '如 route、quota' },
    { name: 'resource_id', label: '资源 ID', createOnly: true, tip: '变更目标对象 ID' },
    { name: 'reason', label: '变更原因', type: 'textarea' },
    {
      name: 'before_snapshot',
      label: '变更前快照',
      type: 'json',
      createOnly: true,
      tip: 'JSON 对象，回滚时按此写回；留空则无法回滚',
    },
    {
      name: 'after_snapshot',
      label: '变更后快照',
      type: 'json',
      createOnly: true,
      tip: 'JSON 对象，执行时按此写入线上配置',
    },
  ],
  rowActions: [
    {
      label: '审批通过',
      type: 'success',
      permission: 'audit:change:approve',
      hidden: (row) => row.status !== 'pending',
      handler: async ({ row, reload }) => {
        const comment = await promptComment('审批通过', '请填写审批意见（可选）')
        if (comment === null) return
        await httpPost(`/audit/change-requests/${row.id}/approve`, { comment: comment || undefined })
        ElMessage.success('已审批通过')
        await reload()
      },
    },
    {
      label: '驳回',
      type: 'danger',
      permission: 'audit:change:approve',
      hidden: (row) => row.status !== 'pending',
      handler: async ({ row, reload }) => {
        const comment = await promptComment('驳回变更申请', '请填写驳回原因')
        if (comment === null) return
        await httpPost(`/audit/change-requests/${row.id}/reject`, { comment: comment || undefined })
        ElMessage.success('已驳回')
        await reload()
      },
    },
    {
      label: '执行',
      type: 'warning',
      permission: 'audit:change:apply',
      hidden: (row) => row.status !== 'approved',
      confirm: '执行后变更内容将立即写入线上配置并生效，确认执行吗？',
      handler: async ({ row, reload }) => {
        await httpPost(`/audit/change-requests/${row.id}/apply`)
        ElMessage.success('变更已执行')
        await reload()
      },
    },
    {
      label: '回滚',
      type: 'danger',
      permission: 'audit:change:apply',
      hidden: (row) => row.status !== 'applied',
      confirm:
        '回滚会按「变更前快照」重写线上配置，影响正在生效的线上配置与业务流量，且不可再次执行，确认回滚吗？',
      handler: async ({ row, reload }) => {
        await httpPost(`/audit/change-requests/${row.id}/revert`)
        ElMessage.success('变更已回滚')
        await reload()
      },
    },
  ],
}
