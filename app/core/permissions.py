"""权限点码表与内置角色定义。

码表是控制面的唯一权限来源：seed 时写入 permissions 表，RBAC 依赖按 code 校验。
码表与前端菜单一一对应，新增权限点必须同步更新前端权限矩阵。
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class PermissionDef:
    code: str
    name: str
    module: str
    description: str = ""


_PERMISSION_ROWS: tuple[tuple[str, str, str], ...] = (
    # 概览
    ("overview:read", "查看概览", "overview"),
    ("overview:alert:ack", "确认告警", "overview"),
    # 模型资源
    ("catalog:provider:read", "查看模型厂商", "catalog"),
    ("catalog:provider:write", "编辑模型厂商", "catalog"),
    ("catalog:credential:read", "查看厂商凭证", "catalog"),
    ("catalog:credential:write", "编辑厂商凭证", "catalog"),
    ("catalog:credential:verify", "验证厂商凭证", "catalog"),
    ("catalog:model:read", "查看模型目录", "catalog"),
    ("catalog:model:write", "编辑模型目录", "catalog"),
    ("catalog:virtual:read", "查看虚拟模型", "catalog"),
    ("catalog:virtual:write", "编辑虚拟模型", "catalog"),
    ("catalog:virtual:publish", "发布虚拟模型", "catalog"),
    # 路由策略
    ("routing:route:read", "查看路由规则", "routing"),
    ("routing:route:write", "编辑路由规则", "routing"),
    ("routing:fallback:read", "查看降级策略", "routing"),
    ("routing:fallback:write", "编辑降级策略", "routing"),
    ("routing:gray:read", "查看灰度发布", "routing"),
    ("routing:gray:write", "编辑灰度发布", "routing"),
    # 流量管控
    ("traffic:ratelimit:read", "查看限流规则", "traffic"),
    ("traffic:ratelimit:write", "编辑限流规则", "traffic"),
    ("traffic:quota:read", "查看算力额度", "traffic"),
    ("traffic:quota:write", "编辑算力额度", "traffic"),
    ("traffic:cache:read", "查看缓存策略", "traffic"),
    ("traffic:cache:write", "编辑缓存策略", "traffic"),
    ("traffic:instance:read", "查看网关实例", "traffic"),
    # 观测与成本
    ("observability:logs:read", "查看调用明细", "observability"),
    ("observability:usage:read", "查看用量记录", "observability"),
    ("observability:cost:read", "查看成本记录", "observability"),
    ("observability:metrics:read", "查看指标看板", "observability"),
    # 安全合规
    ("security:guardrail:read", "查看护栏规则", "security"),
    ("security:guardrail:write", "编辑护栏规则", "security"),
    ("security:review:read", "查看内容审核", "security"),
    ("security:review:write", "处理内容审核", "security"),
    ("security:data:read", "查看数据合规策略", "security"),
    ("security:data:write", "编辑数据合规策略", "security"),
    ("security:risk:read", "查看风险报告", "security"),
    ("security:risk:write", "编辑风险报告", "security"),
    # 变更与审计
    ("audit:log:read", "查看审计日志", "audit"),
    ("audit:change:read", "查看变更申请", "audit"),
    ("audit:change:write", "发起变更申请", "audit"),
    ("audit:change:approve", "审批变更申请", "audit"),
    ("audit:change:apply", "执行变更申请", "audit"),
    # 组织与账户
    ("org:organization:read", "查看组织", "org"),
    ("org:organization:write", "编辑组织", "org"),
    ("org:department:read", "查看部门", "org"),
    ("org:department:write", "编辑部门", "org"),
    ("org:member:read", "查看成员", "org"),
    ("org:member:write", "编辑成员", "org"),
    ("org:member:invite", "邀请成员", "org"),
    ("org:member:import", "批量导入成员", "org"),
    ("org:role:read", "查看角色", "org"),
    ("org:role:write", "编辑角色", "org"),
    ("org:billing:read", "查看账单", "org"),
    ("org:billing:write", "编辑账单", "org"),
    # 平台设置
    ("system:brand:read", "查看品牌定制", "system"),
    ("system:brand:write", "编辑品牌定制", "system"),
    ("system:channel:read", "查看通知渠道", "system"),
    ("system:channel:write", "编辑通知渠道", "system"),
    ("system:alert:read", "查看告警规则", "system"),
    ("system:alert:write", "编辑告警规则", "system"),
    ("system:apikey:read", "查看密钥", "system"),
    ("system:apikey:write", "管理密钥", "system"),
    ("system:apikey:rotate", "轮换密钥", "system"),
    # 运营支持
    ("support:announcement:read", "查看公告", "support"),
    ("support:announcement:write", "编辑公告", "support"),
    ("support:notification:read", "查看站内通知", "support"),
    ("support:ticket:read", "查看工单", "support"),
    ("support:ticket:write", "处理工单", "support"),
)

PERMISSION_DEFINITIONS: tuple[PermissionDef, ...] = tuple(
    PermissionDef(code=code, name=name, module=module) for code, name, module in _PERMISSION_ROWS
)

ALL_PERMISSION_CODES: tuple[str, ...] = tuple(p.code for p in PERMISSION_DEFINITIONS)


@dataclass(frozen=True)
class RoleDef:
    code: str
    name: str
    scope: str
    description: str


def _expand(include_prefixes: tuple[str, ...], exclude_prefixes: tuple[str, ...] = ()) -> list[str]:
    return [
        code
        for code in ALL_PERMISSION_CODES
        if code.startswith(include_prefixes)
        and not any(code.startswith(prefix) for prefix in exclude_prefixes)
    ]


BUILTIN_ROLES: tuple[RoleDef, ...] = (
    RoleDef("platform_admin", "平台超管", "platform", "平台级全部权限，可跨租户"),
    RoleDef(
        "org_admin",
        "组织管理员",
        "org",
        "组织内全部权限，不含组织本身的创建与删除",
    ),
    RoleDef("operator", "运营", "org", "模型资源、路由策略、流量管控与观测"),
    RoleDef("auditor", "审计员", "org", "安全合规、变更审计与观测的只读权限"),
    RoleDef("member", "普通成员", "org", "概览与个人密钥"),
)

ROLE_PERMISSIONS: dict[str, list[str]] = {
    "platform_admin": list(ALL_PERMISSION_CODES),
    "org_admin": _expand(
        tuple(
            f"{m}:"
            for m in (
                "overview",
                "catalog",
                "routing",
                "traffic",
                "observability",
                "security",
                "audit",
                "org",
                "system",
                "support",
            )
        ),
        exclude_prefixes=("org:organization:write",),
    ),
    "operator": _expand(("overview:", "catalog:", "routing:", "traffic:", "observability:")),
    "auditor": _expand(("security:", "audit:", "observability:")),
    "member": ["overview:read", "system:apikey:read", "support:notification:read"],
}

# 审计员只读：移除写权限
ROLE_PERMISSIONS["auditor"] = [
    code
    for code in ROLE_PERMISSIONS["auditor"]
    if not code.endswith(":write") and code not in ("audit:change:approve", "audit:change:apply")
]

# 组织管理员不含组织本身写权限，但保留读权限
ROLE_PERMISSIONS["org_admin"] = [
    code for code in ROLE_PERMISSIONS["org_admin"] if code != "org:organization:write"
]
