from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_permission
from app.api.v1.crud import CrudSpec, build_crud_router
from app.core.responses import ApiResponse, ok
from app.db.session import get_db
from app.schemas.traffic import (
    CachePolicyCreate,
    CachePolicyRead,
    CachePolicyUpdate,
    GatewayInstanceCreate,
    GatewayInstanceRead,
    GatewayInstanceUpdate,
    QuotaCreate,
    QuotaRead,
    QuotaUpdate,
    QuotaUsageRead,
    RateLimitRuleCreate,
    RateLimitRuleRead,
    RateLimitRuleUpdate,
)
from app.services.traffic import (
    CachePolicyService,
    GatewayInstanceService,
    QuotaService,
    RateLimitRuleService,
)

TAG = "流量管控"

ratelimit_router = build_crud_router(
    CrudSpec(
        prefix="/rate-limit-rules",
        tag=TAG,
        service=RateLimitRuleService,
        read_schema=RateLimitRuleRead,
        create_schema=RateLimitRuleCreate,
        update_schema=RateLimitRuleUpdate,
        read_permission="traffic:ratelimit:read",
        write_permission="traffic:ratelimit:write",
        summary="限流规则",
    )
)

quotas_router = build_crud_router(
    CrudSpec(
        prefix="/quotas",
        tag=TAG,
        service=QuotaService,
        read_schema=QuotaRead,
        create_schema=QuotaCreate,
        update_schema=QuotaUpdate,
        read_permission="traffic:quota:read",
        write_permission="traffic:quota:write",
        summary="算力额度",
        change_type="quota",
    )
)


@quotas_router.get(
    "/{quota_id}/usage", response_model=ApiResponse[QuotaUsageRead], summary="查看额度使用情况"
)
async def quota_usage(
    quota_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("traffic:quota:read")),
):
    service = QuotaService(session, user.organization_id, cross_tenant=user.is_super_admin)
    return ok(QuotaUsageRead(**await service.usage_ratio(quota_id)))


cache_router = build_crud_router(
    CrudSpec(
        prefix="/cache-policies",
        tag=TAG,
        service=CachePolicyService,
        read_schema=CachePolicyRead,
        create_schema=CachePolicyCreate,
        update_schema=CachePolicyUpdate,
        read_permission="traffic:cache:read",
        write_permission="traffic:cache:write",
        summary="缓存策略",
    )
)

instances_router = build_crud_router(
    CrudSpec(
        prefix="/gateway-instances",
        tag=TAG,
        service=GatewayInstanceService,
        read_schema=GatewayInstanceRead,
        create_schema=GatewayInstanceCreate,
        update_schema=GatewayInstanceUpdate,
        read_permission="traffic:instance:read",
        write_permission="traffic:instance:read",
        summary="网关实例",
    )
)


router = APIRouter(prefix="/traffic", tags=[TAG])
router.include_router(ratelimit_router)
router.include_router(quotas_router)
router.include_router(cache_router)
router.include_router(instances_router)
