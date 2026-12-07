"""种子数据。

幂等：重复执行不会产生重复数据。包含权限点码表、内置角色、平台超管、
默认组织、默认套餐与常见公共模型厂商。
"""

import asyncio

from sqlalchemy import select

from app.core.config import settings
from app.core.permissions import BUILTIN_ROLES, PERMISSION_DEFINITIONS, ROLE_PERMISSIONS
from app.core.security import hash_password
from app.db.base import Base
from app.db.session import engine, session_factory
from app.models.catalog import Provider
from app.models.org import Member, MemberRole, Organization, Permission, Plan, Role, RolePermission


async def seed_permissions(session) -> dict[str, Permission]:
    existing = {
        row.code: row for row in (await session.execute(select(Permission))).scalars().all()
    }
    for definition in PERMISSION_DEFINITIONS:
        if definition.code in existing:
            continue
        session.add(
            Permission(
                code=definition.code,
                name=definition.name,
                module=definition.module,
                description=definition.description,
            )
        )
    await session.flush()
    rows = (await session.execute(select(Permission))).scalars().all()
    return {row.code: row for row in rows}


async def seed_roles(session, permissions: dict[str, Permission]) -> dict[str, Role]:
    existing = {row.code: row for row in (await session.execute(select(Role))).scalars().all()}
    for definition in BUILTIN_ROLES:
        if definition.code in existing:
            continue
        session.add(
            Role(
                code=definition.code,
                name=definition.name,
                description=definition.description,
                scope=definition.scope,
                is_system=True,
                organization_id=None,
            )
        )
    await session.flush()
    roles = {row.code: row for row in (await session.execute(select(Role))).scalars().all()}

    for role_code, permission_codes in _role_permission_map().items():
        role = roles.get(role_code)
        if role is None:
            continue
        linked = {
            row.permission_id
            for row in (
                await session.execute(
                    select(RolePermission).where(RolePermission.role_id == role.id)
                )
            )
            .scalars()
            .all()
        }
        for code in permission_codes:
            permission = permissions.get(code)
            if permission is None or permission.id in linked:
                continue
            session.add(RolePermission(role_id=role.id, permission_id=permission.id))
    await session.flush()
    return roles


def _role_permission_map() -> dict[str, list[str]]:
    return ROLE_PERMISSIONS


async def seed_organization(session) -> Organization:
    stmt = select(Organization).where(Organization.code == "demo")
    org = (await session.execute(stmt)).scalar_one_or_none()
    if org is not None:
        return org
    org = Organization(
        name="示范组织",
        code="demo",
        description="初始化创建的示范组织",
        status="active",
        contact_email="demo@qizhidai.com",
    )
    session.add(org)
    await session.flush()
    return org


async def seed_plan(session) -> Plan:
    stmt = select(Plan).where(Plan.code == "standard")
    plan = (await session.execute(stmt)).scalar_one_or_none()
    if plan is not None:
        return plan
    plan = Plan(
        code="standard",
        name="标准版",
        description="面向中小团队的默认套餐",
        price_monthly=999.0,
        price_yearly=9990.0,
        included_tokens=10_000_000,
        included_requests=100_000,
        is_default=True,
        sort_order=1,
    )
    session.add(plan)
    await session.flush()
    return plan


async def seed_providers(session) -> None:
    presets = [
        {
            "code": "openai",
            "name": "OpenAI",
            "provider_type": "openai",
            "protocol": "openai-compatible",
            "base_url": "https://api.openai.com/v1",
            "is_public": True,
            "description": "OpenAI 官方接口",
        },
        {
            "code": "anthropic",
            "name": "Anthropic",
            "provider_type": "anthropic",
            "protocol": "anthropic-native",
            "base_url": "https://api.anthropic.com/v1",
            "is_public": True,
            "description": "Anthropic 官方接口",
        },
        {
            "code": "qwen",
            "name": "通义千问",
            "provider_type": "qwen",
            "protocol": "openai-compatible",
            "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "is_public": True,
            "description": "阿里云百炼（DashScope）兼容模式",
        },
        {
            "code": "deepseek",
            "name": "DeepSeek",
            "provider_type": "deepseek",
            "protocol": "openai-compatible",
            "base_url": "https://api.deepseek.com/v1",
            "is_public": True,
            "description": "DeepSeek 官方接口",
        },
    ]
    existing = {row.code for row in (await session.execute(select(Provider))).scalars().all()}
    for preset in presets:
        if preset["code"] in existing:
            continue
        session.add(Provider(**preset))
    await session.flush()


async def seed_super_admin(session, roles: dict[str, Role], org: Organization) -> Member:
    stmt = select(Member).where(Member.username == "admin")
    member = (await session.execute(stmt)).scalar_one_or_none()
    if member is not None:
        return member
    member = Member(
        organization_id=org.id,
        username="admin",
        email=settings.super_admin_email,
        password_hash=hash_password(settings.super_admin_password),
        display_name="平台超管",
        status="active",
        is_super_admin=True,
    )
    session.add(member)
    await session.flush()
    platform_admin = roles.get("platform_admin")
    if platform_admin is not None:
        session.add(MemberRole(member_id=member.id, role_id=platform_admin.id))
    await session.flush()
    return member


async def main() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        permissions = await seed_permissions(session)
        roles = await seed_roles(session, permissions)
        org = await seed_organization(session)
        await seed_plan(session)
        await seed_providers(session)
        admin = await seed_super_admin(session, roles, org)
        await session.commit()
        print(
            f"种子数据完成：权限点 {len(permissions)} 个，内置角色 {len(roles)} 个，"
            f"组织 {org.code}，超管 {admin.username}"
        )


if __name__ == "__main__":
    asyncio.run(main())
