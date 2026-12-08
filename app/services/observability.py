from datetime import UTC, datetime, timedelta

from sqlalchemy import Integer, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.pagination import PageParams
from app.core.stats import percentile
from app.models.observability import CostRecord, RequestLog, UsageRecord
from app.models.org import Member
from app.services.base import CrudService

LATENCY_SAMPLE_LIMIT = 5000


class RequestLogService(CrudService[RequestLog]):
    """调用明细。"""

    model = RequestLog
    search_fields = ("request_id", "upstream_model", "error_type")
    not_found_message = "调用记录不存在"

    async def list_filtered(
        self,
        params: PageParams,
        *,
        model_id: str | None = None,
        provider_id: str | None = None,
        member_id: str | None = None,
        status_code: int | None = None,
        since: datetime | None = None,
        until: datetime | None = None,
    ) -> tuple[list[RequestLog], int]:
        stmt = select(RequestLog).where(
            RequestLog.organization_id == self.organization_id,
            RequestLog.is_deleted.is_(False),
        )
        if model_id:
            stmt = stmt.where(RequestLog.model_id == model_id)
        if provider_id:
            stmt = stmt.where(RequestLog.provider_id == provider_id)
        if member_id:
            stmt = stmt.where(RequestLog.member_id == member_id)
        if status_code is not None:
            stmt = stmt.where(RequestLog.status_code == status_code)
        if since:
            stmt = stmt.where(RequestLog.created_at >= since)
        if until:
            stmt = stmt.where(RequestLog.created_at <= until)
        if params.keyword:
            like = f"%{params.keyword}%"
            stmt = stmt.where(
                RequestLog.request_id.ilike(like) | RequestLog.upstream_model.ilike(like)
            )
        total = await self.session.scalar(
            select(func.count()).select_from(stmt.order_by(None).subquery())
        )
        rows = (
            (
                await self.session.execute(
                    stmt.order_by(RequestLog.created_at.desc())
                    .limit(params.page_size)
                    .offset(params.offset)
                )
            )
            .scalars()
            .all()
        )
        return list(rows), int(total or 0)


class UsageRecordService(CrudService[UsageRecord]):
    """用量记录。"""

    model = UsageRecord
    search_fields = ()
    not_found_message = "用量记录不存在"


class CostRecordService(CrudService[CostRecord]):
    """成本记录。"""

    model = CostRecord
    search_fields = ()
    not_found_message = "成本记录不存在"


class ObservabilityService:
    """指标聚合。数据来自调用明细、用量与成本三张表，不另建汇总表。"""

    def __init__(self, session: AsyncSession, organization_id: str | None) -> None:
        self.session = session
        self.organization_id = organization_id

    def _scope(self, model):
        """租户 + 未删除条件。"""
        return (model.organization_id == self.organization_id, model.is_deleted.is_(False))

    async def calls(self, since: datetime, until: datetime | None = None) -> dict:
        stmt = select(
            func.count(RequestLog.id),
            func.coalesce(func.sum(RequestLog.prompt_tokens), 0),
            func.coalesce(func.sum(RequestLog.completion_tokens), 0),
            func.coalesce(func.sum(RequestLog.total_tokens), 0),
        ).where(*self._scope(RequestLog), RequestLog.created_at >= since)
        if until:
            stmt = stmt.where(RequestLog.created_at <= until)
        total, prompt, completion, tokens = (await self.session.execute(stmt)).one()
        cached = await self.session.scalar(
            select(func.coalesce(func.sum(UsageRecord.cached_tokens), 0)).where(
                *self._scope(UsageRecord), UsageRecord.stat_date >= since.date()
            )
        )
        days = max((datetime.now(UTC) - since).days + 1, 1)
        return {
            "total_requests": int(total or 0),
            "prompt_tokens": int(prompt or 0),
            "completion_tokens": int(completion or 0),
            "total_tokens": int(tokens or 0),
            "cached_tokens": int(cached or 0),
            "series": await self.daily_series(days, "calls"),
        }

    async def latency(self, since: datetime) -> dict:
        stmt = (
            select(RequestLog.latency_ms, RequestLog.ttft_ms)
            .where(*self._scope(RequestLog), RequestLog.created_at >= since)
            .order_by(RequestLog.latency_ms)
            .limit(LATENCY_SAMPLE_LIMIT)
        )
        rows = (await self.session.execute(stmt)).all()
        latencies = sorted(int(r[0]) for r in rows)
        ttfts = [int(r[1]) for r in rows if r[1] is not None]
        return {
            "avg_ms": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
            "p50_ms": percentile(latencies, 0.5),
            "p95_ms": percentile(latencies, 0.95),
            "p99_ms": percentile(latencies, 0.99),
            "avg_ttft_ms": round(sum(ttfts) / len(ttfts), 2) if ttfts else None,
        }

    async def success_rate(self, since: datetime) -> dict:
        stmt = select(
            func.count(RequestLog.id),
            func.coalesce(func.sum(func.cast(RequestLog.status_code < 400, Integer)), 0),
        ).where(*self._scope(RequestLog), RequestLog.created_at >= since)
        total, succeeded = (await self.session.execute(stmt)).one()
        total = int(total or 0)
        succeeded = int(succeeded or 0)
        return {
            "total": total,
            "succeeded": succeeded,
            "failed": total - succeeded,
            "success_rate": round(succeeded / total, 4) if total else 0.0,
        }

    async def cost(self, since: datetime) -> dict:
        stmt = select(
            func.coalesce(func.sum(CostRecord.amount), 0),
            func.coalesce(func.sum(CostRecord.quantity), 0),
        ).where(*self._scope(CostRecord), CostRecord.stat_date >= since.date())
        amount, quantity = (await self.session.execute(stmt)).one()
        by_model_stmt = (
            select(CostRecord.model_id, func.sum(CostRecord.amount))
            .where(*self._scope(CostRecord), CostRecord.stat_date >= since.date())
            .group_by(CostRecord.model_id)
        )
        by_model = [
            {"model_id": row[0], "amount": float(row[1] or 0)}
            for row in (await self.session.execute(by_model_stmt)).all()
        ]
        by_member_stmt = (
            select(
                UsageRecord.member_id,
                func.sum(UsageRecord.billed_amount),
            )
            .where(*self._scope(UsageRecord), UsageRecord.stat_date >= since.date())
            .group_by(UsageRecord.member_id)
        )
        by_member = [
            {"member_id": row[0], "amount": float(row[1] or 0)}
            for row in (await self.session.execute(by_member_stmt)).all()
        ]
        return {
            "total_amount": round(float(amount or 0), 4),
            "quantity": float(quantity or 0),
            "currency": "CNY",
            "by_model": by_model,
            "by_member": by_member,
        }

    async def daily_series(self, days: int, metric: str) -> list[dict]:
        since = datetime.now(UTC) - timedelta(days=days - 1)
        day_expr = func.date(RequestLog.created_at)
        stmt = (
            select(
                day_expr,
                func.count(RequestLog.id),
                func.coalesce(func.sum(RequestLog.total_tokens), 0),
            )
            .where(*self._scope(RequestLog), RequestLog.created_at >= since)
            .group_by(day_expr)
            .order_by(day_expr)
        )
        rows = (await self.session.execute(stmt)).all()
        series = []
        for day, requests, tokens in rows:
            value = requests if metric == "calls" else tokens
            series.append({"date": str(day), "value": float(value or 0)})
        return series

    async def active_member_count(self) -> int:
        stmt = select(func.count(Member.id)).where(
            Member.organization_id == self.organization_id,
            Member.status == "active",
            Member.is_deleted.is_(False),
        )
        return int(await self.session.scalar(stmt) or 0)
