from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_permission
from app.api.v1.crud import CrudSpec, build_crud_router
from app.core.pagination import PageParams, page_params
from app.core.responses import ApiResponse, PageData, ok
from app.db.session import get_db
from app.schemas.support import (
    AnnouncementCreate,
    AnnouncementRead,
    AnnouncementUpdate,
    NotificationRead,
    TicketAssign,
    TicketCreate,
    TicketRead,
    TicketResolve,
    TicketUpdate,
)
from app.services.notification import NotificationService
from app.services.support import AnnouncementService, TicketService

TAG = "运营支持"

announcements_router = build_crud_router(
    CrudSpec(
        prefix="/announcements",
        tag=TAG,
        service=AnnouncementService,
        read_schema=AnnouncementRead,
        create_schema=AnnouncementCreate,
        update_schema=AnnouncementUpdate,
        read_permission="support:announcement:read",
        write_permission="support:announcement:write",
        summary="公告",
    )
)


@announcements_router.post(
    "/{announcement_id}/publish", response_model=ApiResponse[AnnouncementRead], summary="发布公告"
)
async def publish_announcement(
    announcement_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("support:announcement:write")),
):
    service = AnnouncementService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.publish(announcement_id, user.member_id)
    return ok(AnnouncementRead.model_validate(entity))


tickets_router = build_crud_router(
    CrudSpec(
        prefix="/tickets",
        tag=TAG,
        service=TicketService,
        read_schema=TicketRead,
        create_schema=TicketCreate,
        update_schema=TicketUpdate,
        read_permission="support:ticket:read",
        write_permission="support:ticket:write",
        summary="工单",
    )
)


@tickets_router.post(
    "/{ticket_id}/assign", response_model=ApiResponse[TicketRead], summary="分派工单"
)
async def assign_ticket(
    ticket_id: str,
    payload: TicketAssign,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("support:ticket:write")),
):
    service = TicketService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.assign(ticket_id, payload.assignee_id)
    return ok(TicketRead.model_validate(entity))


@tickets_router.post(
    "/{ticket_id}/resolve", response_model=ApiResponse[TicketRead], summary="解决工单"
)
async def resolve_ticket(
    ticket_id: str,
    payload: TicketResolve,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("support:ticket:write")),
):
    service = TicketService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.resolve(ticket_id, payload.resolution)
    return ok(TicketRead.model_validate(entity))


notifications_router = APIRouter(prefix="/notifications", tags=[TAG])


@notifications_router.get(
    "", response_model=ApiResponse[PageData[NotificationRead]], summary="我的站内通知"
)
async def list_notifications(
    params: PageParams = Depends(page_params),
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("support:notification:read")),
):
    service = NotificationService(session, user.organization_id)
    items, total = await service.list_for_member(user.member_id, params)
    return ok(
        PageData[NotificationRead](
            items=[NotificationRead.model_validate(item) for item in items],
            total=total,
            page=params.page,
            page_size=params.page_size,
        )
    )


@notifications_router.get("/unread-count", response_model=ApiResponse[dict], summary="未读通知数")
async def unread_count(
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("support:notification:read")),
):
    service = NotificationService(session, user.organization_id)
    return ok({"count": await service.unread_count(user.member_id)})


@notifications_router.post(
    "/{notification_id}/read", response_model=ApiResponse[NotificationRead], summary="标记已读"
)
async def read_notification(
    notification_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("support:notification:read")),
):
    service = NotificationService(session, user.organization_id)
    entity = await service.mark_read(notification_id, user.member_id)
    return ok(NotificationRead.model_validate(entity))


@notifications_router.post("/read-all", response_model=ApiResponse[dict], summary="全部标记已读")
async def read_all_notifications(
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("support:notification:read")),
):
    service = NotificationService(session, user.organization_id)
    return ok({"count": await service.mark_all_read(user.member_id)})


router = APIRouter(prefix="/support", tags=[TAG])
router.include_router(announcements_router)
router.include_router(tickets_router)
router.include_router(notifications_router)
