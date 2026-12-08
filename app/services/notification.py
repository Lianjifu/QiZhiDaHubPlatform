"""通知服务。

站内通知是所有事件的收件箱：告警、公告、订阅提醒、账单出账都落到这里。
外部渠道（邮件 / Webhook / 钉钉 / 飞书 / 企业微信）作为附加投递，
投递失败不影响站内通知的生成。
"""

import asyncio
import smtplib
import time
from datetime import UTC, datetime
from email.message import EmailMessage

import httpx
from sqlalchemy import func, select

from app.core.exceptions import BusinessError
from app.core.logging import get_logger
from app.core.pagination import PageParams
from app.models.org import Member, MemberRole, Permission, RolePermission
from app.models.support import Notification
from app.models.system import NotifyChannel
from app.services.base import CrudService, transaction

logger = get_logger("app.notification")

DELIVERY_TIMEOUT_SECONDS = 5.0
# 一次事件投递的总预算：渠道再多、业务请求也不会被拖长
DISPATCH_BUDGET_SECONDS = 5.0
WEBHOOK_CHANNELS = ("webhook", "dingtalk", "feishu", "wecom")


class NotificationService(CrudService[Notification]):
    """站内通知 + 渠道投递。"""

    model = Notification
    search_fields = ("title", "category")
    not_found_message = "通知不存在"

    # ------------------------------------------------------------ 收件人
    async def active_member_ids(self, organization_id: str | None) -> list[str]:
        if not organization_id:
            return []
        stmt = select(Member.id).where(
            Member.organization_id == organization_id,
            Member.status == "active",
            Member.is_deleted.is_(False),
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def member_ids_with_permission(self, permission_code: str) -> list[str]:
        """拥有指定权限点的活跃成员。用作告警等事件的收件人。"""
        stmt = (
            select(Member.id)
            .join(MemberRole, MemberRole.member_id == Member.id)
            .join(RolePermission, RolePermission.role_id == MemberRole.role_id)
            .join(Permission, Permission.id == RolePermission.permission_id)
            .where(
                Permission.code == permission_code,
                Member.status == "active",
                Member.is_deleted.is_(False),
            )
            .distinct()
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def active_channels(self, organization_id: str | None) -> list[NotifyChannel]:
        if not organization_id:
            return []
        stmt = select(NotifyChannel).where(
            NotifyChannel.organization_id == organization_id,
            NotifyChannel.status == "active",
            NotifyChannel.is_deleted.is_(False),
        )
        return list((await self.session.execute(stmt)).scalars().all())

    # ------------------------------------------------------------ 生成
    async def notify(
        self,
        *,
        organization_id: str | None,
        category: str,
        title: str,
        content: str | None = None,
        level: str = "info",
        member_ids: list[str] | None = None,
        source_type: str | None = None,
        source_id: str | None = None,
        payload: dict | None = None,
        dispatch: bool = True,
    ) -> list[Notification]:
        """生成站内通知并投递到外部渠道。

        `member_ids` 为 None 表示通知该组织的全部活跃成员。
        """
        targets = (
            member_ids if member_ids is not None else await self.active_member_ids(organization_id)
        )
        created: list[Notification] = []
        for member_id in targets:
            async with transaction(self.session):
                notification = await self.repo.create(
                    organization_id=organization_id,
                    member_id=member_id,
                    category=category,
                    level=level,
                    title=title,
                    content=content,
                    source_type=source_type,
                    source_id=source_id,
                    payload=payload,
                )
            created.append(notification)

        if dispatch and created:
            await self.dispatch(created)
        return created

    # ------------------------------------------------------------ 投递
    async def dispatch(self, notifications: list[Notification]) -> None:
        """把事件投递到组织级通知渠道。

        渠道是组织级运维通道（邮件组、Webhook、群机器人），同一事件对每个渠道
        只投递一次——按收件人逐条重发既会刷屏，也会把不可达渠道的等待时间
        乘以收件人数量。投递有硬超时，不可达的渠道不会拖住业务请求。
        """
        if not notifications:
            return
        channels = await self.active_channels(notifications[0].organization_id)
        if not channels:
            for notification in notifications:
                notification.delivery_status = "pending"
            await self.session.commit()
            return

        representative = notifications[0]
        delivered: list[str] = []
        errors: list[str] = []
        deadline = time.monotonic() + DISPATCH_BUDGET_SECONDS
        for channel in channels:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                errors.append(f"{channel.name}: 投递预算用尽，未尝试")
                continue
            try:
                await asyncio.wait_for(
                    self._deliver(channel, representative),
                    timeout=min(remaining, DELIVERY_TIMEOUT_SECONDS),
                )
                delivered.append(channel.name)
            except Exception as exc:
                errors.append(f"{channel.name}: {exc}")
                logger.warning(
                    "通知投递失败", extra={"channel": channel.name, "error": str(exc)}
                )

        for notification in notifications:
            notification.delivered_channels = delivered
            notification.delivery_error = "; ".join(errors) or None
            if delivered and errors:
                notification.delivery_status = "partial"
            elif delivered:
                notification.delivery_status = "sent"
            else:
                notification.delivery_status = "failed"
        await self.session.commit()

    async def _deliver(self, channel: NotifyChannel, notification: Notification) -> None:
        config = channel.config or {}
        if channel.channel_type == "email":
            await asyncio.to_thread(self._send_email, channel, notification)
            return
        if channel.channel_type not in WEBHOOK_CHANNELS:
            raise BusinessError(f"不支持的通知渠道类型：{channel.channel_type}")

        url = config.get("url")
        if not url:
            raise BusinessError("渠道未配置 URL")
        payload = {
            "title": notification.title,
            "content": notification.content,
            "level": notification.level,
            "category": notification.category,
            "organization_id": notification.organization_id,
            "source_type": notification.source_type,
            "source_id": notification.source_id,
            "created_at": notification.created_at.isoformat() if notification.created_at else None,
        }
        async with httpx.AsyncClient(timeout=DELIVERY_TIMEOUT_SECONDS) as client:
            response = await client.post(url, json=payload, headers=config.get("headers"))
            response.raise_for_status()

    @staticmethod
    def _send_email(channel: NotifyChannel, notification: Notification) -> None:
        config = channel.config or {}
        host = config.get("host")
        if not host:
            raise BusinessError("邮件渠道未配置 SMTP 主机")
        recipients = config.get("to") or []
        if not recipients:
            raise BusinessError("邮件渠道未配置收件人")

        message = EmailMessage()
        message["Subject"] = notification.title
        message["From"] = config.get("from", "dahun@localhost")
        message["To"] = ", ".join(recipients)
        message.set_content(notification.content or notification.title)

        port = int(config.get("port", 25))
        password = config.get("password") or channel.secret
        with smtplib.SMTP(host, port, timeout=DELIVERY_TIMEOUT_SECONDS) as smtp:
            if config.get("username"):
                smtp.login(config["username"], password or "")
            smtp.send_message(message)

    # ------------------------------------------------------------ 收件箱
    async def list_for_member(
        self, member_id: str, params: PageParams
    ) -> tuple[list[Notification], int]:
        """成员收件箱：发给本人的 + 发给全员的。"""
        stmt = select(Notification).where(
            Notification.organization_id == self.organization_id,
            Notification.is_deleted.is_(False),
            (Notification.member_id == member_id) | (Notification.member_id.is_(None)),
        )
        if params.keyword:
            like = f"%{params.keyword}%"
            stmt = stmt.where(Notification.title.ilike(like))
        total = await self.session.scalar(
            select(func.count()).select_from(stmt.order_by(None).subquery())
        )
        rows = (
            (
                await self.session.execute(
                    stmt.order_by(Notification.created_at.desc())
                    .limit(params.page_size)
                    .offset(params.offset)
                )
            )
            .scalars()
            .all()
        )
        return list(rows), int(total or 0)

    async def unread_count(self, member_id: str) -> int:
        stmt = select(func.count(Notification.id)).where(
            Notification.organization_id == self.organization_id,
            Notification.is_deleted.is_(False),
            Notification.is_read.is_(False),
            (Notification.member_id == member_id) | (Notification.member_id.is_(None)),
        )
        return int(await self.session.scalar(stmt) or 0)

    async def mark_read(self, notification_id: str, member_id: str) -> Notification:
        notification = await self.get(notification_id)
        if notification.member_id not in (None, member_id):
            raise BusinessError("通知不属于当前成员")
        if not notification.is_read:
            notification.is_read = True
            notification.read_at = datetime.now(UTC)
            await self.session.commit()
        return notification

    async def mark_all_read(self, member_id: str) -> int:
        stmt = select(Notification).where(
            Notification.organization_id == self.organization_id,
            Notification.is_deleted.is_(False),
            Notification.is_read.is_(False),
            (Notification.member_id == member_id) | (Notification.member_id.is_(None)),
        )
        notifications = list((await self.session.execute(stmt)).scalars().all())
        now = datetime.now(UTC)
        for notification in notifications:
            notification.is_read = True
            notification.read_at = now
        await self.session.commit()
        return len(notifications)
