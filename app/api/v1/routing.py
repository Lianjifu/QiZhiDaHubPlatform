from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_permission
from app.api.v1.crud import CrudSpec, build_crud_router
from app.core.responses import ApiResponse, ok
from app.db.session import get_db
from app.schemas.routing import (
    FallbackPolicyCreate,
    FallbackPolicyRead,
    FallbackPolicyUpdate,
    GrayReleaseCreate,
    GrayReleaseRead,
    GrayReleaseStatusUpdate,
    GrayReleaseUpdate,
    RouteCreate,
    RouteRead,
    RouteUpdate,
)
from app.services.routing import FallbackPolicyService, GrayReleaseService, RouteService

TAG = "路由策略"

routes_router = build_crud_router(
    CrudSpec(
        prefix="/routes",
        tag=TAG,
        service=RouteService,
        read_schema=RouteRead,
        create_schema=RouteCreate,
        update_schema=RouteUpdate,
        read_permission="routing:route:read",
        write_permission="routing:route:write",
        summary="路由规则",
        change_type="route",
    )
)

fallback_router = build_crud_router(
    CrudSpec(
        prefix="/fallback-policies",
        tag=TAG,
        service=FallbackPolicyService,
        read_schema=FallbackPolicyRead,
        create_schema=FallbackPolicyCreate,
        update_schema=FallbackPolicyUpdate,
        read_permission="routing:fallback:read",
        write_permission="routing:fallback:write",
        summary="重试降级与熔断策略",
    )
)

gray_router = build_crud_router(
    CrudSpec(
        prefix="/gray-releases",
        tag=TAG,
        service=GrayReleaseService,
        read_schema=GrayReleaseRead,
        create_schema=GrayReleaseCreate,
        update_schema=GrayReleaseUpdate,
        read_permission="routing:gray:read",
        write_permission="routing:gray:write",
        summary="灰度发布",
    )
)


@gray_router.post(
    "/{release_id}/status", response_model=ApiResponse[GrayReleaseRead], summary="变更灰度状态"
)
async def change_gray_status(
    release_id: str,
    payload: GrayReleaseStatusUpdate,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("routing:gray:write")),
):
    service = GrayReleaseService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.change_status(release_id, payload.status)
    return ok(GrayReleaseRead.model_validate(entity))


router = APIRouter(prefix="/routing", tags=[TAG])
router.include_router(routes_router)
router.include_router(fallback_router)
router.include_router(gray_router)
