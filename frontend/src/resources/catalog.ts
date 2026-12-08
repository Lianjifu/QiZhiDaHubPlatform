/** 模型资源域的资源描述符。 */
import { httpPost } from '@/api/client'
import { PROTOCOL_OPTIONS, STATUS_OPTIONS } from '@/utils/dict'
import type { ResourceDef } from '@/resources/types'

export const providersResource: ResourceDef = {
  key: 'providers',
  title: '模型厂商',
  path: '/catalog/providers',
  permission: { read: 'catalog:provider:read', write: 'catalog:provider:write' },
  columns: [
    { prop: 'code', label: '厂商编码', width: 140 },
    { prop: 'name', label: '厂商名称', width: 160 },
    { prop: 'provider_type', label: '类型', width: 120 },
    { prop: 'protocol', label: '接入协议', width: 160 },
    { prop: 'base_url', label: '接入地址', minWidth: 240 },
    { prop: 'status', label: '状态', width: 100, type: 'tag' },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'code', label: '厂商编码', required: true, createOnly: true, tip: '全局唯一，如 openai' },
    { name: 'name', label: '厂商名称', required: true },
    { name: 'provider_type', label: '厂商类型', required: true, tip: '如 openai / anthropic / qwen' },
    { name: 'protocol', label: '接入协议', type: 'select', options: PROTOCOL_OPTIONS },
    { name: 'base_url', label: '接入地址', required: true, placeholder: 'https://api.openai.com/v1' },
    { name: 'api_version', label: 'API 版本', createOnly: true },
    { name: 'status', label: '状态', type: 'select', options: STATUS_OPTIONS, editOnly: true },
    { name: 'description', label: '描述', type: 'textarea' },
  ],
}

export const credentialsResource: ResourceDef = {
  key: 'credentials',
  title: '厂商凭证',
  path: '/catalog/provider-credentials',
  permission: { read: 'catalog:credential:read', write: 'catalog:credential:write' },
  columns: [
    { prop: 'name', label: '凭证名称', width: 160 },
    { prop: 'credential_type', label: '类型', width: 120 },
    { prop: 'key_prefix', label: '密钥前缀', width: 140 },
    { prop: 'endpoint_url', label: '接入地址', minWidth: 220 },
    { prop: 'weight', label: '权重', width: 90, type: 'number' },
    { prop: 'priority', label: '优先级', width: 90, type: 'number' },
    { prop: 'status', label: '状态', width: 100, type: 'tag' },
    { prop: 'last_verified_at', label: '最近校验', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'provider_id', label: '所属厂商 ID', required: true, createOnly: true },
    { name: 'name', label: '凭证名称', required: true },
    { name: 'secret', label: '密钥明文', type: 'password', required: true, createOnly: true },
    { name: 'credential_type', label: '凭证类型', createOnly: true, defaultValue: 'api_key' },
    { name: 'endpoint_url', label: '接入地址' },
    { name: 'weight', label: '权重', type: 'number', defaultValue: 100 },
    { name: 'priority', label: '优先级', type: 'number', defaultValue: 0 },
    { name: 'expires_at', label: '过期时间', type: 'datetime' },
    { name: 'status', label: '状态', type: 'select', options: STATUS_OPTIONS, editOnly: true },
  ],
  rowActions: [
    {
      label: '验证',
      permission: 'catalog:credential:verify',
      type: 'success',
      handler: async ({ row, reload }) => {
        await httpPost(`/catalog/provider-credentials/${row.id}/verify`)
        await reload()
      },
    },
  ],
}

export const modelsResource: ResourceDef = {
  key: 'models',
  title: '模型目录',
  path: '/catalog/models',
  permission: { read: 'catalog:model:read', write: 'catalog:model:write' },
  columns: [
    { prop: 'model_code', label: '模型编码', width: 180 },
    { prop: 'display_name', label: '显示名', width: 180 },
    { prop: 'provider_id', label: '厂商 ID', width: 220 },
    { prop: 'context_length', label: '上下文长度', width: 120, type: 'number' },
    { prop: 'input_price_per_1k', label: '输入单价/千token', width: 150, type: 'money' },
    { prop: 'output_price_per_1k', label: '输出单价/千token', width: 150, type: 'money' },
    { prop: 'currency', label: '币种', width: 80 },
    { prop: 'status', label: '状态', width: 100, type: 'tag' },
  ],
  fields: [
    { name: 'provider_id', label: '所属厂商 ID', required: true, createOnly: true },
    { name: 'model_code', label: '模型编码', required: true, createOnly: true },
    { name: 'display_name', label: '显示名', required: true },
    { name: 'capabilities', label: '能力标签', type: 'json', tip: '如 ["chat","tool_call"]' },
    { name: 'context_length', label: '上下文长度', type: 'number' },
    { name: 'max_output_tokens', label: '最大输出长度', type: 'number' },
    { name: 'input_price_per_1k', label: '输入单价（每千 token）', type: 'number', defaultValue: 0 },
    { name: 'output_price_per_1k', label: '输出单价（每千 token）', type: 'number', defaultValue: 0 },
    { name: 'currency', label: '币种', defaultValue: 'CNY' },
    { name: 'tags', label: '标签', type: 'json' },
    { name: 'status', label: '状态', type: 'select', options: STATUS_OPTIONS, editOnly: true },
    { name: 'description', label: '描述', type: 'textarea' },
  ],
}

export const virtualModelsResource: ResourceDef = {
  key: 'virtual-models',
  title: '虚拟模型',
  path: '/catalog/virtual-models',
  permission: { read: 'catalog:virtual:read', write: 'catalog:virtual:write' },
  columns: [
    { prop: 'code', label: '虚拟模型编码', width: 180 },
    { prop: 'display_name', label: '显示名', width: 180 },
    { prop: 'default_route_id', label: '默认路由 ID', width: 220 },
    { prop: 'guardrail_rule_id', label: '护栏规则 ID', width: 220 },
    { prop: 'quota_id', label: '额度 ID', width: 220 },
    { prop: 'status', label: '状态', width: 110, type: 'tag' },
    { prop: 'created_at', label: '创建时间', width: 170, type: 'datetime' },
  ],
  fields: [
    { name: 'code', label: '虚拟模型编码', required: true, createOnly: true },
    { name: 'display_name', label: '显示名', required: true },
    { name: 'default_route_id', label: '默认路由 ID' },
    { name: 'fallback_policy_id', label: '降级策略 ID' },
    { name: 'guardrail_rule_id', label: '护栏规则 ID' },
    { name: 'ratelimit_rule_id', label: '限流规则 ID' },
    { name: 'quota_id', label: '额度 ID' },
    { name: 'tags', label: '标签', type: 'json' },
    { name: 'status', label: '状态', type: 'select', options: STATUS_OPTIONS, editOnly: true },
    { name: 'description', label: '描述', type: 'textarea' },
  ],
  rowActions: [
    {
      label: '发布',
      permission: 'catalog:virtual:publish',
      type: 'success',
      confirm: '发布后该虚拟模型将对外提供服务，确认发布吗？',
      handler: async ({ row, reload }) => {
        await httpPost(`/catalog/virtual-models/${row.id}/publish`)
        await reload()
      },
    },
  ],
}
