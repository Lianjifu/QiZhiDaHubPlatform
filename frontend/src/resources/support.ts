/**
 * 运营支持域的资源描述符。
 *
 * 覆盖公告、工单与站内通知。站内通知是成员收件箱，只读，不支持新建 / 编辑 / 删除。
 */
import { reactive, ref } from 'vue'
import { httpPost, httpPut } from '@/api/client'
import { TICKET_PRIORITY_OPTIONS, TICKET_STATUS_OPTIONS } from '@/utils/dict'
import type { DictItem } from '@/utils/dict'
import type { FieldDef, ResourceDef, SelectOption } from '@/resources/types'

// ---------------------------------------------------------------- 工具
/** 对象 / 数组转成可编辑的 JSON 文本。 */
function toJsonText(value: unknown): string {
  if (value === undefined || value === null || value === '') return ''
  if (typeof value === 'string') return value
  return JSON.stringify(value, null, 2)
}

// ---------------------------------------------------------------- 字典
/** 公告状态。 */
export const ANNOUNCEMENT_STATUS_DICT: Record<string, DictItem> = {
  draft: { label: '草稿', color: 'info' },
  published: { label: '已发布', color: 'success' },
  scheduled: { label: '已排期', color: 'warning' },
  withdrawn: { label: '已撤回', color: 'info' },
}

/** 公告发布形式。 */
export const PUBLISH_TYPE_DICT: Record<string, DictItem> = {
  notice: { label: '站内公告', color: 'primary' },
  email: { label: '邮件', color: 'success' },
  sms: { label: '短信', color: 'warning' },
}

/** 工单状态。 */
export const TICKET_STATUS_DICT: Record<string, DictItem> = {
  open: { label: '未处理', color: 'warning' },
  pending: { label: '待跟进', color: 'warning' },
  processing: { label: '处理中', color: 'primary' },
  resolved: { label: '已解决', color: 'success' },
  closed: { label: '已关闭', color: 'info' },
}

/** 工单优先级。 */
export const TICKET_PRIORITY_DICT: Record<string, DictItem> = {
  low: { label: '低', color: 'info' },
  medium: { label: '中', color: 'primary' },
  high: { label: '高', color: 'warning' },
  urgent: { label: '紧急', color: 'danger' },
}

/** 工单来源渠道。 */
export const TICKET_CHANNEL_OPTIONS = [
  { label: '网页', value: 'web' },
  { label: '邮件', value: 'email' },
  { label: '电话', value: 'phone' },
  { label: '工单 API', value: 'api' },
]

/** 站内通知分类。 */
export const NOTIFICATION_CATEGORY_DICT: Record<string, DictItem> = {
  alert: { label: '告警', color: 'warning' },
  announcement: { label: '公告', color: 'primary' },
  subscription: { label: '订阅', color: 'info' },
  security: { label: '安全', color: 'danger' },
  billing: { label: '账单', color: 'info' },
  system: { label: '系统', color: 'info' },
}

/** 站内通知级别。 */
export const NOTIFICATION_LEVEL_DICT: Record<string, DictItem> = {
  info: { label: '提示', color: 'info' },
  warning: { label: '警告', color: 'warning' },
  critical: { label: '严重', color: 'danger' },
}

// ---------------------------------------------------------------- 操作弹窗
/**
 * 可选的处理人。
 *
 * 当前用户没有成员查看权限时为空，弹窗会退化为手工填写成员 ID。
 */
export const ticketAssigneeOptions = ref<SelectOption[]>([])

/** 一类操作弹窗：标题、字段、初值与提交逻辑。 */
export interface SupportParamDialog {
  title: string
  submitText?: string
  /** 字段在打开时计算，便于按当前可选成员动态切换控件。 */
  fields: () => FieldDef[]
  /** 行数据转成弹窗初值。 */
  initial: (row: Record<string, unknown>) => Record<string, unknown>
  /** 提交：把表单值提交给后端。 */
  submit: (values: Record<string, unknown>, row: Record<string, unknown>) => Promise<void>
}

export const SUPPORT_PARAM_DIALOGS: Record<string, SupportParamDialog> = {
  'announcement-scope': {
    title: '公告目标范围',
    submitText: '保存范围',
    fields: () => [
      {
        name: 'target_scope',
        label: '目标范围',
        type: 'json',
        tip: 'JSON 对象，如 {"department_ids":["部门ID"]}；留空表示面向全组织',
      },
    ],
    initial: (row) => ({ target_scope: toJsonText(row.target_scope) }),
    submit: async (values, row) => {
      await httpPut(`/support/announcements/${row.id}`, {
        target_scope: values.target_scope,
      })
    },
  },
  'ticket-assign': {
    title: '分派工单',
    submitText: '确认分派',
    fields: () => {
      const options = ticketAssigneeOptions.value
      return [
        options.length
          ? {
              name: 'assignee_id',
              label: '处理人',
              type: 'select' as const,
              options,
              required: true,
              tip: '选择接手的成员',
            }
          : {
              name: 'assignee_id',
              label: '处理人 ID',
              type: 'text' as const,
              required: true,
              tip: '填写成员 ID，可在组织成员页查询',
            },
      ]
    },
    initial: (row) => ({ assignee_id: row.assignee_id ?? '' }),
    submit: async (values, row) => {
      await httpPost(`/support/tickets/${row.id}/assign`, {
        assignee_id: values.assignee_id,
      })
    },
  },
  'ticket-resolve': {
    title: '解决工单',
    submitText: '确认解决',
    fields: () => [
      {
        name: 'resolution',
        label: '处理结果',
        type: 'textarea',
        required: true,
        placeholder: '记录问题原因与处理措施，会作为工单结论保存',
      },
    ],
    initial: (row) => ({ resolution: row.resolution ?? '' }),
    submit: async (values, row) => {
      await httpPost(`/support/tickets/${row.id}/resolve`, {
        resolution: values.resolution,
      })
    },
  },
}

/** 弹窗状态，由视图绑定弹窗组件。 */
export const paramDialog = reactive({
  visible: false,
  key: '',
  title: '',
  submitText: '确定',
  fields: [] as FieldDef[],
  initial: {} as Record<string, unknown>,
  row: {} as Record<string, unknown>,
})

/** 打开某个操作弹窗。 */
export function openParamDialog(key: string, row: Record<string, unknown>): void {
  const def = SUPPORT_PARAM_DIALOGS[key]
  if (!def) return
  paramDialog.key = key
  paramDialog.title = def.title
  paramDialog.submitText = def.submitText ?? '确定'
  paramDialog.fields = def.fields()
  paramDialog.initial = def.initial(row)
  paramDialog.row = row
  paramDialog.visible = true
}

/** 提交当前打开的操作弹窗。 */
export async function submitParamDialog(values: Record<string, unknown>): Promise<void> {
  const def = SUPPORT_PARAM_DIALOGS[paramDialog.key]
  if (!def) return
  await def.submit(values, paramDialog.row)
}

// ---------------------------------------------------------------- 公告
export interface AnnouncementItem {
  id: string
  title: string
  content: string
  publish_type: string
  status: string
  publish_at?: string | null
  expire_at?: string | null
  view_count: number
  created_at: string
}

export const announcementsResource: ResourceDef = {
  key: 'announcements',
  title: '公告',
  path: '/support/announcements',
  permission: { read: 'support:announcement:read', write: 'support:announcement:write' },
  searchPlaceholder: '搜索公告标题',
  columns: [
    { prop: 'title', label: '公告标题', minWidth: 220 },
    { prop: 'publish_type', label: '发布形式', width: 110, type: 'tag', dict: PUBLISH_TYPE_DICT },
    { prop: 'status', label: '状态', width: 100, type: 'tag', dict: ANNOUNCEMENT_STATUS_DICT },
    { prop: 'target_scope', label: '目标范围', minWidth: 160, type: 'json' },
    { prop: 'publish_at', label: '发布时间', width: 170, type: 'datetime' },
    { prop: 'expire_at', label: '失效时间', width: 170, type: 'datetime' },
    { prop: 'view_count', label: '阅读量', width: 100, type: 'number' },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'title', label: '公告标题', required: true, placeholder: '如：本周平台维护安排' },
    { name: 'content', label: '公告正文', type: 'textarea', required: true },
    { name: 'publish_type', label: '发布形式', type: 'select', options: PUBLISH_TYPE_DICT },
    {
      name: 'target_scope',
      label: '目标范围',
      type: 'json',
      createOnly: true,
      tip: 'JSON 对象，如 {"department_ids":["部门ID"]}；留空表示面向全组织',
    },
    { name: 'publish_at', label: '发布时间', type: 'datetime' },
    { name: 'expire_at', label: '失效时间', type: 'datetime' },
  ],
  rowActions: [
    {
      label: '发布',
      permission: 'support:announcement:write',
      type: 'success',
      confirm: '发布后公告会推送到目标成员的站内通知，且立即对外可见。确认发布吗？',
      hidden: (row) => row.status === 'published',
      handler: async ({ row, reload }) => {
        await httpPost(`/support/announcements/${row.id}/publish`)
        await reload()
      },
    },
    {
      label: '目标范围',
      permission: 'support:announcement:write',
      handler: ({ row }) => {
        openParamDialog('announcement-scope', row)
      },
    },
  ],
}

// ---------------------------------------------------------------- 工单
export interface TicketItem {
  id: string
  ticket_no: string
  title: string
  description?: string | null
  category?: string | null
  priority: string
  status: string
  requester_id?: string | null
  assignee_id?: string | null
  channel: string
  resolution?: string | null
  created_at: string
}

export const ticketsResource: ResourceDef = {
  key: 'tickets',
  title: '工单',
  path: '/support/tickets',
  permission: { read: 'support:ticket:read', write: 'support:ticket:write' },
  searchPlaceholder: '搜索工单号或标题',
  columns: [
    { prop: 'ticket_no', label: '工单号', width: 170 },
    { prop: 'title', label: '工单标题', minWidth: 220 },
    { prop: 'category', label: '分类', width: 120 },
    { prop: 'priority', label: '优先级', width: 100, type: 'tag', dict: TICKET_PRIORITY_DICT },
    { prop: 'status', label: '状态', width: 100, type: 'tag', dict: TICKET_STATUS_DICT },
    { prop: 'assignee_id', label: '处理人 ID', width: 200 },
    { prop: 'requester_id', label: '提交人 ID', width: 200 },
    { prop: 'channel', label: '来源', width: 90 },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'title', label: '工单标题', required: true, placeholder: '如：控制台无法导出账单' },
    { name: 'description', label: '问题描述', type: 'textarea' },
    { name: 'category', label: '工单分类', placeholder: '如：账单 / 可用性 / 账号' },
    { name: 'priority', label: '优先级', type: 'select', options: TICKET_PRIORITY_OPTIONS },
    { name: 'status', label: '状态', type: 'select', options: TICKET_STATUS_OPTIONS, editOnly: true },
    {
      name: 'channel',
      label: '来源渠道',
      type: 'select',
      options: TICKET_CHANNEL_OPTIONS,
      createOnly: true,
      defaultValue: 'web',
    },
    { name: 'requester_id', label: '提交人 ID', createOnly: true },
  ],
  rowActions: [
    {
      label: '分派',
      permission: 'support:ticket:write',
      handler: ({ row }) => {
        openParamDialog('ticket-assign', row)
      },
    },
    {
      label: '解决',
      permission: 'support:ticket:write',
      type: 'success',
      hidden: (row) => row.status === 'resolved' || row.status === 'closed',
      handler: ({ row }) => {
        openParamDialog('ticket-resolve', row)
      },
    },
  ],
}

// ---------------------------------------------------------------- 站内通知
export interface NotificationItem {
  id: string
  category: string
  level: string
  title: string
  content?: string | null
  is_read: boolean
  read_at?: string | null
  created_at: string
}

/** 站内通知是成员收件箱，只读。 */
export const notificationsResource: ResourceDef = {
  key: 'notifications',
  title: '站内通知',
  path: '/support/notifications',
  permission: { read: 'support:notification:read' },
  creatable: false,
  editable: false,
  deletable: false,
  searchPlaceholder: '搜索通知标题',
  columns: [
    { prop: 'category', label: '分类', width: 110, type: 'tag', dict: NOTIFICATION_CATEGORY_DICT },
    { prop: 'level', label: '级别', width: 100, type: 'tag', dict: NOTIFICATION_LEVEL_DICT },
    { prop: 'title', label: '通知标题', minWidth: 220 },
    { prop: 'content', label: '通知内容', minWidth: 260 },
    { prop: 'is_read', label: '阅读状态', width: 100, type: 'bool' },
    { prop: 'created_at', label: '收到时间', width: 170, type: 'datetime' },
  ],
}
