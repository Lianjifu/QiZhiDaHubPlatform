from contextlib import asynccontextmanager
from typing import Any, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.core.pagination import PageParams
from app.db.base import Base
from app.repositories.base import BaseRepository

ModelT = TypeVar("ModelT", bound=Base)


@asynccontextmanager
async def transaction(session: AsyncSession):
    """事务边界。service 层在此提交，异常时回滚。"""
    try:
        yield
        await session.commit()
    except Exception:
        await session.rollback()
        raise


class CrudService[ModelT: Base]:
    """标准 CRUD 业务服务。

    事务边界、租户过滤、404 处理收敛在此，域服务只写业务规则。
    """

    model: type[ModelT]
    search_fields: tuple[str, ...] = ()
    default_order: str = "created_at"
    not_found_message: str = "资源不存在"
    repo_class: type[BaseRepository] = BaseRepository
    force_cross_tenant: bool = False

    def __init__(
        self,
        session: AsyncSession,
        organization_id: str | None = None,
        *,
        cross_tenant: bool = False,
    ) -> None:
        self.session = session
        self.organization_id = organization_id
        self.cross_tenant = cross_tenant or self.force_cross_tenant
        self.repo = self.repo_class(
            session,
            organization_id,
            cross_tenant=self.cross_tenant,
            model=self.model,
            search_fields=self.search_fields,
            default_order=self.default_order,
        )

    async def list(self, params: PageParams) -> tuple[list[ModelT], int]:
        return await self.repo.list(params)

    async def get(self, entity_id: str) -> ModelT:
        entity = await self.repo.get(entity_id)
        if entity is None:
            raise NotFoundError(self.not_found_message)
        return entity

    async def create(self, **data: Any) -> ModelT:
        return await self.create_entity(data)

    async def create_entity(self, data: dict[str, Any]) -> ModelT:
        """创建实体。域服务覆盖此方法以加入业务规则（唯一性、加密、默认值）。"""
        async with transaction(self.session):
            return await self.repo.create(**data)

    async def update(self, entity_id: str, **data: Any) -> ModelT:
        entity = await self.get(entity_id)
        return await self.update_entity(entity, data)

    async def update_entity(self, entity: ModelT, data: dict[str, Any]) -> ModelT:
        async with transaction(self.session):
            return await self.repo.update(entity, **data)

    async def delete(self, entity_id: str) -> None:
        entity = await self.get(entity_id)
        async with transaction(self.session):
            await self.repo.delete(entity)
