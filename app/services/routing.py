from app.core.exceptions import ConflictError
from app.models.routing import FallbackPolicy, GrayRelease, Route
from app.services.base import CrudService, transaction


class RouteService(CrudService[Route]):
    """路由规则。"""

    model = Route
    search_fields = ("name", "code")
    not_found_message = "路由规则不存在"

    async def create_entity(self, data: dict) -> Route:
        if await self.repo.exists(code=data["code"]):
            raise ConflictError("路由编码已存在")
        async with transaction(self.session):
            return await self.repo.create(**data)


class FallbackPolicyService(CrudService[FallbackPolicy]):
    """重试降级与熔断策略。"""

    model = FallbackPolicy
    search_fields = ("name", "code")
    not_found_message = "降级策略不存在"

    async def create_entity(self, data: dict) -> FallbackPolicy:
        if await self.repo.exists(code=data["code"]):
            raise ConflictError("策略编码已存在")
        async with transaction(self.session):
            return await self.repo.create(**data)


class GrayReleaseService(CrudService[GrayRelease]):
    """灰度发布。"""

    model = GrayRelease
    search_fields = ("name",)
    not_found_message = "灰度发布不存在"

    async def change_status(self, entity_id: str, status: str) -> GrayRelease:
        release = await self.get(entity_id)
        release.status = status
        await self.session.commit()
        return release
