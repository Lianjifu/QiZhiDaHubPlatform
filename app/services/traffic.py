from app.models.traffic import CachePolicy, GatewayInstance, Quota, RateLimitRule
from app.services.base import CrudService


class RateLimitRuleService(CrudService[RateLimitRule]):
    """限流规则。"""

    model = RateLimitRule
    search_fields = ("name",)
    not_found_message = "限流规则不存在"


class QuotaService(CrudService[Quota]):
    """算力额度。"""

    model = Quota
    search_fields = ()
    not_found_message = "算力额度不存在"

    async def usage_ratio(self, entity_id: str) -> dict[str, object]:
        quota = await self.get(entity_id)
        limit = quota.limit_value
        ratio = 0.0 if limit <= 0 else min(quota.used_value / limit, 1.0)
        return {
            "quota_id": quota.id,
            "limit_value": limit,
            "used_value": quota.used_value,
            "usage_ratio": round(ratio, 4),
            "reset_at": quota.reset_at,
        }


class CachePolicyService(CrudService[CachePolicy]):
    """缓存策略。"""

    model = CachePolicy
    search_fields = ("name",)
    not_found_message = "缓存策略不存在"


class GatewayInstanceService(CrudService[GatewayInstance]):
    """网关实例。"""

    model = GatewayInstance
    search_fields = ("name", "instance_id")
    not_found_message = "网关实例不存在"
    force_cross_tenant = True
