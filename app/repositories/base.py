from typing import Any, TypeVar

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ValidationError
from app.core.pagination import PageParams, parse_sort
from app.db.base import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository[ModelT: Base]:
    """泛型仓储。

    租户隔离由本层强制注入：除显式 `cross_tenant=True`（平台超管）外，
    所有查询都追加 `organization_id` 条件。
    """

    model: type[ModelT]
    search_fields: tuple[str, ...] = ()
    default_order: str = "created_at"

    def __init__(
        self,
        session: AsyncSession,
        organization_id: str | None = None,
        *,
        cross_tenant: bool = False,
        model: type[ModelT] | None = None,
        search_fields: tuple[str, ...] | None = None,
        default_order: str | None = None,
    ) -> None:
        self.session = session
        self.organization_id = organization_id
        self.cross_tenant = cross_tenant
        if model is not None:
            self.model = model
        if search_fields is not None:
            self.search_fields = search_fields
        if default_order is not None:
            self.default_order = default_order

    # ------------------------------------------------------------ 作用域
    @property
    def _is_tenant_scoped(self) -> bool:
        return "organization_id" in self.model.__table__.c

    def scope(self, stmt: Select) -> Select:
        stmt = self._not_deleted(stmt)
        if self.cross_tenant or not self._is_tenant_scoped:
            return stmt
        return stmt.where(self.model.organization_id == self.organization_id)

    def _not_deleted(self, stmt: Select) -> Select:
        if "is_deleted" in self.model.__table__.c:
            return stmt.where(self.model.is_deleted.is_(False))
        return stmt

    def _apply_keyword(self, stmt: Select, keyword: str | None) -> Select:
        if not keyword or not self.search_fields:
            return stmt
        clauses = [self.model.__table__.c[f].ilike(f"%{keyword}%") for f in self.search_fields]
        return stmt.where(or_(*clauses))

    def _sort_column(self, field: str):
        """解析排序字段。

        只认模型上真实存在的列：字段名来自用户输入，直接 `getattr` 会取到
        `registry`、`__table__` 这类非列属性，排序时抛未捕获异常变成 500。
        """
        column = self.model.__table__.c.get(field)
        if column is None:
            raise ValidationError(f"不支持的排序字段：{field}")
        return column

    # ------------------------------------------------------------ 读
    async def list(self, params: PageParams) -> tuple[list[ModelT], int]:
        stmt = select(self.model)
        stmt = self.scope(stmt)
        stmt = self._apply_keyword(stmt, params.keyword)

        field, descending = parse_sort(params.sort, self.default_order)
        order_column = self._sort_column(field)
        stmt = stmt.order_by(order_column.desc() if descending else order_column.asc())

        count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
        total = (await self.session.execute(count_stmt)).scalar_one()

        stmt = stmt.limit(params.page_size).offset(params.offset)
        rows = (await self.session.execute(stmt)).scalars().all()
        return list(rows), int(total)

    async def get(self, entity_id: str) -> ModelT | None:
        stmt = self.scope(select(self.model)).where(self.model.id == entity_id)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def exists(self, **filters: Any) -> bool:
        stmt = self.scope(select(self.model))
        for key, value in filters.items():
            stmt = stmt.where(getattr(self.model, key) == value)
        result = await self.session.execute(stmt.limit(1))
        return result.scalar_one_or_none() is not None

    # ------------------------------------------------------------ 写
    async def create(self, **data: Any) -> ModelT:
        # 新建数据始终归属操作者所在组织；跨租户只影响读取范围
        if (
            self._is_tenant_scoped
            and self.organization_id is not None
            and data.get("organization_id") is None
        ):
            data["organization_id"] = self.organization_id
        entity = self.model(**data)
        self.session.add(entity)
        await self.session.flush()
        return entity

    async def update(self, entity: ModelT, **data: Any) -> ModelT:
        for key, value in data.items():
            if value is not None and hasattr(entity, key):
                setattr(entity, key, value)
        await self.session.flush()
        return entity

    async def delete(self, entity: ModelT) -> None:
        """软删。保留数据以支撑审计溯源。"""
        entity.is_deleted = True
        await self.session.flush()


class PublicScopedRepository(BaseRepository[ModelT]):
    """包含平台公共数据行的仓储。

    用于模型厂商、模型目录这类「平台公共 + 租户自有」并存的数据：
    `organization_id IS NULL` 的行对所有租户可见。
    """

    def scope(self, stmt: Select) -> Select:
        stmt = self._not_deleted(stmt)
        if self.cross_tenant or not self._is_tenant_scoped:
            return stmt
        return stmt.where(
            or_(
                self.model.organization_id == self.organization_id,
                self.model.organization_id.is_(None),
            )
        )
