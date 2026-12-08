"""用量入库服务。

数据面回传的每条调用在这里完成四件事：
1. 按 request_id 幂等去重；
2. 落调用明细与用量记录；
3. 按模型目录价格计算成本并落成本记录；
4. 扣减命中的算力额度，并更新密钥的最后使用时间。
"""

from datetime import UTC, datetime

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.time import as_utc
from app.models.catalog import ModelEntry
from app.models.observability import CostRecord, RequestLog, UsageRecord
from app.models.system import ApiKey
from app.models.traffic import Quota
from app.schemas.internal import UsageItem


class UsageIngestService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def ingest(self, items: list[UsageItem]) -> tuple[int, int]:
        request_ids = [item.request_id for item in items]
        existing: set[str] = set()
        if request_ids:
            rows = (
                (
                    await self.session.execute(
                        select(RequestLog.request_id).where(RequestLog.request_id.in_(request_ids))
                    )
                )
                .scalars()
                .all()
            )
            existing = set(rows)

        accepted = 0
        duplicated = 0
        prices: dict[str, tuple[float, float, str]] = {}
        for item in items:
            if item.request_id in existing:
                duplicated += 1
                continue
            if item.model_id and item.model_id not in prices:
                prices[item.model_id] = await self._price(item.model_id)
            await self._record(item, prices.get(item.model_id or "", (0.0, 0.0, "CNY")))
            accepted += 1

        await self.session.commit()
        return accepted, duplicated

    async def _price(self, model_id: str) -> tuple[float, float, str]:
        model = await self.session.get(ModelEntry, model_id)
        if model is None:
            return (0.0, 0.0, "CNY")
        return (model.input_price_per_1k, model.output_price_per_1k, model.currency)

    async def _record(self, item: UsageItem, price: tuple[float, float, str]) -> None:
        occurred_at = item.occurred_at or datetime.now(UTC)
        input_price, output_price, currency = price
        amount = round(
            (item.prompt_tokens / 1000) * input_price
            + (item.completion_tokens / 1000) * output_price,
            6,
        )

        self.session.add(
            RequestLog(
                request_id=item.request_id,
                trace_id=item.trace_id,
                organization_id=item.organization_id,
                api_key_id=item.api_key_id,
                member_id=item.member_id,
                provider_id=item.provider_id,
                model_id=item.model_id,
                route_id=item.route_id,
                virtual_model_id=item.virtual_model_id,
                upstream_model=item.upstream_model,
                upstream_endpoint=item.upstream_endpoint,
                status_code=item.status_code,
                latency_ms=item.latency_ms,
                ttft_ms=item.ttft_ms,
                prompt_tokens=item.prompt_tokens,
                completion_tokens=item.completion_tokens,
                total_tokens=item.total_tokens,
                is_cached=item.is_cached,
                error_type=item.error_type,
                error_message=item.error_message,
                client_ip=item.client_ip,
                created_at=occurred_at,
            )
        )
        self.session.add(
            UsageRecord(
                organization_id=item.organization_id,
                api_key_id=item.api_key_id,
                member_id=item.member_id,
                provider_id=item.provider_id,
                model_id=item.model_id,
                route_id=item.route_id,
                request_count=1,
                prompt_tokens=item.prompt_tokens,
                completion_tokens=item.completion_tokens,
                total_tokens=item.total_tokens,
                cached_tokens=item.total_tokens if item.is_cached else 0,
                billed_amount=amount,
                currency=currency,
                stat_date=occurred_at.date(),
                stat_hour=occurred_at.hour,
                created_at=occurred_at,
            )
        )
        if amount > 0:
            self.session.add(
                CostRecord(
                    organization_id=item.organization_id,
                    cost_type="token",
                    model_id=item.model_id,
                    quantity=item.total_tokens,
                    unit="token",
                    unit_price=round(
                        (input_price * item.prompt_tokens + output_price * item.completion_tokens)
                        / item.total_tokens
                        if item.total_tokens
                        else 0.0,
                        8,
                    ),
                    amount=amount,
                    currency=currency,
                    stat_date=occurred_at.date(),
                    billing_status="unbilled",
                )
            )

        await self._apply_quota(item, amount)
        await self._touch_api_key(item, occurred_at)
        await self.session.flush()

    async def _apply_quota(self, item: UsageItem, amount: float) -> None:
        """按归属对象扣减算力额度。"""
        if not item.organization_id:
            return
        conditions = []
        if item.organization_id:
            conditions.append(
                (Quota.target_type == "organization") & (Quota.target_id == item.organization_id)
            )
        if item.member_id:
            conditions.append((Quota.target_type == "member") & (Quota.target_id == item.member_id))
        if item.api_key_id:
            conditions.append(
                (Quota.target_type == "api_key") & (Quota.target_id == item.api_key_id)
            )
        if not conditions:
            return

        stmt = select(Quota).where(
            Quota.organization_id == item.organization_id,
            Quota.status == "active",
            Quota.is_deleted.is_(False),
            or_(*conditions),
        )

        now = datetime.now(UTC)
        for quota in (await self.session.execute(stmt)).scalars().all():
            reset_at = as_utc(quota.reset_at)
            if reset_at and reset_at <= now:
                quota.used_value = 0.0
                quota.reset_at = self._next_reset(quota.reset_cycle, now)
            if quota.quota_type == "tokens":
                quota.used_value += item.total_tokens
            elif quota.quota_type == "requests":
                quota.used_value += 1
            elif quota.quota_type == "amount":
                quota.used_value += amount

    @staticmethod
    def _next_reset(cycle: str, now: datetime):
        from datetime import timedelta

        if cycle == "daily":
            return now + timedelta(days=1)
        if cycle == "monthly":
            return now + timedelta(days=30)
        return None

    async def _touch_api_key(self, item: UsageItem, occurred_at: datetime) -> None:
        if not item.api_key_id:
            return
        api_key = await self.session.get(ApiKey, item.api_key_id)
        if api_key is None:
            return
        api_key.last_used_at = occurred_at
        if item.client_ip:
            api_key.last_used_ip = item.client_ip
