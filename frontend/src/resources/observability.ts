/**
 * 观测与成本域的资源描述符。
 *
 * 该域是只读域：调用明细、用量记录、成本记录均由数据面异步回写，
 * 控制台只提供查询与统计，不提供新建、编辑、删除入口。
 */
import { STATUS_DICT } from '@/utils/dict'
import { formatCount } from '@/utils/format'
import type { ResourceDef } from '@/resources/types'

export const requestLogsResource: ResourceDef = {
  key: 'request-logs',
  title: '调用明细',
  path: '/observability/request-logs',
  permission: { read: 'observability:logs:read' },
  creatable: false,
  editable: false,
  deletable: false,
  searchPlaceholder: '搜索请求 ID / 上游模型',
  columns: [
    { prop: 'created_at', label: '调用时间', width: 170, type: 'datetime' },
    { prop: 'request_id', label: '请求 ID', width: 210 },
    { prop: 'trace_id', label: '链路 ID', width: 200 },
    { prop: 'upstream_model', label: '上游模型', width: 150 },
    { prop: 'status_code', label: '状态码', width: 90, type: 'number' },
    { prop: 'latency_ms', label: '耗时', width: 100, type: 'duration' },
    { prop: 'ttft_ms', label: '首字延迟', width: 110, type: 'duration' },
    {
      prop: 'total_tokens',
      label: '总 Token',
      width: 110,
      formatter: (row) => formatCount(Number(row.total_tokens ?? 0)),
    },
    { prop: 'is_cached', label: '缓存命中', width: 100, type: 'bool' },
    { prop: 'error_type', label: '错误类型', width: 140 },
    { prop: 'client_ip', label: '客户端 IP', width: 140 },
  ],
}

export const usageRecordsResource: ResourceDef = {
  key: 'usage-records',
  title: '用量记录',
  path: '/observability/usage-records',
  permission: { read: 'observability:usage:read' },
  creatable: false,
  editable: false,
  deletable: false,
  searchPlaceholder: '搜索关键字',
  columns: [
    { prop: 'stat_date', label: '统计日期', width: 120, type: 'date' },
    { prop: 'stat_hour', label: '统计小时', width: 100, type: 'number' },
    { prop: 'model_id', label: '模型 ID', width: 220 },
    { prop: 'member_id', label: '成员 ID', width: 220 },
    { prop: 'request_count', label: '请求数', width: 100, type: 'number' },
    {
      prop: 'prompt_tokens',
      label: '输入 Token',
      width: 120,
      formatter: (row) => formatCount(Number(row.prompt_tokens ?? 0)),
    },
    {
      prop: 'completion_tokens',
      label: '输出 Token',
      width: 120,
      formatter: (row) => formatCount(Number(row.completion_tokens ?? 0)),
    },
    {
      prop: 'total_tokens',
      label: '总 Token',
      width: 120,
      formatter: (row) => formatCount(Number(row.total_tokens ?? 0)),
    },
    {
      prop: 'cached_tokens',
      label: '缓存 Token',
      width: 120,
      formatter: (row) => formatCount(Number(row.cached_tokens ?? 0)),
    },
    { prop: 'billed_amount', label: '计费金额', width: 130, type: 'money' },
    { prop: 'currency', label: '币种', width: 80 },
  ],
}

export const costRecordsResource: ResourceDef = {
  key: 'cost-records',
  title: '成本记录',
  path: '/observability/cost-records',
  permission: { read: 'observability:cost:read' },
  creatable: false,
  editable: false,
  deletable: false,
  searchPlaceholder: '搜索关键字',
  columns: [
    { prop: 'stat_date', label: '统计日期', width: 120, type: 'date' },
    { prop: 'cost_type', label: '成本类型', width: 130 },
    { prop: 'model_id', label: '模型 ID', width: 220 },
    { prop: 'quantity', label: '数量', width: 110, type: 'number' },
    { prop: 'unit', label: '单位', width: 90 },
    { prop: 'unit_price', label: '单价', width: 120, type: 'money' },
    { prop: 'amount', label: '金额', width: 130, type: 'money' },
    { prop: 'currency', label: '币种', width: 80 },
    { prop: 'billing_status', label: '出账状态', width: 110, type: 'tag', dict: STATUS_DICT },
    { prop: 'invoice_id', label: '所属发票 ID', width: 220 },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
}
