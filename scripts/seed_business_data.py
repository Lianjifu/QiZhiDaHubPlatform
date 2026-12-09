"""业务数据种子：把 10 个业务域写成一套连贯的模拟数据。

用法：

    uv run python scripts/seed_business_data.py             # 只补缺失数据（幂等）
    uv run python scripts/seed_business_data.py --reset     # 先清空业务表再写入
    uv run python scripts/seed_business_data.py --days 30   # 观测类数据铺多少天

原则：

* 所有数据都落到数据库，页面通过真实接口读取，不在代码里写死记录。
* 敏感字段走服务层写入，保证加密与哈希和线上一致。
* 幂等：以业务唯一键判断是否已存在，重复执行结果一致。
"""

import argparse
import asyncio
import random
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import delete, func, select

from app.core.security import hash_password
from app.db.base import Base
from app.db.seed import seed_permissions as base_seed_permissions
from app.db.seed import seed_roles as base_seed_roles
from app.db.session import engine, session_factory
from app.models.audit import AuditLog, ChangeRequest
from app.models.catalog import ModelEntry, Provider, ProviderCredential, VirtualModel
from app.models.observability import CostRecord, RequestLog, UsageRecord
from app.models.org import (
    Department,
    Invoice,
    Member,
    MemberRole,
    Organization,
    Plan,
    Role,
    RolePermission,
    Subscription,
)
from app.models.overview import Alert
from app.models.routing import FallbackPolicy, GrayRelease, Route
from app.models.security import ContentReview, DataPolicy, GuardrailRule, RiskReport
from app.models.support import Announcement, Notification, Ticket
from app.models.system import AlertRule, ApiKey, BrandSetting, NotifyChannel
from app.models.traffic import CachePolicy, GatewayInstance, Quota, RateLimitRule
from app.services.audit import AuditLogService
from app.services.catalog import ProviderCredentialService
from app.services.system import ApiKeyService

DEFAULT_ORG_CODE = "demo"
DEFAULT_DAYS = 30
# 演示成员口令，与超管默认口令一致，登录页一键填入用
DEFAULT_DEMO_PASSWORD = "Admin@123456"

# 种子成员的登录名，--reset 时保留（其余成员视为走查残留）
SEED_MEMBERS = {
    "ops_lead",
    "model_dev",
    "auditor",
    "finance",
    "support",
    "readonly",
}

# --reset 时清空的业务表（保留权限、角色、组织、套餐与超管）
RESET_TABLES: list[type] = [
    Provider,
    ProviderCredential,
    ModelEntry,
    VirtualModel,
    FallbackPolicy,
    Route,
    GrayRelease,
    RateLimitRule,
    Quota,
    CachePolicy,
    GatewayInstance,
    RequestLog,
    UsageRecord,
    CostRecord,
    GuardrailRule,
    ContentReview,
    DataPolicy,
    RiskReport,
    AlertRule,
    Alert,
    AuditLog,
    ChangeRequest,
    Department,
    Role,
    Plan,
    Subscription,
    Invoice,
    NotifyChannel,
    ApiKey,
    Announcement,
    Ticket,
    Notification,
]

rng = random.Random(20240601)


async def find_one(session, model, **filters):
    """按字段取值查一条记录。"""
    stmt = select(model)
    for key, value in filters.items():
        stmt = stmt.where(getattr(model, key) == value)
    return (await session.execute(stmt)).scalars().first()


async def clear_business_data(session) -> None:
    """清空业务表，保留权限点、内置角色、组织与超管。"""
    for model in RESET_TABLES:
        if model is Plan:
            # 默认套餐保留，只清业务新增的套餐
            await session.execute(delete(model).where(model.code != "standard"))
            continue
        if model is Role:
            # 内置角色保留，只清自定义角色
            count = await session.scalar(
                select(func.count()).select_from(model).where(model.is_system.is_(False))
            )
            if count:
                print(f"  清空 {model.__tablename__}：{count} 行（自定义角色）")
                custom_ids = (
                    (await session.execute(select(model.id).where(model.is_system.is_(False))))
                    .scalars()
                    .all()
                )
                await session.execute(
                    delete(RolePermission).where(RolePermission.role_id.in_(custom_ids))
                )
                await session.execute(delete(model).where(model.id.in_(custom_ids)))
            continue
        count = await session.scalar(select(func.count()).select_from(model))
        if count:
            print(f"  清空 {model.__tablename__}：{count} 行")
            await session.execute(delete(model))
    await clear_extra_members(session)
    await clear_extra_organizations(session)
    await session.flush()


async def clear_extra_organizations(session) -> None:
    """删掉走查脚本建的多余组织，只留目标组织。"""
    extras = (
        (await session.execute(select(Organization).where(Organization.code != DEFAULT_ORG_CODE)))
        .scalars()
        .all()
    )
    if not extras:
        return
    extra_ids = [o.id for o in extras]
    print(f"  清空 organizations：{len(extra_ids)} 行（走查残留）")
    await session.execute(delete(Organization).where(Organization.id.in_(extra_ids)))


async def clear_extra_members(session) -> None:
    """删掉走查脚本留下的成员，只保留超管与种子成员。"""
    extras = (
        (
            await session.execute(
                select(Member).where(
                    Member.is_super_admin.is_(False), Member.username.notin_(SEED_MEMBERS)
                )
            )
        )
        .scalars()
        .all()
    )
    if not extras:
        return
    extra_ids = [m.id for m in extras]
    print(f"  清空 members：{len(extra_ids)} 行（走查残留）")
    await session.execute(delete(MemberRole).where(MemberRole.member_id.in_(extra_ids)))
    # 部门负责人与组织归属先解绑，避免悬空外键
    await session.execute(
        Department.__table__.update()
        .where(Department.__table__.c.leader_member_id.in_(extra_ids))
        .values(leader_member_id=None)
    )
    await session.execute(
        Organization.__table__.update()
        .where(Organization.__table__.c.owner_member_id.in_(extra_ids))
        .values(owner_member_id=None)
    )
    await session.execute(delete(Member).where(Member.id.in_(extra_ids)))


async def ensure_base_seed(session) -> None:
    """补齐平台级基础数据：权限点、内置角色、超管角色绑定。"""
    permissions = await base_seed_permissions(session)
    roles = await base_seed_roles(session, permissions)
    admin = await find_one(session, Member, username="admin")
    if admin is not None:
        platform_admin = roles.get("platform_admin")
        if platform_admin is not None:
            link = await find_one(
                session, MemberRole, member_id=admin.id, role_id=platform_admin.id
            )
            if link is None:
                session.add(MemberRole(member_id=admin.id, role_id=platform_admin.id))
    await session.flush()


async def seed_departments(session, org_id) -> dict[str, Department]:
    """部门：研发部下挂一个子部门。"""
    presets = [
        {"name": "平台研发部", "code": "rd", "level": 1, "sort_order": 1},
        {"name": "模型接入组", "code": "rd-model", "level": 2, "sort_order": 2},
        {"name": "运营与合规部", "code": "ops", "level": 1, "sort_order": 3},
    ]
    result: dict[str, Department] = {}
    for preset in presets:
        dept = await find_one(session, Department, code=preset["code"])
        if dept is None:
            dept = Department(**preset, organization_id=org_id)
            session.add(dept)
            await session.flush()
        result[preset["code"]] = dept
    # 父子关系
    rd, group = result["rd"], result["rd-model"]
    if group.parent_id is None:
        group.parent_id = rd.id
        group.path = f"/{rd.code}/{group.code}"
    await session.flush()
    return result


async def seed_custom_roles(session, org_id) -> dict[str, Role]:
    """自定义角色：平台运营、审计专员。内置角色不动。"""
    presets = [
        {
            "code": "ops_manager",
            "name": "平台运营",
            "description": "负责模型接入、路由与额度配置",
            "scope": "org",
            "permission_codes": [
                "catalog:provider:read",
                "catalog:model:read",
                "catalog:virtual:read",
                "routing:route:read",
                "routing:route:write",
                "traffic:quota:read",
                "traffic:quota:write",
                "observability:usage:read",
                "observability:cost:read",
                "overview:read",
                "overview:alert:ack",
            ],
        },
        {
            "code": "compliance_auditor",
            "name": "审计专员",
            "description": "只读查看审计与合规数据",
            "scope": "org",
            "permission_codes": [
                "audit:log:read",
                "audit:change:read",
                "audit:change:write",
                "security:guardrail:read",
                "security:policy:read",
                "security:report:read",
                "observability:request:read",
            ],
        },
    ]
    from app.models.org import Permission

    permissions = {
        row.code: row for row in (await session.execute(select(Permission))).scalars().all()
    }
    result: dict[str, Role] = {}
    for preset in presets:
        role = await find_one(session, Role, code=preset["code"])
        if role is None:
            role = Role(
                code=preset["code"],
                name=preset["name"],
                description=preset["description"],
                scope=preset["scope"],
                organization_id=org_id,
                is_system=False,
            )
            session.add(role)
            await session.flush()
            for code in preset["permission_codes"]:
                permission = permissions.get(code)
                if permission is None:
                    continue
                exists = await find_one(
                    session, RolePermission, role_id=role.id, permission_id=permission.id
                )
                if exists is None:
                    session.add(RolePermission(role_id=role.id, permission_id=permission.id))
            await session.flush()
        result[preset["code"]] = role
    return result


async def seed_members(session, org_id, departments: dict[str, Department]) -> dict[str, Member]:
    """成员：覆盖超管之外的各类角色。"""
    presets = [
        {
            "username": "ops_lead",
            "email": "ops.lead@qizhidai.com",
            "display_name": "运营负责人",
            "job_title": "平台运营经理",
            "department": "ops",
            "role": "ops_manager",
        },
        {
            "username": "model_dev",
            "email": "model.dev@qizhidai.com",
            "display_name": "模型接入工程师",
            "job_title": "后端工程师",
            "department": "rd-model",
            "role": "operator",
        },
        {
            "username": "auditor",
            "email": "auditor@qizhidai.com",
            "display_name": "合规审计员",
            "job_title": "合规专员",
            "department": "ops",
            "role": "compliance_auditor",
        },
        {
            "username": "finance",
            "email": "finance@qizhidai.com",
            "display_name": "成本管理员",
            "job_title": "财务经理",
            "department": "ops",
            "role": "org_admin",
        },
        {
            "username": "support",
            "email": "support@qizhidai.com",
            "display_name": "支持工程师",
            "job_title": "技术支持",
            "department": "ops",
            "role": "member",
        },
        {
            "username": "readonly",
            "email": "readonly@qizhidai.com",
            "display_name": "业务观察员",
            "job_title": "产品经理",
            "department": "rd",
            "role": "member",
        },
    ]
    result: dict[str, Member] = {}
    for preset in presets:
        member = await find_one(session, Member, username=preset["username"])
        if member is None:
            dept = departments.get(preset["department"])
            member = Member(
                organization_id=org_id,
                username=preset["username"],
                email=preset["email"],
                display_name=preset["display_name"],
                job_title=preset["job_title"],
                department_id=dept.id if dept else None,
                # 演示成员统一用平台默认口令，登录页的「演示账号」一键填入
                password_hash=hash_password(DEFAULT_DEMO_PASSWORD),
                status="active",
                is_super_admin=False,
            )
            session.add(member)
            await session.flush()
        else:
            # 统一演示口令：登录页的「演示账号」一键填入依赖这个口令
            member.password_hash = hash_password(DEFAULT_DEMO_PASSWORD)
        # 角色绑定每次都补齐，保证 --reset 后不丢
        role = await find_one(session, Role, code=preset["role"])
        if role is not None:
            link = await find_one(session, MemberRole, member_id=member.id, role_id=role.id)
            if link is None:
                session.add(MemberRole(member_id=member.id, role_id=role.id))
        result[preset["username"]] = member
    await session.flush()
    # 回填部门负责人
    for dept in departments.values():
        if dept.leader_member_id is None:
            candidate = next(
                (
                    m
                    for m in result.values()
                    if m.department_id == dept.id and m.username in ("ops_lead", "model_dev")
                ),
                None,
            )
            if candidate is not None:
                dept.leader_member_id = candidate.id
    await session.flush()
    return result


async def seed_catalog(session, org_id) -> dict[str, object]:
    """模型资源：厂商、凭证、模型目录、虚拟模型。"""
    provider_presets = [
        {
            "code": "openai",
            "name": "OpenAI",
            "provider_type": "openai",
            "protocol": "openai-compatible",
            "base_url": "https://api.openai.com/v1",
            "api_version": "2024-06-01",
            "description": "GPT 系列模型官方接入点",
        },
        {
            "code": "anthropic",
            "name": "Anthropic",
            "provider_type": "anthropic",
            "protocol": "anthropic",
            "base_url": "https://api.anthropic.com/v1",
            "api_version": "2023-06-01",
            "description": "Claude 系列模型官方接入点",
        },
        {
            "code": "deepseek",
            "name": "DeepSeek",
            "provider_type": "deepseek",
            "protocol": "openai-compatible",
            "base_url": "https://api.deepseek.com/v1",
            "api_version": "2024-05-06",
            "description": "国产高性价比推理模型",
        },
        {
            "code": "qwen",
            "name": "通义千问",
            "provider_type": "qwen",
            "protocol": "openai-compatible",
            "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "api_version": "2024-05-15",
            "description": "阿里云百炼平台接入点",
        },
    ]
    providers: dict[str, Provider] = {}
    for preset in provider_presets:
        provider = await find_one(session, Provider, code=preset["code"])
        if provider is None:
            provider = Provider(**preset, organization_id=org_id, status="active")
            session.add(provider)
            await session.flush()
        providers[preset["code"]] = provider

    credential_service = ProviderCredentialService(session)
    credential_presets = [
        ("openai", "OpenAI 生产密钥", "sk-openai-prod-3f9a2c7d51b8e640"),
        ("anthropic", "Anthropic 生产密钥", "sk-ant-prod-77c1e0b94d2a65f8"),
        ("deepseek", "DeepSeek 备用密钥", "sk-deepseek-backup-19d3f7c5b0a2468e"),
        ("qwen", "千问生产密钥", "sk-qwen-prod-5a90c8e27b34d1f6"),
    ]
    for code, name, secret in credential_presets:
        exists = await find_one(session, ProviderCredential, name=name)
        if exists is None:
            await credential_service.create_entity(
                {
                    "provider_id": providers[code].id,
                    "name": name,
                    "secret": secret,
                    "credential_type": "api_key",
                    "endpoint_url": providers[code].base_url,
                    "weight": 100,
                    "priority": 0,
                }
            )
    await session.flush()

    model_presets = [
        ("openai", "gpt-4o", "GPT-4o", 128000, 16384, 0.0180, 0.0720, ["chat", "vision"]),
        ("openai", "gpt-4o-mini", "GPT-4o mini", 128000, 16384, 0.0011, 0.0043, ["chat", "fast"]),
        (
            "anthropic",
            "claude-3-5-sonnet",
            "Claude 3.5 Sonnet",
            200000,
            8192,
            0.0210,
            0.1050,
            ["chat", "long-context"],
        ),
        (
            "anthropic",
            "claude-3-5-haiku",
            "Claude 3.5 Haiku",
            200000,
            8192,
            0.0060,
            0.0300,
            ["chat", "fast"],
        ),
        ("deepseek", "deepseek-chat", "DeepSeek V3", 65536, 8192, 0.0020, 0.0080, ["chat", "code"]),
        (
            "deepseek",
            "deepseek-reasoner",
            "DeepSeek R1",
            65536,
            8192,
            0.0040,
            0.0160,
            ["chat", "reasoning"],
        ),
        ("qwen", "qwen-max", "通义千问 Max", 32768, 8192, 0.0200, 0.0600, ["chat"]),
        ("qwen", "qwen-plus", "通义千问 Plus", 131072, 8192, 0.0008, 0.0020, ["chat", "fast"]),
    ]
    models: dict[str, ModelEntry] = {}
    for (
        provider_code,
        model_code,
        display_name,
        ctx,
        out,
        in_price,
        out_price,
        tags,
    ) in model_presets:
        provider = providers[provider_code]
        model = await find_one(session, ModelEntry, provider_id=provider.id, model_code=model_code)
        if model is None:
            model = ModelEntry(
                organization_id=org_id,
                provider_id=provider.id,
                model_code=model_code,
                display_name=display_name,
                capabilities={"chat": True, "vision": "vision" in tags, "tools": True},
                context_length=ctx,
                max_output_tokens=out,
                input_price_per_1k=in_price,
                output_price_per_1k=out_price,
                currency="CNY",
                tags=tags,
                status="active",
            )
            session.add(model)
            await session.flush()
        models[model_code] = model

    return {"providers": providers, "models": models}


async def seed_routing(session, org_id, catalog: dict[str, object]) -> dict[str, object]:
    """路由策略：降级、路由规则、灰度发布。"""
    models = catalog["models"]

    fallback_presets = [
        {
            "name": "标准降级",
            "code": "fallback-standard",
            "max_retries": 2,
            "retry_status_codes": [429, 500, 502, 503],
            "timeout_ms": 30000,
            "backoff_strategy": "exponential",
            "backoff_ms": 500,
            "breaker_threshold": 5,
            "breaker_cooldown_ms": 30000,
            "order_index": 1,
        },
        {
            "name": "长文本降级",
            "code": "fallback-longtext",
            "max_retries": 1,
            "retry_status_codes": [500, 503],
            "timeout_ms": 60000,
            "backoff_strategy": "linear",
            "backoff_ms": 1000,
            "breaker_threshold": 3,
            "breaker_cooldown_ms": 60000,
            "order_index": 2,
        },
    ]
    fallbacks: dict[str, FallbackPolicy] = {}
    for preset in fallback_presets:
        policy = await find_one(session, FallbackPolicy, code=preset["code"])
        if policy is None:
            policy = FallbackPolicy(**preset, organization_id=org_id, status="active")
            session.add(policy)
            await session.flush()
        fallbacks[preset["code"]] = policy

    route_presets = [
        {
            "name": "默认对话路由",
            "code": "chat-default",
            "priority": 10,
            "strategy": "weighted",
            "target_type": "model",
            "target_ids": [models["gpt-4o"].id, models["claude-3-5-sonnet"].id],
            "weights": {models["gpt-4o"].id: 60, models["claude-3-5-sonnet"].id: 40},
            "match_conditions": {"channel": "app"},
            "fallback": "fallback-standard",
            "status": "enabled",
            "description": "面向 App 端的主链路",
        },
        {
            "name": "高并发路由",
            "code": "chat-highload",
            "priority": 20,
            "strategy": "least_cost",
            "target_type": "model",
            "target_ids": [models["deepseek-chat"].id, models["qwen-plus"].id],
            "weights": {models["deepseek-chat"].id: 70, models["qwen-plus"].id: 30},
            "match_conditions": {"channel": "batch"},
            "fallback": "fallback-standard",
            "status": "enabled",
            "description": "批处理与离线任务走低成本模型",
        },
        {
            "name": "备用对话路由",
            "code": "chat-standby",
            "priority": 90,
            "strategy": "failover",
            "target_type": "model",
            "target_ids": [models["gpt-4o-mini"].id, models["deepseek-reasoner"].id],
            "match_conditions": {"channel": "app"},
            "fallback": "fallback-longtext",
            "status": "enabled",
            "description": "主链路故障时的兜底",
        },
    ]
    routes: dict[str, Route] = {}
    for preset in route_presets:
        payload = dict(preset)
        fallback_code = payload.pop("fallback")
        payload["fallback_policy_id"] = fallbacks[fallback_code].id
        route = await find_one(session, Route, code=payload["code"])
        if route is None:
            route = Route(**payload, organization_id=org_id)
            session.add(route)
            await session.flush()
        routes[payload["code"]] = route

    gray_presets = [
        {
            "name": "gpt-4o-mini 灰度",
            "route": "chat-default",
            "target_model": "gpt-4o-mini",
            "traffic_percent": 20,
            "status": "running",
            "dimension": {"channel": "app"},
            "description": "新版本先放 20% 流量观察",
        },
        {
            "name": "qwen-plus 灰度",
            "route": "chat-highload",
            "target_model": "qwen-plus",
            "traffic_percent": 10,
            "status": "planned",
            "dimension": {"channel": "batch"},
            "description": "批量任务试跑千问",
        },
    ]
    grays: list[GrayRelease] = []
    for preset in gray_presets:
        route = routes[preset["route"]]
        model = catalog["models"][preset["target_model"]]
        gray = await find_one(session, GrayRelease, name=preset["name"])
        if gray is None:
            gray = GrayRelease(
                organization_id=org_id,
                name=preset["name"],
                route_id=route.id,
                target_model_id=model.id,
                traffic_percent=preset["traffic_percent"],
                dimension=preset["dimension"],
                status=preset["status"],
                description=preset["description"],
                start_at=datetime.now(UTC) - timedelta(days=2),
                end_at=datetime.now(UTC) + timedelta(days=14),
            )
            session.add(gray)
            await session.flush()
        grays.append(gray)

    return {"fallbacks": fallbacks, "routes": routes, "grays": grays}


async def seed_traffic(session, org_id, catalog, routing) -> dict[str, object]:
    """流量管控：限流、额度、缓存、网关实例。"""
    routes = routing["routes"]
    models = catalog["models"]

    limit_presets = [
        {
            "name": "全局默认限流",
            "scope": "organization",
            "limit_value": 600,
            "window_seconds": 60,
            "dimension": {"level": "default"},
            "route_id": routes["chat-default"].id,
            "priority": 10,
        },
        {
            "name": "高并发限流",
            "scope": "route",
            "limit_value": 1200,
            "window_seconds": 60,
            "dimension": {"route": "chat-highload"},
            "route_id": routes["chat-highload"].id,
            "priority": 20,
        },
        {
            "name": "单模型限流",
            "scope": "model",
            "limit_value": 300,
            "window_seconds": 60,
            "dimension": {"model": "gpt-4o"},
            "route_id": routes["chat-default"].id,
            "priority": 30,
        },
    ]
    limits: dict[str, RateLimitRule] = {}
    for preset in limit_presets:
        rule = await find_one(session, RateLimitRule, name=preset["name"])
        if rule is None:
            rule = RateLimitRule(**preset, organization_id=org_id, status="active")
            session.add(rule)
            await session.flush()
        limits[preset["name"]] = rule

    quota_presets = [
        {
            "target_type": "organization",
            "target_id": org_id,
            "quota_type": "tokens",
            "limit_value": 50_000_000,
            "reset_cycle": "monthly",
            "reset_at": datetime.now(UTC).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            + timedelta(days=30),
            "overage_policy": "notify",
        },
        {
            "target_type": "model",
            "target_id": models["gpt-4o"].id,
            "quota_type": "requests",
            "limit_value": 200_000,
            "reset_cycle": "monthly",
            "overage_policy": "block",
        },
        {
            "target_type": "model",
            "target_id": models["claude-3-5-sonnet"].id,
            "quota_type": "tokens",
            "limit_value": 20_000_000,
            "reset_cycle": "weekly",
            "overage_policy": "notify",
        },
    ]
    quotas: list[Quota] = []
    for preset in quota_presets:
        quota = await find_one(
            session,
            Quota,
            target_type=preset["target_type"],
            target_id=preset["target_id"],
            quota_type=preset["quota_type"],
        )
        if quota is None:
            quota = Quota(**preset, organization_id=org_id, used_value=0.0, status="active")
            session.add(quota)
            await session.flush()
        quotas.append(quota)

    cache_presets = [
        {
            "name": "精确缓存",
            "mode": "exact",
            "enabled": True,
            "ttl_seconds": 300,
            "scope": {"route": "chat-default"},
            "bypass_conditions": {"stream": False},
        },
        {
            "name": "语义缓存",
            "mode": "semantic",
            "enabled": True,
            "ttl_seconds": 1800,
            "similarity_threshold": 0.92,
            "scope": {"route": "chat-highload"},
            "bypass_conditions": {"temperature": 0},
        },
    ]
    caches: list[CachePolicy] = []
    for preset in cache_presets:
        policy = await find_one(session, CachePolicy, name=preset["name"])
        if policy is None:
            policy = CachePolicy(**preset, organization_id=org_id, status="active")
            session.add(policy)
            await session.flush()
        caches.append(policy)

    instance_presets = [
        {
            "instance_id": "gw-hb-01",
            "name": "华东网关 01",
            "version": "1.8.0",
            "endpoint": "https://gw-hb-01.dahub.internal",
            "instance_meta": {"zone": "cn-hangzhou", "replicas": 3},
        },
        {
            "instance_id": "gw-bj-02",
            "name": "华北网关 02",
            "version": "1.8.0",
            "endpoint": "https://gw-bj-02.dahub.internal",
            "instance_meta": {"zone": "cn-beijing", "replicas": 2},
        },
    ]
    instances: list[GatewayInstance] = []
    for preset in instance_presets:
        instance = await find_one(session, GatewayInstance, instance_id=preset["instance_id"])
        if instance is None:
            instance = GatewayInstance(
                **preset,
                organization_id=org_id,
                status="healthy",
                config_version=12,
                last_heartbeat_at=datetime.now(UTC) - timedelta(seconds=20),
            )
            session.add(instance)
            await session.flush()
        instances.append(instance)

    return {
        "limits": limits,
        "quotas": quotas,
        "caches": caches,
        "instances": instances,
    }


async def seed_security(session, org_id, members) -> dict[str, object]:
    """安全合规：护栏、内容审核、数据合规策略、风险报告。"""
    guard_presets = [
        {
            "name": "敏感词拦截",
            "code": "guard-sensitive-words",
            "rule_type": "keyword",
            "scope": "both",
            "pattern": {"keywords": ["身份证号", "银行卡密码", "内部密钥"]},
            "action": "block",
            "severity": "critical",
            "priority": 10,
            "description": "命中即阻断并转人工审核",
        },
        {
            "name": "PII 脱敏",
            "code": "guard-pii-mask",
            "rule_type": "pii",
            "scope": "input",
            "pattern": {"fields": ["email", "phone", "id_card"]},
            "action": "mask",
            "severity": "warning",
            "priority": 20,
            "description": "输入侧个人信息自动脱敏",
        },
        {
            "name": "越权工具拦截",
            "code": "guard-tool-guard",
            "rule_type": "tool",
            "scope": "both",
            "pattern": {"tools": ["shell.exec", "file.write"]},
            "action": "warn",
            "severity": "warning",
            "priority": 30,
            "description": "高危工具调用告警",
        },
    ]
    guardrails: dict[str, GuardrailRule] = {}
    for preset in guard_presets:
        rule = await find_one(session, GuardrailRule, code=preset["code"])
        if rule is None:
            rule = GuardrailRule(**preset, organization_id=org_id, status="active")
            session.add(rule)
            await session.flush()
        guardrails[preset["code"]] = rule

    reviewers = list(members.values())
    review_presets = [
        {
            "request_id": "seed-review-0001",
            "risk_category": "jailbreak",
            "risk_level": "critical",
            "action": "block",
            "review_status": "pending",
            "stage": "pre",
        },
        {
            "request_id": "seed-review-0002",
            "risk_category": "pii",
            "risk_level": "medium",
            "action": "mask",
            "review_status": "approved",
            "stage": "post",
        },
        {
            "request_id": "seed-review-0003",
            "risk_category": "pii",
            "risk_level": "low",
            "action": "pass",
            "review_status": "approved",
            "stage": "post",
        },
        {
            "request_id": "seed-review-0004",
            "risk_category": "violence",
            "risk_level": "high",
            "action": "block",
            "review_status": "rejected",
            "stage": "post",
        },
    ]
    reviews: list[ContentReview] = []
    for index, preset in enumerate(review_presets):
        review = await find_one(session, ContentReview, request_id=preset["request_id"])
        if review is None:
            reviewer = reviewers[index % len(reviewers)] if reviewers else None
            review = ContentReview(
                organization_id=org_id,
                source_type="prompt",
                request_id=preset["request_id"],
                stage=preset["stage"],
                risk_category=preset["risk_category"],
                risk_level=preset["risk_level"],
                matched_rules=[preset["risk_category"]],
                action=preset["action"],
                review_status=preset["review_status"],
                reviewer_id=reviewer.id if reviewer else None,
                reviewed_at=datetime.now(UTC) - timedelta(hours=index + 1)
                if preset["review_status"] != "pending"
                else None,
            )
            session.add(review)
            await session.flush()
        reviews.append(review)

    policy_presets = [
        {
            "name": "个人信息脱敏策略",
            "policy_type": "masking",
            "scope": {"applies_to": ["input", "output"]},
            "mask_fields": ["email", "phone", "id_card", "bank_card"],
            "retention_days": 180,
            "backup_enabled": True,
            "backup_cron": "0 3 * * *",
            "encryption_algorithm": "AES-256-GCM",
            "encryption_key_id": "kms-key-01",
        },
        {
            "name": "调用日志留存策略",
            "policy_type": "retention",
            "scope": {"applies_to": ["request_logs"]},
            "mask_fields": [],
            "retention_days": 90,
            "backup_enabled": False,
            "encryption_algorithm": "AES-256-GCM",
            "encryption_key_id": "kms-key-02",
        },
    ]
    policies: list[DataPolicy] = []
    for preset in policy_presets:
        policy = await find_one(session, DataPolicy, name=preset["name"])
        if policy is None:
            policy = DataPolicy(**preset, organization_id=org_id, status="active")
            session.add(policy)
            await session.flush()
        policies.append(policy)

    report_presets = [
        {
            "report_name": "2024 上半年数据安全风险报告",
            "report_type": "compliance",
            "risk_level": "medium",
            "summary": "共发现 PII 外发 3 起，全部已阻断并完成整改。",
            "findings": [{"title": "客服场景邮箱外发", "level": "medium", "status": "fixed"}],
            "metrics": {"blocked": 12, "masked": 143, "false_positive": 5},
            "status": "published",
            "published_at": datetime.now(UTC) - timedelta(days=20),
        },
        {
            "report_name": "本周调用合规扫描",
            "report_type": "weekly",
            "risk_level": "low",
            "summary": "未发现高危外发，护栏命中以低风险为主。",
            "findings": [],
            "metrics": {"blocked": 2, "masked": 31},
            "status": "draft",
        },
    ]
    reports: list[RiskReport] = []
    for preset in report_presets:
        report = await find_one(session, RiskReport, report_name=preset["report_name"])
        if report is None:
            report = RiskReport(
                **preset,
                organization_id=org_id,
                period_start=datetime.now(UTC) - timedelta(days=30),
                period_end=datetime.now(UTC),
                generated_by="system",
            )
            session.add(report)
            await session.flush()
        reports.append(report)

    return {"guardrails": guardrails, "reviews": reviews, "policies": policies, "reports": reports}


async def seed_system(session, org_id, members) -> dict[str, object]:
    """平台设置：品牌、通知渠道、告警规则、开放平台密钥。"""
    # 品牌配置：登录页的 Logo、主色、页脚都读这里。
    # logo_url 留空——登录页在图片加载失败时回落到文字方块，
    # 不写指向不存在文件的路径。
    brand = await session.execute(
        select(BrandSetting).where(BrandSetting.organization_id.is_(None)).limit(1)
    )
    brand_row = brand.scalars().first()
    if brand_row is None:
        brand_row = BrandSetting(
            favicon_url="/favicon.svg",
            primary_color="#4f46e5",
            footer_text="企智搭 · 管理中枢",
            theme="auto",
        )
        session.add(brand_row)
    else:
        brand_row.primary_color = brand_row.primary_color or "#4f46e5"
        brand_row.footer_text = brand_row.footer_text or "企智搭 · 管理中枢"
        brand_row.favicon_url = brand_row.favicon_url or "/favicon.svg"
    await session.flush()

    channel_presets = [
        {
            "name": "运维群机器人",
            "channel_type": "webhook",
            "config": {"url": "https://hooks.example.com/dahub/ops"},
            "is_default": True,
        },
        {
            "name": "告警邮件",
            "channel_type": "email",
            "config": {"smtp": "smtp.example.com", "recipients": ["ops@qizhidai.com"]},
            "is_default": False,
        },
    ]
    channels: dict[str, NotifyChannel] = {}
    for preset in channel_presets:
        channel = await find_one(session, NotifyChannel, name=preset["name"])
        if channel is None:
            channel = NotifyChannel(**preset, organization_id=org_id, status="active")
            session.add(channel)
            await session.flush()
        channels[preset["name"]] = channel

    rule_presets = [
        {
            "name": "错误率告警",
            "metric": "error_rate",
            "comparator": "gt",
            "threshold": 0.05,
            "duration_seconds": 300,
            "severity": "critical",
            "scope": {"all": True},
            "channel_ids": [channels["运维群机器人"].id],
            "silence_window_minutes": 30,
            "description": "5 分钟错误率超过 5% 触发",
        },
        {
            "name": "P95 延迟告警",
            "metric": "latency_p95",
            "comparator": "gt",
            "threshold": 8000,
            "duration_seconds": 300,
            "severity": "warning",
            "scope": {"all": True},
            "channel_ids": [channels["运维群机器人"].id, channels["告警邮件"].id],
            "silence_window_minutes": 15,
            "description": "P95 延迟超过 8 秒触发",
        },
        {
            "name": "额度水位告警",
            "metric": "quota",
            "comparator": "gte",
            "threshold": 0.8,
            "duration_seconds": 600,
            "severity": "warning",
            "scope": {"target_type": "organization"},
            "channel_ids": [channels["告警邮件"].id],
            "silence_window_minutes": 60,
            "description": "额度使用率达到 80% 提醒",
        },
    ]
    rules: dict[str, AlertRule] = {}
    for preset in rule_presets:
        rule = await find_one(session, AlertRule, name=preset["name"])
        if rule is None:
            rule = AlertRule(**preset, organization_id=org_id, enabled=True)
            session.add(rule)
            await session.flush()
        rules[preset["name"]] = rule

    key_service = ApiKeyService(session)
    key_presets = ["App 端调用密钥", "批处理调用密钥", "内部服务调用密钥"]
    creator = next(iter(members.values()), None)
    keys: list[ApiKey] = []
    for name in key_presets:
        key = await find_one(session, ApiKey, name=name)
        if key is None:
            key, _raw = await key_service.create_key(
                {
                    "name": name,
                    "scopes": ["model:invoke", "usage:read"],
                    "organization_id": org_id,
                },
                created_by=creator.id if creator else None,
            )
        keys.append(key)
    await session.flush()

    return {"brand": brand_row, "channels": channels, "rules": rules, "keys": keys}


async def seed_org_billing(session, org_id) -> dict[str, object]:
    """组织与账户：套餐、订阅、发票。"""
    plan_presets = [
        {
            "code": "enterprise",
            "name": "旗舰版",
            "description": "面向大规模调用的企业套餐",
            "price_monthly": 4999.0,
            "price_yearly": 49990.0,
            "included_tokens": 200_000_000,
            "included_requests": 5_000_000,
            "features": {"专属路由": True, "灰度发布": True, "审计留痕": True},
            "is_default": False,
            "sort_order": 2,
        },
        {
            "code": "starter",
            "name": "入门版",
            "description": "小型团队试用套餐",
            "price_monthly": 199.0,
            "price_yearly": 1990.0,
            "included_tokens": 2_000_000,
            "included_requests": 20_000,
            "features": {"统一路由": True, "用量统计": True},
            "is_default": False,
            "sort_order": 3,
        },
    ]
    plans: dict[str, Plan] = {}
    for preset in plan_presets:
        plan = await find_one(session, Plan, code=preset["code"])
        if plan is None:
            plan = Plan(**preset, currency="CNY", status="active")
            session.add(plan)
            await session.flush()
        plans[preset["code"]] = plan

    now = datetime.now(UTC)
    subscription_presets = [
        {
            "plan": "standard",
            "status": "active",
            "billing_cycle": "monthly",
            "start_at": now - timedelta(days=40),
            "end_at": now + timedelta(days=20),
            "auto_renew": True,
            "renew_remind_days": 7,
        },
        {
            "plan": "enterprise",
            "status": "active",
            "billing_cycle": "yearly",
            "start_at": now - timedelta(days=200),
            "end_at": now + timedelta(days=165),
            "auto_renew": True,
            "renew_remind_days": 30,
        },
    ]
    subscriptions: list[Subscription] = []
    for preset in subscription_presets:
        payload = dict(preset)
        plan_code = payload.pop("plan")
        plan = plans.get(plan_code) or await find_one(session, Plan, code=plan_code)
        if plan is None:
            continue
        subscription = await find_one(
            session, Subscription, plan_id=plan.id, status=payload["status"]
        )
        if subscription is None:
            subscription = Subscription(
                **payload,
                plan_id=plan.id,
                organization_id=org_id,
            )
            session.add(subscription)
            await session.flush()
        subscriptions.append(subscription)

    invoices: list[Invoice] = []
    if subscriptions:
        sub = subscriptions[0]
        issued = await find_one(session, Invoice, invoice_no="INV-2024-0001")
        if issued is None:
            invoice = Invoice(
                organization_id=org_id,
                subscription_id=sub.id,
                invoice_no="INV-2024-0001",
                amount=999.0,
                tax_amount=59.94,
                total_amount=1058.94,
                currency="CNY",
                status="issued",
                period_start=now - timedelta(days=30),
                period_end=now - timedelta(days=1),
                issued_at=now - timedelta(days=25),
            )
            session.add(invoice)
            await session.flush()
            invoices.append(invoice)
        draft = await find_one(session, Invoice, invoice_no="INV-2024-0002")
        if draft is None:
            invoice = Invoice(
                organization_id=org_id,
                subscription_id=sub.id,
                invoice_no="INV-2024-0002",
                amount=1999.0,
                tax_amount=119.94,
                total_amount=2118.94,
                currency="CNY",
                status="draft",
                period_start=now - timedelta(days=30),
                period_end=now - timedelta(days=1),
            )
            session.add(invoice)
            await session.flush()
            invoices.append(invoice)

    return {"plans": plans, "subscriptions": subscriptions, "invoices": invoices}


async def seed_virtual_models(session, org_id, routing, traffic, security) -> list[VirtualModel]:
    """虚拟模型：对外暴露的模型别名，绑定路由、额度与护栏。"""
    presets = [
        {
            "code": "chat-general",
            "display_name": "通用对话模型",
            "description": "面向业务侧的默认对话入口，按权重分流到 GPT-4o 与 Claude 3.5 Sonnet",
            "default_route": "chat-default",
            "fallback": "fallback-standard",
            "quota": 0,
            "guardrail": "guard-sensitive-words",
            "ratelimit": "全局默认限流",
            "tags": ["对话", "默认入口"],
            "status": "published",
        },
        {
            "code": "code-fast",
            "display_name": "低成本代码模型",
            "description": "面向批量代码补全场景，优先走 DeepSeek 与千问",
            "default_route": "chat-highload",
            "fallback": "fallback-longtext",
            "quota": 1,
            "guardrail": "guard-tool-guard",
            "ratelimit": "高并发限流",
            "tags": ["代码", "低成本"],
            "status": "draft",
        },
    ]
    models: list[VirtualModel] = []
    for preset in presets:
        exists = await find_one(session, VirtualModel, code=preset["code"])
        if exists is not None:
            models.append(exists)
            continue
        quota = traffic["quotas"][preset["quota"]]
        model = VirtualModel(
            organization_id=org_id,
            code=preset["code"],
            display_name=preset["display_name"],
            description=preset["description"],
            status=preset["status"],
            default_route_id=routing["routes"][preset["default_route"]].id,
            fallback_policy_id=routing["fallbacks"][preset["fallback"]].id,
            quota_id=quota.id,
            guardrail_rule_id=security["guardrails"][preset["guardrail"]].id,
            ratelimit_rule_id=traffic["limits"][preset["ratelimit"]].id,
            tags=preset["tags"],
            published_at=datetime.now(UTC) - timedelta(days=5)
            if preset["status"] == "published"
            else None,
        )
        session.add(model)
        await session.flush()
        models.append(model)
    return models


async def seed_support(session, org_id, members) -> dict[str, object]:
    """运营支持：公告、工单、站内通知。"""
    member_list = list(members.values())
    author = member_list[0] if member_list else None

    announcement_presets = [
        {
            "title": "网关灰度能力上线",
            "content": "路由策略新增灰度发布能力，支持按渠道与用户维度放量。",
            "publish_type": "notice",
            "status": "published",
            "publish_at": datetime.now(UTC) - timedelta(days=10),
        },
        {
            "title": "计费口径调整说明",
            "content": "自下月起成本记录按输入/输出 token 分别计价，出账口径同步更新。",
            "publish_type": "update",
            "status": "published",
            "publish_at": datetime.now(UTC) - timedelta(days=3),
        },
        {
            "title": "7 月 26 日凌晨维护窗口",
            "content": "凌晨 02:00-03:00 进行数据库维护，期间控制台只读。",
            "publish_type": "maintenance",
            "status": "draft",
        },
    ]
    announcements: list[Announcement] = []
    for preset in announcement_presets:
        announcement = await find_one(session, Announcement, title=preset["title"])
        if announcement is None:
            announcement = Announcement(
                **preset,
                organization_id=org_id,
                target_scope={"scope": "all"},
                author_id=author.id if author else None,
                view_count=rng.randint(20, 200),
            )
            session.add(announcement)
            await session.flush()
        announcements.append(announcement)

    ticket_presets = [
        {
            "ticket_no": "TK-20240601-001",
            "title": "anthropic 凭证校验失败",
            "description": "调用返回 401，疑似密钥过期。",
            "category": "catalog",
            "priority": "high",
            "status": "open",
            "channel": "web",
        },
        {
            "ticket_no": "TK-20240602-002",
            "title": "批量任务额度不足",
            "description": "批处理作业触发额度上限告警。",
            "category": "traffic",
            "priority": "medium",
            "status": "assigned",
            "channel": "web",
        },
        {
            "ticket_no": "TK-20240603-003",
            "title": "发票抬头需要修改",
            "description": "本月发票抬头变更，请重新开具。",
            "category": "billing",
            "priority": "low",
            "status": "resolved",
            "channel": "email",
            "resolution": "已作废原发票并重新开具。",
        },
        {
            "ticket_no": "TK-20240604-004",
            "title": "内容审核误拦截",
            "description": "正常业务文本被敏感词规则误判。",
            "category": "security",
            "priority": "medium",
            "status": "assigned",
            "channel": "web",
        },
        {
            "ticket_no": "TK-20240605-005",
            "title": "新增模型厂商接入咨询",
            "description": "希望接入内部推理集群。",
            "category": "catalog",
            "priority": "medium",
            "status": "open",
            "channel": "web",
        },
    ]
    tickets: list[Ticket] = []
    for index, preset in enumerate(ticket_presets):
        ticket = await find_one(session, Ticket, ticket_no=preset["ticket_no"])
        if ticket is None:
            requester = member_list[index % len(member_list)] if member_list else None
            assignee = member_list[(index + 1) % len(member_list)] if member_list else None
            ticket = Ticket(
                **preset,
                organization_id=org_id,
                requester_id=requester.id if requester else None,
                assignee_id=assignee.id if preset["status"] in ("assigned", "resolved") else None,
                resolved_at=datetime.now(UTC) - timedelta(hours=6)
                if preset["status"] == "resolved"
                else None,
            )
            session.add(ticket)
            await session.flush()
        tickets.append(ticket)

    notification_presets = [
        ("alert", "critical", "错误率超过阈值", "主链路近 5 分钟错误率 6.2%，请关注。", False),
        ("alert", "warning", "P95 延迟偏高", "chat-default 路由 P95 延迟 8.4 秒。", False),
        ("ticket", "info", "工单已分派", "工单 TK-20240602-002 已分派给你。", True),
        ("billing", "info", "发票已开具", "2024 年 6 月账单已开具，请查收。", True),
        (
            "announcement",
            "info",
            "计费口径调整说明",
            "自下月起成本记录按输入/输出 token 分别计价。",
            True,
        ),
    ]
    # 站内通知按收件人分流：超管收到告警类，其余为全员或成员个人
    admin = await find_one(session, Member, username="admin")
    recipients: list[Member | None] = [
        admin,
        admin,
        admin,
        admin,
        None,
    ]
    notifications: list[Notification] = []
    for index, (category, level, title, content, read) in enumerate(notification_presets):
        notification = await find_one(session, Notification, title=title)
        if notification is None:
            recipient = recipients[index] if index < len(recipients) else None
            notification = Notification(
                organization_id=org_id,
                member_id=recipient.id if recipient else None,
                category=category,
                level=level,
                title=title,
                content=content,
                source_type=category,
                delivery_status="sent",
                delivered_channels=["站内信"],
                is_read=read,
                read_at=datetime.now(UTC) - timedelta(hours=1) if read else None,
            )
            session.add(notification)
            await session.flush()
        notifications.append(notification)

    return {"announcements": announcements, "tickets": tickets, "notifications": notifications}


async def seed_observability(
    session, org_id, days: int, catalog, routing, members, system
) -> dict[str, object]:
    """观测与成本：按天铺调用明细、用量记录与成本记录。"""
    existing = await session.scalar(select(func.count()).select_from(RequestLog))
    if existing:
        return {"skipped": True}

    models = list(catalog["models"].values())
    routes = list(routing["routes"].values())
    member_list = list(members.values())
    keys = system["keys"]
    now = datetime.now(UTC)

    request_logs: list[RequestLog] = []
    usage_map: dict[tuple[date, str], UsageRecord] = {}
    for day_offset in range(days, -1, -1):
        day = (now - timedelta(days=day_offset)).date()
        weekday = day.weekday()
        base = 26 if weekday < 5 else 12
        for _ in range(max(base + rng.randint(-6, 10), 6)):
            model = rng.choice(models)
            route = rng.choice(routes)
            member = rng.choice(member_list) if member_list else None
            key = rng.choice(keys) if keys else None
            hour = rng.choices(
                population=list(range(24)),
                weights=[
                    1,
                    1,
                    1,
                    1,
                    1,
                    2,
                    4,
                    7,
                    10,
                    12,
                    12,
                    10,
                    8,
                    9,
                    11,
                    12,
                    11,
                    9,
                    8,
                    7,
                    5,
                    3,
                    2,
                    1,
                ],
                k=1,
            )[0]
            created_at = datetime.combine(day, datetime.min.time(), tzinfo=UTC) + timedelta(
                hours=hour, minutes=rng.randint(0, 59), seconds=rng.randint(0, 59)
            )
            failed = rng.random() < 0.05
            status_code = rng.choice([429, 500, 502, 503]) if failed else 200
            prompt_tokens = rng.randint(200, 4200)
            completion_tokens = 0 if failed else rng.randint(80, 1600)
            total_tokens = prompt_tokens + completion_tokens
            is_cached = rng.random() < 0.15
            latency = rng.randint(180, 5200) if not failed else rng.randint(400, 9000)
            request_logs.append(
                RequestLog(
                    organization_id=org_id,
                    request_id=f"seed-req-{day.strftime('%m%d')}-{len(request_logs):04d}",
                    trace_id=f"seed-trace-{day.strftime('%m%d')}-{len(request_logs):04d}",
                    api_key_id=key.id if key else None,
                    member_id=member.id if member else None,
                    provider_id=model.provider_id,
                    model_id=model.id,
                    route_id=route.id,
                    upstream_model=model.model_code,
                    status_code=status_code,
                    latency_ms=latency,
                    ttft_ms=rng.randint(120, 1800),
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=total_tokens,
                    is_cached=is_cached,
                    error_type=("upstream_error" if failed else None),
                    error_message=("上游返回 5xx" if failed else None),
                    client_ip=f"10.20.{rng.randint(1, 30)}.{rng.randint(2, 250)}",
                    created_at=created_at,
                )
            )
            # 聚合到用量记录
            usage_key = (day, model.id)
            usage = usage_map.get(usage_key)
            if usage is None:
                usage = UsageRecord(
                    organization_id=org_id,
                    api_key_id=key.id if key else None,
                    member_id=member.id if member else None,
                    provider_id=model.provider_id,
                    model_id=model.id,
                    route_id=route.id,
                    request_count=0,
                    prompt_tokens=0,
                    completion_tokens=0,
                    total_tokens=0,
                    cached_tokens=0,
                    billed_amount=0.0,
                    currency="CNY",
                    stat_date=day,
                    created_at=created_at,
                )
                usage_map[usage_key] = usage
                session.add(usage)
            usage.request_count += 1
            usage.prompt_tokens += prompt_tokens
            usage.completion_tokens += completion_tokens
            usage.total_tokens += total_tokens
            if is_cached:
                usage.cached_tokens += total_tokens
            usage.billed_amount += (
                prompt_tokens / 1000 * model.input_price_per_1k
                + completion_tokens / 1000 * model.output_price_per_1k
            )
    for log in request_logs:
        session.add(log)
    await session.flush()

    cost_records: list[CostRecord] = []
    for (day, model_id), usage in usage_map.items():
        model = catalog["models"][
            next(key for key, value in catalog["models"].items() if value.id == model_id)
        ]
        await session.flush()
        # 输入与输出分别计一条成本记录，贴近实际出账口径
        for cost_type, quantity, unit_price in (
            ("input", usage.prompt_tokens, model.input_price_per_1k),
            ("output", usage.completion_tokens, model.output_price_per_1k),
        ):
            if quantity <= 0:
                continue
            cost_records.append(
                CostRecord(
                    organization_id=org_id,
                    usage_record_id=usage.id,
                    cost_type=cost_type,
                    model_id=model_id,
                    quantity=quantity,
                    unit="token",
                    unit_price=unit_price,
                    amount=round(quantity / 1000 * unit_price, 4),
                    currency="CNY",
                    stat_date=day,
                    billing_status="unbilled",
                )
            )
    for cost in cost_records:
        session.add(cost)
    await session.flush()

    return {
        "requests": len(request_logs),
        "usages": len(usage_map),
        "costs": len(cost_records),
    }


async def seed_alerts(session, org_id, system, members) -> list[Alert]:
    """告警：覆盖 open / acked / silenced / resolved 四种状态。"""
    rules = system["rules"]
    member_list = list(members.values())
    presets = [
        ("错误率告警", "error_rate", "critical", 0.062, 0.05, "open", 2),
        ("P95 延迟告警", "latency_p95", "warning", 8400, 8000, "open", 1),
        ("额度水位告警", "quota", "warning", 0.83, 0.8, "acked", 5),
        ("错误率告警", "error_rate", "critical", 0.081, 0.05, "silenced", 9),
        ("P95 延迟告警", "latency_p95", "warning", 9200, 8000, "resolved", 26),
        ("额度水位告警", "quota", "warning", 0.91, 0.8, "resolved", 40),
    ]
    alerts: list[Alert] = []
    for index, (rule_name, metric, severity, value, threshold, status, hours) in enumerate(presets):
        rule = rules[rule_name]
        fingerprint = f"{rule.id}:{metric}:seed-{index}"
        exists = await find_one(session, Alert, fingerprint=fingerprint)
        if exists is not None:
            alerts.append(exists)
            continue
        triggered_at = datetime.now(UTC) - timedelta(hours=hours)
        alert = Alert(
            organization_id=org_id,
            rule_id=rule.id,
            alert_type=metric,
            severity=severity,
            title=rule.name,
            description=f"{rule.name}：当前值 {value}，阈值 {threshold}",
            status=status,
            fingerprint=fingerprint,
            resource_type="organization",
            metric_value=value,
            threshold=threshold,
            triggered_at=triggered_at,
            acked_by=member_list[0].id if status == "acked" and member_list else None,
            acked_at=triggered_at + timedelta(minutes=10) if status == "acked" else None,
            silenced_until=triggered_at + timedelta(hours=2) if status == "silenced" else None,
            resolved_at=triggered_at + timedelta(hours=3) if status == "resolved" else None,
        )
        session.add(alert)
        await session.flush()
        alerts.append(alert)
    return alerts


async def seed_audit(session, org_id, members, catalog) -> list[ChangeRequest]:
    """变更与审计：变更申请覆盖各状态，审计日志按写操作补齐。"""
    member_list = list(members.values())
    applicant = member_list[0] if member_list else None
    approver = member_list[1] if len(member_list) > 1 else applicant

    presets = [
        {
            "change_type": "route",
            "title": "调整默认对话路由权重",
            "reason": "GPT-4o 成本偏高，把权重下调到 40%",
            "resource_type": "route",
            "status": "draft",
            "before": {"weights": {"gpt-4o": 70}},
            "after": {"weights": {"gpt-4o": 60}},
        },
        {
            "change_type": "quota",
            "title": "上调组织月度 token 额度",
            "reason": "大促期间用量上涨",
            "resource_type": "quota",
            "status": "pending",
            "before": {"limit_value": 30_000_000},
            "after": {"limit_value": 50_000_000},
        },
        {
            "change_type": "credential",
            "title": "轮换 Anthropic 凭证",
            "reason": "季度密钥轮换",
            "resource_type": "provider_credential",
            "status": "approved",
            "before": {"key_prefix": "sk-an"},
            "after": {"secret": "sk-ant-rotated-8f2c"},
        },
        {
            "change_type": "route",
            "title": "灰度切回主模型",
            "reason": "灰度指标达标",
            "resource_type": "route",
            "status": "applied",
            "before": {"traffic_percent": 20},
            "after": {"traffic_percent": 0},
        },
        {
            "change_type": "plan",
            "title": "新增旗舰版套餐",
            "reason": "客户签约需要",
            "resource_type": "plan",
            "status": "rejected",
            "before": None,
            "after": {"code": "enterprise"},
        },
    ]
    requests: list[ChangeRequest] = []
    for preset in presets:
        request = await find_one(session, ChangeRequest, title=preset["title"])
        if request is None:
            request = ChangeRequest(
                organization_id=org_id,
                change_type=preset["change_type"],
                title=preset["title"],
                reason=preset["reason"],
                resource_type=preset["resource_type"],
                before_snapshot=preset["before"],
                after_snapshot=preset["after"],
                status=preset["status"],
                applicant_id=applicant.id if applicant else None,
                approver_id=approver.id
                if preset["status"] in ("approved", "applied", "rejected")
                else None,
                applied_at=datetime.now(UTC) - timedelta(days=1)
                if preset["status"] == "applied"
                else None,
            )
            session.add(request)
            await session.flush()
        requests.append(request)

    audit_service = AuditLogService(session)
    provider = next(iter(catalog["providers"].values()))
    existing = await session.scalar(select(func.count()).select_from(AuditLog))
    if not existing:
        for index, action in enumerate(
            [
                "providers.create",
                "providers.update",
                "models.create",
                "routes.create",
                "quotas.update",
                "members.invite",
                "roles.update",
                "apikeys.create",
            ]
        ):
            await audit_service.record(
                action=action,
                resource_type=action.split(".")[0],
                resource_id=provider.id if index < 3 else None,
                actor_type="member",
                actor_id=member_list[index % len(member_list)].id if member_list else None,
                method="POST",
                path=f"/api/v1/{action.split('.')[0]}",
                ip="10.20.1.8",
                user_agent="dahub-console/1.0",
                request_id=f"seed-audit-{index:04d}",
                after={"source": "seed"},
            )
    return requests


async def main() -> None:
    parser = argparse.ArgumentParser(description="写入 DaHub 业务演示数据")
    parser.add_argument("--reset", action="store_true", help="先清空业务表再写入")
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS, help="观测类数据铺多少天")
    parser.add_argument("--org", default=DEFAULT_ORG_CODE, help="目标组织编码")
    args = parser.parse_args()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        org = await find_one(session, Organization, code=args.org)
        if org is None:
            print(f"未找到组织 {args.org}，请先执行 python -m app.db.seed")
            return

        if args.reset:
            print("清空业务数据：")
            await clear_business_data(session)

        org_id = org.id
        await ensure_base_seed(session)
        departments = await seed_departments(session, org_id)
        roles = await seed_custom_roles(session, org_id)
        members = await seed_members(session, org_id, departments)
        catalog = await seed_catalog(session, org_id)
        routing = await seed_routing(session, org_id, catalog)
        traffic = await seed_traffic(session, org_id, catalog, routing)
        security = await seed_security(session, org_id, members)
        system = await seed_system(session, org_id, members)
        await seed_org_billing(session, org_id)
        virtual_models = await seed_virtual_models(session, org_id, routing, traffic, security)
        support = await seed_support(session, org_id, members)
        alerts = await seed_alerts(session, org_id, system, members)
        audit = await seed_audit(session, org_id, members, catalog)
        observability = await seed_observability(
            session, org_id, args.days, catalog, routing, members, system
        )

        # 额度用量与实际用量对齐
        total_tokens = await session.scalar(
            select(func.coalesce(func.sum(UsageRecord.total_tokens), 0)).where(
                UsageRecord.organization_id == org_id
            )
        )
        for quota in traffic["quotas"]:
            if quota.quota_type == "tokens" and quota.target_type == "organization":
                quota.used_value = float(total_tokens or 0)
            elif quota.quota_type == "tokens":
                quota.used_value = float(
                    await session.scalar(
                        select(func.coalesce(func.sum(UsageRecord.total_tokens), 0)).where(
                            UsageRecord.model_id == quota.target_id
                        )
                    )
                    or 0
                )
            else:
                quota.used_value = float(
                    await session.scalar(
                        select(func.coalesce(func.sum(UsageRecord.request_count), 0)).where(
                            UsageRecord.model_id == quota.target_id
                        )
                    )
                    or 0
                )

        # 部门负责人回填
        await session.flush()
        await session.commit()

        print(
            "业务种子完成："
            f"部门 {len(departments)}，成员 {len(members)}，角色 {len(roles)}，"
            f"厂商 {len(catalog['providers'])}，模型 {len(catalog['models'])}，"
            f"路由 {len(routing['routes'])}，灰度 {len(routing['grays'])}，"
            f"虚拟模型 {len(virtual_models)}，"
            f"额度 {len(traffic['quotas'])}，护栏 {len(security['guardrails'])}，"
            f"告警 {len(alerts)}，变更申请 {len(audit)}，"
            f"公告 {len(support['announcements'])}，工单 {len(support['tickets'])}，"
            f"观测 {observability}"
        )


if __name__ == "__main__":
    asyncio.run(main())
