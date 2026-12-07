"""告警规则求值。

把「异常告警配置」变成真正会产生告警的机制：按规则统计窗口内的指标，
比较阈值后产生告警实例。同一时间桶内的同一规则只产生一条未关闭告警，
避免重复推送。
"""

from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.stats import percentile
from app.models.observability import CostRecord, RequestLog
from app.models.overview import Alert
from app.models.system import AlertRule
from app.models.traffic import Quota
from app.services.notification import NotificationService

LATENCY_SAMPLE_LIMIT = 5000
MIN_WINDOW_SECONDS = 60


class AlertEvaluationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def evaluate_all(self, organization_id: str | None = None) -> list[Alert]:
        stmt = select(AlertRule).where(AlertRule.enabled.is_(True), AlertRule.is_deleted.is_(False))
        if organization_id:
            stmt = stmt.where(AlertRule.organization_id == organization_id)
        rules = list((await self.session.execute(stmt)).scalars().all())

        created: list[Alert] = []
        for rule in rules:
            alert = await self.evaluate(rule)
            if alert is not None:
                created.append(alert)
        await self.session.commit()
        return created

    async def evaluate(self, rule: AlertRule) -> Alert | None:
        window = max(rule.duration_seconds or MIN_WINDOW_SECONDS, MIN_WINDOW_SECONDS)
        now = datetime.now(UTC)
        since = now - timedelta(seconds=window)

        value = await self._metric(rule.metric, rule.organization_id, since)
        if value is None or not _compare(value, rule.comparator, rule.threshold):
            return None

        fingerprint = f"{rule.id}:{rule.metric}:{int(now.timestamp()) // window}"
        existing = (
            await self.session.execute(
                select(Alert).where(
                    Alert.fingerprint == fingerprint,
                    Alert.status.in_(("open", "acked")),
                )
            )
        ).scalar_one_or_none()
        if existing is not None:
            return None

        alert = Alert(
            organization_id=rule.organization_id,
            rule_id=rule.id,
            alert_type=rule.metric,
            severity=rule.severity,
            title=rule.name,
            description=rule.description,
            status="open",
            fingerprint=fingerprint,
            metric_value=value,
            threshold=rule.threshold,
            triggered_at=now,
        )
        self.session.add(alert)
        await self.session.flush()
        await self._notify(alert)
        return alert

    async def _notify(self, alert: Alert) -> None:
        """把告警推给有权处理告警的成员，并投递到已配置的通知渠道。"""
        service = NotificationService(self.session)
        recipients = await service.member_ids_with_permission("overview:alert:ack")
        if not recipients:
            recipients = await service.active_member_ids(alert.organization_id)
        await service.notify(
            organization_id=alert.organization_id,
            category="alert",
            level=alert.severity,
            title=alert.title,
            content=alert.description,
            source_type="alert",
            source_id=alert.id,
            payload={
                "alert_type": alert.alert_type,
                "metric_value": alert.metric_value,
                "threshold": alert.threshold,
                "fingerprint": alert.fingerprint,
            },
            member_ids=recipients,
        )

    async def _metric(
        self, metric: str, organization_id: str | None, since: datetime
    ) -> float | None:
        if metric == "error_rate":
            return await self._error_rate(organization_id, since)
        if metric == "latency_p95":
            return await self._latency_p95(organization_id, since)
        if metric == "ttft":
            return await self._ttft(organization_id, since)
        if metric == "usage":
            return await self._usage(organization_id, since)
        if metric == "cost":
            return await self._cost(organization_id, since)
        if metric == "quota":
            return await self._quota_ratio(organization_id)
        return None

    async def _error_rate(self, organization_id: str | None, since: datetime) -> float | None:
        total = await self.session.scalar(
            select(func.count(RequestLog.id)).where(
                RequestLog.organization_id == organization_id,
                RequestLog.is_deleted.is_(False),
                RequestLog.created_at >= since,
            )
        )
        if not total:
            return None
        failed = await self.session.scalar(
            select(func.count(RequestLog.id)).where(
                RequestLog.organization_id == organization_id,
                RequestLog.is_deleted.is_(False),
                RequestLog.created_at >= since,
                RequestLog.status_code >= 400,
            )
        )
        return round(float(failed or 0) / float(total), 4)

    async def _latency_p95(self, organization_id: str | None, since: datetime) -> float | None:
        rows = (
            (
                await self.session.execute(
                    select(RequestLog.latency_ms)
                    .where(
                        RequestLog.organization_id == organization_id,
                        RequestLog.is_deleted.is_(False),
                        RequestLog.created_at >= since,
                    )
                    .order_by(RequestLog.latency_ms)
                    .limit(LATENCY_SAMPLE_LIMIT)
                )
            )
            .scalars()
            .all()
        )
        if not rows:
            return None
        return percentile(sorted(int(value) for value in rows), 0.95)

    async def _ttft(self, organization_id: str | None, since: datetime) -> float | None:
        value = await self.session.scalar(
            select(func.avg(RequestLog.ttft_ms)).where(
                RequestLog.organization_id == organization_id,
                RequestLog.is_deleted.is_(False),
                RequestLog.created_at >= since,
                RequestLog.ttft_ms.is_not(None),
            )
        )
        return None if value is None else round(float(value), 2)

    async def _usage(self, organization_id: str | None, since: datetime) -> float | None:
        value = await self.session.scalar(
            select(func.coalesce(func.sum(RequestLog.total_tokens), 0)).where(
                RequestLog.organization_id == organization_id,
                RequestLog.is_deleted.is_(False),
                RequestLog.created_at >= since,
            )
        )
        return float(value or 0)

    async def _cost(self, organization_id: str | None, since: datetime) -> float | None:
        value = await self.session.scalar(
            select(func.coalesce(func.sum(CostRecord.amount), 0)).where(
                CostRecord.organization_id == organization_id,
                CostRecord.is_deleted.is_(False),
                CostRecord.stat_date >= since.date(),
            )
        )
        return round(float(value or 0), 6)

    async def _quota_ratio(self, organization_id: str | None) -> float | None:
        rows = (
            await self.session.execute(
                select(Quota.limit_value, Quota.used_value).where(
                    Quota.organization_id == organization_id,
                    Quota.is_deleted.is_(False),
                    Quota.status == "active",
                )
            )
        ).all()
        ratios = [
            min(float(used) / float(limit), 1.0) for limit, used in rows if limit and limit > 0
        ]
        if not ratios:
            return None
        return round(max(ratios), 4)


def _compare(value: float, comparator: str, threshold: float) -> bool:
    match comparator:
        case "gt":
            return value > threshold
        case "gte":
            return value >= threshold
        case "lt":
            return value < threshold
        case "lte":
            return value <= threshold
        case "eq":
            return abs(value - threshold) < 1e-9
        case _:
            return False
