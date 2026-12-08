"""组织与账户域的服务层。"""

from __future__ import annotations

import re
import secrets
from datetime import UTC, date, datetime, time, timedelta
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessError, ConflictError, NotFoundError
from app.core.pagination import PageParams
from app.core.security import hash_password
from app.models.observability import CostRecord
from app.models.org import (
    Department,
    Invoice,
    Member,
    MemberRole,
    Organization,
    Permission,
    Plan,
    Role,
    RolePermission,
    Subscription,
)
from app.models.support import Notification
from app.services.base import CrudService, transaction
from app.services.notification import NotificationService


def _as_utc(value: datetime) -> datetime:
    """SQLite 不保存时区信息，读回的 datetime 是 naive 的，按 UTC 补齐后再比较。"""
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


async def _username_taken(session: AsyncSession, username: str) -> bool:
    """用户名全局唯一，跨租户检查。"""
    stmt = select(Member.id).where(Member.username == username).limit(1)
    return (await session.execute(stmt)).scalar_one_or_none() is not None


async def _email_taken(session: AsyncSession, email: str, exclude_id: str | None = None) -> bool:
    stmt = select(Member.id).where(Member.email == email)
    if exclude_id:
        stmt = stmt.where(Member.id != exclude_id)
    stmt = stmt.limit(1)
    return (await session.execute(stmt)).scalar_one_or_none() is not None


class OrganizationService(CrudService[Organization]):
    """组织（租户）管理。"""

    model = Organization
    search_fields = ("name", "code")
    not_found_message = "组织不存在"
    force_cross_tenant = True

    async def create_entity(self, data: dict) -> Organization:
        if await self.repo.exists(code=data["code"]):
            raise ConflictError("组织编码已存在")
        async with transaction(self.session):
            return await self.repo.create(**data)


class DepartmentService(CrudService[Department]):
    """部门管理。维护物化路径与层级。"""

    model = Department
    search_fields = ("name", "code")
    not_found_message = "部门不存在"

    async def create_entity(self, data: dict) -> Department:
        parent_id = data.get("parent_id")
        level = 1
        if parent_id:
            parent = await self.repo.get(parent_id)
            if parent is None:
                raise NotFoundError("上级部门不存在")
            level = parent.level + 1
        async with transaction(self.session):
            entity = await self.repo.create(**{**data, "level": level})
        await self._refresh_path(entity)
        return entity

    async def update_entity(self, entity: Department, data: dict) -> Department:
        if "parent_id" in data and data["parent_id"] != entity.parent_id:
            parent_id = data["parent_id"]
            if parent_id:
                parent = await self.repo.get(parent_id)
                if parent is None:
                    raise NotFoundError("上级部门不存在")
                if parent.path and entity.path and parent.path.startswith(entity.path):
                    raise BusinessError("不能将部门移动到自己的子部门下")
                data = {**data, "level": parent.level + 1}
        async with transaction(self.session):
            updated = await self.repo.update(entity, **data)
        if "parent_id" in data:
            await self._refresh_path(updated)
        return updated

    async def _refresh_path(self, entity: Department) -> None:
        if entity.parent_id:
            parent = await self.repo.get(entity.parent_id)
            base = parent.path if parent and parent.path else "/"
        else:
            base = "/"
        entity.path = f"{base}{entity.id}/"
        await self.session.commit()


class MemberService(CrudService[Member]):
    """成员管理。"""

    model = Member
    search_fields = ("username", "email", "display_name")
    not_found_message = "成员不存在"

    async def create_entity(self, data: dict) -> Member:
        role_ids: list[str] = data.pop("role_ids", [])
        if await _username_taken(self.session, data["username"]):
            raise ConflictError("用户名已存在")
        email = data.get("email")
        if email and await _email_taken(self.session, email):
            raise ConflictError("邮箱已被占用")
        password = data.pop("password")
        data["password_hash"] = hash_password(password)
        async with transaction(self.session):
            member = await self.repo.create(**data)
            await self._sync_roles(member.id, role_ids)
        return member

    async def update_entity(self, entity: Member, data: dict) -> Member:
        role_ids = data.pop("role_ids", None)
        if "email" in data and data["email"]:
            if await _email_taken(self.session, data["email"], exclude_id=entity.id):
                raise ConflictError("邮箱已被占用")
        async with transaction(self.session):
            updated = await self.repo.update(entity, **data)
            if role_ids is not None:
                await self._sync_roles(entity.id, role_ids)
        return updated

    async def _sync_roles(self, member_id: str, role_ids: list[str]) -> None:
        stmt = select(MemberRole).where(MemberRole.member_id == member_id)
        for link in (await self.session.execute(stmt)).scalars().all():
            await self.session.delete(link)
        for role_id in role_ids:
            role = await self.session.get(Role, role_id)
            if role is None:
                raise NotFoundError(f"角色 {role_id} 不存在")
            self.session.add(MemberRole(member_id=member_id, role_id=role_id))
        await self.session.flush()

    async def set_status(self, entity_id: str, status: str) -> Member:
        member = await self.get(entity_id)
        member.status = status
        await self.session.commit()
        return member

    async def reset_password(self, entity_id: str, new_password: str) -> Member:
        member = await self.get(entity_id)
        member.password_hash = hash_password(new_password)
        await self.session.commit()
        return member

    async def invite(self, data: dict) -> tuple[Member, str]:
        """创建受邀成员，返回成员与初始口令。

        口令只在这次返回中出现一次，平台不保存明文；由管理员线下转交。
        """
        password = secrets.token_urlsafe(12)
        username = data.get("username") or await self._unique_username(data.get("email", ""))
        payload = {**data, "username": username, "password": password}
        member = await self.create_entity(payload)
        return member, password

    async def _unique_username(self, email: str) -> str:
        base = re.sub(r"[^a-zA-Z0-9_.-]", "", email.split("@")[0])[:24] or "member"
        for _ in range(10):
            candidate = f"{base}{secrets.token_hex(3)}"
            if not await _username_taken(self.session, candidate):
                return candidate
        raise ConflictError("无法生成唯一用户名")

    async def batch_import(self, members: list[dict]) -> list[Member]:
        created: list[Member] = []
        for payload in members:
            created.append(await self.create_entity(payload))
        return created


class RoleService(CrudService[Role]):
    """角色与权限分配。"""

    model = Role
    search_fields = ("code", "name")
    not_found_message = "角色不存在"

    async def list_roles(self) -> list[Role]:
        """组织自有角色 + 平台内置角色。"""
        stmt = select(Role).where(
            (Role.organization_id == self.organization_id) | (Role.organization_id.is_(None))
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def list(self, params: PageParams) -> tuple[list[Role], int]:
        roles = await self.list_roles()
        keyword = params.keyword
        if keyword:
            roles = [r for r in roles if keyword in r.code or keyword in r.name]
        return roles, len(roles)

    async def create_entity(self, data: dict) -> Role:
        permission_ids: list[str] = data.pop("permission_ids", [])
        code = data["code"]
        stmt = select(Role).where(Role.code == code)
        existing = (await self.session.execute(stmt)).scalar_one_or_none()
        if existing is not None:
            raise ConflictError("角色编码已存在")
        async with transaction(self.session):
            role = await self.repo.create(**data)
            await self._sync_permissions(role.id, permission_ids)
        return role

    async def set_permissions(self, role_id: str, permission_ids: list[str]) -> Role:
        role = await self.get(role_id)
        if role.is_system:
            raise BusinessError("内置角色不允许修改权限")
        async with transaction(self.session):
            await self._sync_permissions(role.id, permission_ids)
        return role

    async def _sync_permissions(self, role_id: str, permission_ids: list[str]) -> None:
        stmt = select(RolePermission).where(RolePermission.role_id == role_id)
        for link in (await self.session.execute(stmt)).scalars().all():
            await self.session.delete(link)
        for permission_id in permission_ids:
            permission = await self.session.get(Permission, permission_id)
            if permission is None:
                raise NotFoundError(f"权限 {permission_id} 不存在")
            self.session.add(RolePermission(role_id=role_id, permission_id=permission_id))
        await self.session.flush()

    async def role_permission_ids(self, role_id: str) -> list[str]:
        """角色已关联的权限点 ID。前端配权限时用于回显勾选项。

        按权限码表的顺序返回（模块 + 权限码），前端勾选列表与回显顺序一致。
        """
        await self.get(role_id)
        stmt = (
            select(RolePermission.permission_id)
            .join(Permission, Permission.id == RolePermission.permission_id)
            .where(RolePermission.role_id == role_id)
            .order_by(Permission.module, Permission.code)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def list_permissions(self) -> list[Permission]:
        stmt = select(Permission).order_by(Permission.module, Permission.code)
        return list((await self.session.execute(stmt)).scalars().all())


class PlanService(CrudService[Plan]):
    """套餐管理。"""

    model = Plan
    search_fields = ("code", "name")
    not_found_message = "套餐不存在"
    force_cross_tenant = True

    async def create_entity(self, data: dict) -> Plan:
        code = data.get("code")
        if code:
            existing = await self.session.scalar(
                select(Plan.id).where(Plan.code == code, Plan.is_deleted.is_(False))
            )
            if existing:
                raise ConflictError(f"套餐编码 {code} 已存在")
        return await super().create_entity(data)


class SubscriptionService(CrudService[Subscription]):
    """订阅管理。"""

    model = Subscription
    search_fields = ()
    not_found_message = "订阅不存在"

    async def check_renewals(self) -> dict[str, int]:
        """订阅生命周期巡检。

        到期未续费的置为 expired 并通知；临近到期（renew_remind_days 内）的
        发一次续费提醒，同一订阅不重复提醒。
        """
        now = datetime.now(UTC)
        stmt = select(Subscription).where(
            Subscription.status == "active",
            Subscription.is_deleted.is_(False),
        )
        subscriptions = list((await self.session.execute(stmt)).scalars().all())
        notifications = NotificationService(self.session)
        expired = 0
        reminded = 0

        for subscription in subscriptions:
            end_at = _as_utc(subscription.end_at)
            if end_at <= now:
                subscription.status = "expired"
                expired += 1
                await notifications.notify(
                    organization_id=subscription.organization_id,
                    category="subscription",
                    level="warning",
                    title="订阅已到期",
                    content="订阅到期未续费，相关服务已停止，请尽快续费。",
                    source_type="subscription",
                    source_id=subscription.id,
                    member_ids=await notifications.member_ids_with_permission("org:billing:write"),
                )
                continue

            days_left = (end_at - now).days
            if days_left > subscription.renew_remind_days:
                continue
            already = await self.session.scalar(
                select(func.count(Notification.id)).where(
                    Notification.organization_id == subscription.organization_id,
                    Notification.category == "subscription",
                    Notification.source_id == subscription.id,
                    Notification.is_deleted.is_(False),
                )
            )
            if already:
                continue
            await notifications.notify(
                organization_id=subscription.organization_id,
                category="subscription",
                level="info",
                title="订阅即将到期",
                content=f"订阅将在 {days_left} 天后到期，请及时续费。",
                source_type="subscription",
                source_id=subscription.id,
                member_ids=await notifications.member_ids_with_permission("org:billing:write"),
            )
            reminded += 1

        await self.session.commit()
        return {"expired": expired, "reminded": reminded}

    async def renew(self, entity_id: str, months: int | None = None) -> Subscription:
        subscription = await self.get(entity_id)
        plan = await self.session.get(Plan, subscription.plan_id)
        if plan is None:
            raise NotFoundError("套餐不存在")
        if months is None:
            months = 12 if subscription.billing_cycle == "yearly" else 1
        subscription.end_at = subscription.end_at + timedelta(days=30 * months)
        subscription.start_at = subscription.start_at or datetime.now(UTC)
        subscription.status = "active"
        await self.session.commit()
        return subscription


class InvoiceService(CrudService[Invoice]):
    """发票管理。"""

    model = Invoice
    search_fields = ("invoice_no",)
    not_found_message = "发票不存在"

    async def create_entity(self, data: dict) -> Invoice:
        subscription = await self.session.get(Subscription, data["subscription_id"])
        if subscription is None:
            raise NotFoundError("订阅不存在")
        amount = data.get("amount", 0.0)
        tax_amount = data.get("tax_amount", 0.0)
        data["total_amount"] = round(amount + tax_amount, 2)
        data["invoice_no"] = f"INV{datetime.now(UTC):%Y%m%d}{uuid4().hex[:8].upper()}"
        async with transaction(self.session):
            return await self.repo.create(**data)

    async def generate_from_usage(
        self,
        organization_id: str,
        period_start: date,
        period_end: date,
        tax_rate: float = 0.0,
    ) -> Invoice:
        """按期间汇总未出账的成本记录，生成发票草稿并把成本记录标记为已出账。

        发票金额来自 `cost_records` 实算金额，不再靠人工填写，账单与用量同源。
        """
        sub_stmt = (
            select(Subscription)
            .where(
                Subscription.organization_id == organization_id,
                Subscription.is_deleted.is_(False),
            )
            .order_by(Subscription.end_at.desc())
        )
        subscription = (await self.session.execute(sub_stmt)).scalars().first()
        if subscription is None:
            raise BusinessError("组织没有订阅记录，无法生成发票")

        cost_stmt = select(CostRecord).where(
            CostRecord.organization_id == organization_id,
            CostRecord.billing_status == "unbilled",
            CostRecord.stat_date >= period_start,
            CostRecord.stat_date <= period_end,
            CostRecord.is_deleted.is_(False),
        )
        records = list((await self.session.execute(cost_stmt)).scalars().all())
        if not records:
            raise BusinessError("所选期间没有未出账的成本记录")

        amount = round(sum(record.amount for record in records), 2)
        tax_amount = round(amount * tax_rate, 2)
        invoice = await self.create_entity(
            {
                "subscription_id": subscription.id,
                "amount": amount,
                "tax_amount": tax_amount,
                "currency": "CNY",
                "status": "draft",
                "period_start": datetime.combine(period_start, time.min),
                "period_end": datetime.combine(period_end, time.max),
            }
        )
        invoice.organization_id = organization_id
        async with transaction(self.session):
            for record in records:
                record.billing_status = "billed"
                record.invoice_id = invoice.id
        return invoice

    async def issue(self, entity_id: str) -> Invoice:
        invoice = await self.get(entity_id)
        if invoice.status != "draft":
            raise BusinessError("仅草稿状态的发票可以开具")
        invoice.status = "issued"
        invoice.issued_at = datetime.now(UTC)
        await self.session.commit()
        return invoice

    async def void(self, entity_id: str) -> Invoice:
        invoice = await self.get(entity_id)
        if invoice.status == "paid":
            raise BusinessError("已支付发票不能作废")
        invoice.status = "void"
        await self.session.commit()
        return invoice
