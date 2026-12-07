from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessError
from app.models.catalog import VirtualModel
from app.models.overview import Alert
from app.models.traffic import Quota
from app.services.base import CrudService
from app.services.observability import ObservabilityService


class AlertService(CrudService[Alert]):
    """告警实例。"""

    model = Alert
    search_fields = ("title", "alert_type")
    not_found_message = "告警不存在"

    async def ack(self, entity_id: str, member_id: str) -> Alert:
        alert = await self.get(entity_id)
        if alert.status not in ("open", "silenced"):
            raise BusinessError("该告警不处于可确认状态")
        alert.status = "acked"
        alert.acked_by = member_id
        alert.acked_at = datetime.now(UTC)
        await self.session.commit()
        return alert

    async def silence(self, entity_id: str, minutes: int) -> Alert:
        alert = await self.get(entity_id)
        if alert.status == "resolved":
            raise BusinessError("已关闭的告警不能静默")
        alert.status = "silenced"
        alert.silenced_until = datetime.now(UTC) + timedelta(minutes=minutes)
        await self.session.commit()
        return alert


class OverviewService:
    """概览聚合。跨域只读，不写业务表（除告警的确认与静默状态）。"""

    def __init__(self, session: AsyncSession, organization_id: str | None) -> None:
        self.session = session
        self.organization_id = organization_id
        self.observability = ObservabilityService(session, organization_id)
        self.alerts = AlertService(session, organization_id)

    async def dashboard(self) -> dict:
        since = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)

        calls = await self.observability.calls(since)
        latency = await self.observability.latency(since)
        success = await self.observability.success_rate(since)
        cost = await self.observability.cost(since)

        active_alerts = int(
            await self.session.scalar(
                select(func.count(Alert.id)).where(
                    Alert.organization_id == self.organization_id,
                    Alert.status.in_(("open", "acked")),
                )
            )
            or 0
        )
        active_virtual_models = int(
            await self.session.scalar(
                select(func.count(VirtualModel.id)).where(
                    VirtualModel.organization_id == self.organization_id,
                    VirtualModel.status == "published",
                )
            )
            or 0
        )
        active_members = await self.observability.active_member_count()

        quota_rows = (
            await self.session.execute(
                select(
                    func.coalesce(func.sum(Quota.limit_value), 0),
                    func.coalesce(func.sum(Quota.used_value), 0),
                ).where(Quota.organization_id == self.organization_id)
            )
        ).one()
        quota_limit = float(quota_rows[0] or 0)
        quota_used = float(quota_rows[1] or 0)
        quota_ratio = round(min(quota_used / quota_limit, 1.0), 4) if quota_limit > 0 else 0.0

        return {
            "total_requests": calls["total_requests"],
            "success_rate": success["success_rate"],
            "avg_latency_ms": latency["avg_ms"],
            "p95_latency_ms": latency["p95_ms"],
            "total_tokens": calls["total_tokens"],
            "total_cost": cost["total_amount"],
            "currency": cost["currency"],
            "active_alerts": active_alerts,
            "active_virtual_models": active_virtual_models,
            "active_members": active_members,
            "quota_usage_ratio": quota_ratio,
        }

    async def trend(self, metric: str, days: int) -> list[dict]:
        return await self.observability.daily_series(days, metric)
