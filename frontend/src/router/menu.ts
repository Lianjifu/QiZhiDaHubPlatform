/** 菜单与路由的唯一来源：按业务域组织，路由表与侧边栏都由它生成。 */
import type { Component } from 'vue'

export interface MenuNode {
  path: string
  title: string
  icon?: string
  /** 需要的权限点；空表示登录即可见 */
  permission?: string
  /** 不在侧边栏展示，入口由别处承载（如账号菜单）；路由照常生成 */
  hidden?: boolean
  component?: Component
  children?: MenuNode[]
}

/** 图标名对应 Element Plus 图标组件。 */
export const MENU: MenuNode[] = [
  {
    path: '/overview',
    title: '概览',
    icon: 'Odometer',
    children: [
      {
        path: '/overview/dashboard',
        title: '运营总览',
        permission: 'overview:read',
        component: () => import('@/views/overview/DashboardView.vue'),
      },
      {
        path: '/overview/alerts',
        title: '异常与告警',
        permission: 'overview:read',
        component: () => import('@/views/overview/AlertsView.vue'),
      },
    ],
  },
  {
    path: '/catalog',
    title: '模型资源',
    icon: 'Cpu',
    children: [
      {
        path: '/catalog/providers',
        title: '模型厂商',
        permission: 'catalog:provider:read',
        component: () => import('@/views/catalog/ProvidersView.vue'),
      },
      {
        path: '/catalog/credentials',
        title: '厂商凭证',
        permission: 'catalog:credential:read',
        component: () => import('@/views/catalog/CredentialsView.vue'),
      },
      {
        path: '/catalog/models',
        title: '模型目录',
        permission: 'catalog:model:read',
        component: () => import('@/views/catalog/ModelsView.vue'),
      },
      {
        path: '/catalog/virtual-models',
        title: '虚拟模型',
        permission: 'catalog:virtual:read',
        component: () => import('@/views/catalog/VirtualModelsView.vue'),
      },
    ],
  },
  {
    path: '/routing',
    title: '路由策略',
    icon: 'Share',
    children: [
      {
        path: '/routing/routes',
        title: '路由规则',
        permission: 'routing:route:read',
        component: () => import('@/views/routing/RoutesView.vue'),
      },
      {
        path: '/routing/fallbacks',
        title: '重试降级与熔断',
        permission: 'routing:fallback:read',
        component: () => import('@/views/routing/FallbacksView.vue'),
      },
      {
        path: '/routing/gray-releases',
        title: '灰度发布',
        permission: 'routing:gray:read',
        component: () => import('@/views/routing/GrayReleasesView.vue'),
      },
    ],
  },
  {
    path: '/traffic',
    title: '流量管控',
    icon: 'DataLine',
    children: [
      {
        path: '/traffic/rate-limits',
        title: '限流规则',
        permission: 'traffic:ratelimit:read',
        component: () => import('@/views/traffic/RateLimitsView.vue'),
      },
      {
        path: '/traffic/quotas',
        title: '算力额度',
        permission: 'traffic:quota:read',
        component: () => import('@/views/traffic/QuotasView.vue'),
      },
      {
        path: '/traffic/caches',
        title: '缓存策略',
        permission: 'traffic:cache:read',
        component: () => import('@/views/traffic/CachesView.vue'),
      },
      {
        path: '/traffic/instances',
        title: '网关实例',
        permission: 'traffic:instance:read',
        component: () => import('@/views/traffic/InstancesView.vue'),
      },
    ],
  },
  {
    path: '/observability',
    title: '观测与成本',
    icon: 'TrendCharts',
    children: [
      {
        path: '/observability/request-logs',
        title: '调用明细',
        permission: 'observability:logs:read',
        component: () => import('@/views/observability/RequestLogsView.vue'),
      },
      {
        path: '/observability/usage-records',
        title: '用量记录',
        permission: 'observability:usage:read',
        component: () => import('@/views/observability/UsageRecordsView.vue'),
      },
      {
        path: '/observability/cost-records',
        title: '成本记录',
        permission: 'observability:cost:read',
        component: () => import('@/views/observability/CostRecordsView.vue'),
      },
      {
        path: '/observability/metrics',
        title: '调用指标',
        permission: 'observability:metrics:read',
        component: () => import('@/views/observability/MetricsView.vue'),
      },
    ],
  },
  {
    path: '/security',
    title: '安全合规',
    icon: 'Lock',
    children: [
      {
        path: '/security/guardrails',
        title: '护栏规则',
        permission: 'security:guardrail:read',
        component: () => import('@/views/security/GuardrailsView.vue'),
      },
      {
        path: '/security/content-reviews',
        title: '内容审核',
        permission: 'security:review:read',
        component: () => import('@/views/security/ContentReviewsView.vue'),
      },
      {
        path: '/security/data-policies',
        title: '数据合规策略',
        permission: 'security:data:read',
        component: () => import('@/views/security/DataPoliciesView.vue'),
      },
      {
        path: '/security/risk-reports',
        title: '风险报告',
        permission: 'security:risk:read',
        component: () => import('@/views/security/RiskReportsView.vue'),
      },
    ],
  },
  {
    path: '/audit',
    title: '变更与审计',
    icon: 'Document',
    children: [
      {
        path: '/audit/logs',
        title: '审计日志',
        permission: 'audit:log:read',
        component: () => import('@/views/audit/AuditLogsView.vue'),
      },
      {
        path: '/audit/change-requests',
        title: '变更申请',
        permission: 'audit:change:read',
        component: () => import('@/views/audit/ChangeRequestsView.vue'),
      },
    ],
  },
  {
    path: '/org',
    title: '组织与账户',
    icon: 'OfficeBuilding',
    children: [
      {
        path: '/org/organizations',
        title: '组织',
        permission: 'org:organization:read',
        component: () => import('@/views/org/OrganizationsView.vue'),
      },
      {
        path: '/org/departments',
        title: '部门',
        permission: 'org:department:read',
        component: () => import('@/views/org/DepartmentsView.vue'),
      },
      {
        path: '/org/members',
        title: '成员',
        permission: 'org:member:read',
        component: () => import('@/views/org/MembersView.vue'),
      },
      {
        path: '/org/roles',
        title: '角色',
        permission: 'org:role:read',
        component: () => import('@/views/org/RolesView.vue'),
      },
      {
        path: '/org/permissions',
        title: '权限点码表',
        permission: 'org:role:read',
        component: () => import('@/views/org/PermissionsView.vue'),
      },
      {
        path: '/org/plans',
        title: '套餐',
        permission: 'org:billing:read',
        component: () => import('@/views/org/PlansView.vue'),
      },
      {
        path: '/org/subscriptions',
        title: '订阅',
        permission: 'org:billing:read',
        component: () => import('@/views/org/SubscriptionsView.vue'),
      },
      {
        path: '/org/invoices',
        title: '发票',
        permission: 'org:billing:read',
        component: () => import('@/views/org/InvoicesView.vue'),
      },
    ],
  },
  {
    path: '/system',
    title: '平台设置',
    icon: 'Setting',
    hidden: true,
    children: [
      {
        path: '/system/brand',
        title: '品牌与界面',
        permission: 'system:brand:read',
        component: () => import('@/views/system/BrandView.vue'),
      },
      {
        path: '/system/channels',
        title: '通知渠道',
        permission: 'system:channel:read',
        component: () => import('@/views/system/ChannelsView.vue'),
      },
      {
        path: '/system/alert-rules',
        title: '告警规则',
        permission: 'system:alert:read',
        component: () => import('@/views/system/AlertRulesView.vue'),
      },
      {
        path: '/system/api-keys',
        title: '开放平台密钥',
        permission: 'system:apikey:read',
        component: () => import('@/views/system/ApiKeysView.vue'),
      },
    ],
  },
  {
    path: '/support',
    title: '运营支持',
    icon: 'Service',
    children: [
      {
        path: '/support/announcements',
        title: '公告',
        permission: 'support:announcement:read',
        component: () => import('@/views/support/AnnouncementsView.vue'),
      },
      {
        path: '/support/tickets',
        title: '工单',
        permission: 'support:ticket:read',
        component: () => import('@/views/support/TicketsView.vue'),
      },
      {
        path: '/support/notifications',
        title: '站内通知',
        permission: 'support:notification:read',
        component: () => import('@/views/support/NotificationsView.vue'),
      },
    ],
  },
]
