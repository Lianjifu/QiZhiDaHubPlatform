from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_permission
from app.core.pagination import PageParams, page_params
from app.core.responses import ApiResponse, PageData, ok
from app.db.session import get_db
from app.schemas.overview import (
    AlertAckRequest,
    AlertRead,
    AlertSilenceRequest,
    DashboardSummary,
    TrendPoint,
    TrendResponse,
)
from app.services.overview import OverviewService

router = APIRouter(prefix="/overview", tags=["概览"])

AlertPage = PageData[AlertRead]


def _service(session: AsyncSession, user: CurrentUser) -> OverviewService:
    return OverviewService(session, user.organization_id)


@router.get("/dashboard", response_model=ApiResponse[DashboardSummary], summary="运营数据总览")
async def dashboard(
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("overview:read")),
):
    return ok(DashboardSummary(**await _service(session, user).dashboard()))


@router.get("/trend", response_model=ApiResponse[TrendResponse], summary="运营趋势")
async def trend(
    metric: str = Query("calls", description="指标：calls / tokens"),
    days: int = Query(7, ge=1, le=90),
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("overview:read")),
):
    series = await _service(session, user).trend(metric, days)
    return ok(
        TrendResponse(
            metric=metric,
            days=days,
            series=[TrendPoint(**point) for point in series],
        )
    )


@router.get("/alerts", response_model=ApiResponse[AlertPage], summary="告警列表")
async def list_alerts(
    params: PageParams = Depends(page_params),
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("overview:read")),
):
    service = _service(session, user)
    items, total = await service.alerts.list(params)
    return ok(
        AlertPage(
            items=[AlertRead.model_validate(item) for item in items],
            total=total,
            page=params.page,
            page_size=params.page_size,
        )
    )


@router.post("/alerts/{alert_id}/ack", response_model=ApiResponse[AlertRead], summary="确认告警")
async def ack_alert(
    alert_id: str,
    payload: AlertAckRequest,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("overview:alert:ack")),
):
    service = _service(session, user)
    alert = await service.alerts.ack(alert_id, user.member_id)
    return ok(AlertRead.model_validate(alert))


@router.post(
    "/alerts/{alert_id}/silence", response_model=ApiResponse[AlertRead], summary="静默告警"
)
async def silence_alert(
    alert_id: str,
    payload: AlertSilenceRequest,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("overview:alert:ack")),
):
    service = _service(session, user)
    alert = await service.alerts.silence(alert_id, payload.minutes)
    return ok(AlertRead.model_validate(alert))
