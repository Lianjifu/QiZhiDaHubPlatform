from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_permission
from app.core.pagination import PageParams, page_params
from app.core.responses import ApiResponse, PageData, ok
from app.db.session import get_db
from app.schemas.observability import (
    CallsMetric,
    CostMetric,
    CostRecordRead,
    LatencyMetric,
    RequestLogRead,
    SuccessRateMetric,
    UsageRecordRead,
)
from app.services.observability import (
    CostRecordService,
    ObservabilityService,
    RequestLogService,
    UsageRecordService,
)

router = APIRouter(prefix="/observability", tags=["观测与成本"])


def _obs(session: AsyncSession, user: CurrentUser) -> ObservabilityService:
    return ObservabilityService(session, user.organization_id)


@router.get(
    "/request-logs", response_model=ApiResponse[PageData[RequestLogRead]], summary="调用明细"
)
async def list_request_logs(
    params: PageParams = Depends(page_params),
    model_id: str | None = Query(None),
    provider_id: str | None = Query(None),
    member_id: str | None = Query(None),
    status_code: int | None = Query(None),
    since: datetime | None = Query(None),
    until: datetime | None = Query(None),
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("observability:logs:read")),
):
    service = RequestLogService(session, user.organization_id, cross_tenant=user.is_super_admin)
    items, total = await service.list_filtered(
        params,
        model_id=model_id,
        provider_id=provider_id,
        member_id=member_id,
        status_code=status_code,
        since=since,
        until=until,
    )
    return ok(
        PageData[RequestLogRead](
            items=[RequestLogRead.model_validate(item) for item in items],
            total=total,
            page=params.page,
            page_size=params.page_size,
        )
    )


@router.get(
    "/usage-records", response_model=ApiResponse[PageData[UsageRecordRead]], summary="用量记录"
)
async def list_usage_records(
    params: PageParams = Depends(page_params),
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("observability:usage:read")),
):
    service = UsageRecordService(session, user.organization_id, cross_tenant=user.is_super_admin)
    items, total = await service.list(params)
    return ok(
        PageData[UsageRecordRead](
            items=[UsageRecordRead.model_validate(item) for item in items],
            total=total,
            page=params.page,
            page_size=params.page_size,
        )
    )


@router.get(
    "/cost-records", response_model=ApiResponse[PageData[CostRecordRead]], summary="成本记录"
)
async def list_cost_records(
    params: PageParams = Depends(page_params),
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("observability:cost:read")),
):
    service = CostRecordService(session, user.organization_id, cross_tenant=user.is_super_admin)
    items, total = await service.list(params)
    return ok(
        PageData[CostRecordRead](
            items=[CostRecordRead.model_validate(item) for item in items],
            total=total,
            page=params.page,
            page_size=params.page_size,
        )
    )


@router.get("/metrics/calls", response_model=ApiResponse[CallsMetric], summary="调用量指标")
async def metrics_calls(
    days: int = Query(1, ge=1, le=90),
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("observability:metrics:read")),
):
    since = datetime.now(UTC) - timedelta(days=days - 1)
    return ok(CallsMetric(**await _obs(session, user).calls(since)))


@router.get("/metrics/latency", response_model=ApiResponse[LatencyMetric], summary="延迟指标")
async def metrics_latency(
    days: int = Query(1, ge=1, le=90),
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("observability:metrics:read")),
):
    since = datetime.now(UTC) - timedelta(days=days - 1)
    return ok(LatencyMetric(**await _obs(session, user).latency(since)))


@router.get(
    "/metrics/success-rate", response_model=ApiResponse[SuccessRateMetric], summary="成功率指标"
)
async def metrics_success_rate(
    days: int = Query(1, ge=1, le=90),
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("observability:metrics:read")),
):
    since = datetime.now(UTC) - timedelta(days=days - 1)
    return ok(SuccessRateMetric(**await _obs(session, user).success_rate(since)))


@router.get("/metrics/cost", response_model=ApiResponse[CostMetric], summary="成本指标")
async def metrics_cost(
    days: int = Query(1, ge=1, le=90),
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("observability:cost:read")),
):
    since = datetime.now(UTC) - timedelta(days=days - 1)
    return ok(CostMetric(**await _obs(session, user).cost(since)))
