from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_permission
from app.api.v1.crud import CrudSpec, build_crud_router
from app.core.responses import ApiResponse, ok
from app.db.session import get_db
from app.schemas.support import (
    AnnouncementCreate,
    AnnouncementRead,
    AnnouncementUpdate,
    TicketAssign,
    TicketCreate,
    TicketRead,
    TicketResolve,
    TicketUpdate,
)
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


router = APIRouter(prefix="/support", tags=[TAG])
router.include_router(announcements_router)
router.include_router(tickets_router)
