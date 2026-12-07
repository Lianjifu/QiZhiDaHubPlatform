from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_permission
from app.core.pagination import PageParams, page_params
from app.core.responses import ApiResponse, PageData, ok
from app.db.session import get_db
from app.schemas.audit import (
    AuditLogRead,
    ChangeRequestCreate,
    ChangeRequestDecision,
    ChangeRequestRead,
    ChangeRequestUpdate,
)
from app.services.audit import AuditLogService, ChangeRequestService

router = APIRouter(prefix="/audit", tags=["变更与审计"])


@router.get("/logs", response_model=ApiResponse[PageData[AuditLogRead]], summary="审计日志")
async def list_audit_logs(
    params: PageParams = Depends(page_params),
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("audit:log:read")),
):
    service = AuditLogService(session, user.organization_id, cross_tenant=user.is_super_admin)
    items, total = await service.list(params)
    return ok(
        PageData[AuditLogRead](
            items=[AuditLogRead.model_validate(item) for item in items],
            total=total,
            page=params.page,
            page_size=params.page_size,
        )
    )


@router.get(
    "/change-requests",
    response_model=ApiResponse[PageData[ChangeRequestRead]],
    summary="变更申请列表",
)
async def list_change_requests(
    params: PageParams = Depends(page_params),
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("audit:change:read")),
):
    service = ChangeRequestService(session, user.organization_id, cross_tenant=user.is_super_admin)
    items, total = await service.list(params)
    return ok(
        PageData[ChangeRequestRead](
            items=[ChangeRequestRead.model_validate(item) for item in items],
            total=total,
            page=params.page,
            page_size=params.page_size,
        )
    )


@router.get(
    "/change-requests/{change_id}",
    response_model=ApiResponse[ChangeRequestRead],
    summary="变更申请详情",
)
async def get_change_request(
    change_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("audit:change:read")),
):
    service = ChangeRequestService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.get(change_id)
    return ok(ChangeRequestRead.model_validate(entity))


@router.post(
    "/change-requests",
    response_model=ApiResponse[ChangeRequestRead],
    status_code=status.HTTP_201_CREATED,
    summary="发起变更申请",
)
async def submit_change_request(
    payload: ChangeRequestCreate,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("audit:change:write")),
):
    service = ChangeRequestService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.submit(payload.model_dump(exclude_unset=True), user.member_id)
    return ok(ChangeRequestRead.model_validate(entity))


@router.put(
    "/change-requests/{change_id}",
    response_model=ApiResponse[ChangeRequestRead],
    summary="更新变更申请",
)
async def update_change_request(
    change_id: str,
    payload: ChangeRequestUpdate,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("audit:change:write")),
):
    service = ChangeRequestService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.update(change_id, **payload.model_dump(exclude_unset=True))
    return ok(ChangeRequestRead.model_validate(entity))


@router.post(
    "/change-requests/{change_id}/approve",
    response_model=ApiResponse[ChangeRequestRead],
    summary="审批通过变更申请",
)
async def approve_change_request(
    change_id: str,
    payload: ChangeRequestDecision,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("audit:change:approve")),
):
    service = ChangeRequestService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.approve(change_id, user.member_id, payload.comment)
    return ok(ChangeRequestRead.model_validate(entity))


@router.post(
    "/change-requests/{change_id}/reject",
    response_model=ApiResponse[ChangeRequestRead],
    summary="驳回变更申请",
)
async def reject_change_request(
    change_id: str,
    payload: ChangeRequestDecision,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("audit:change:approve")),
):
    service = ChangeRequestService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.reject(change_id, user.member_id, payload.comment)
    return ok(ChangeRequestRead.model_validate(entity))


@router.post(
    "/change-requests/{change_id}/apply",
    response_model=ApiResponse[ChangeRequestRead],
    summary="执行变更申请",
)
async def apply_change_request(
    change_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("audit:change:apply")),
):
    service = ChangeRequestService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.apply(change_id)
    return ok(ChangeRequestRead.model_validate(entity))


@router.post(
    "/change-requests/{change_id}/revert",
    response_model=ApiResponse[ChangeRequestRead],
    summary="回滚已执行的变更",
)
async def revert_change_request(
    change_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("audit:change:apply")),
):
    service = ChangeRequestService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.revert(change_id)
    return ok(ChangeRequestRead.model_validate(entity))
