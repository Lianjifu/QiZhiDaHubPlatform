from fastapi import Query
from pydantic import BaseModel

from app.core.exceptions import ValidationError


class PageParams(BaseModel):
    page: int = 1
    page_size: int = 20
    keyword: str | None = None
    sort: str | None = None

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


def page_params(
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(20, ge=1, le=200, description="每页条数，最大 200"),
    keyword: str | None = Query(None, description="关键字"),
    sort: str | None = Query(None, description="排序，格式 字段:asc|desc"),
) -> PageParams:
    return PageParams(page=page, page_size=page_size, keyword=keyword, sort=sort)


def parse_sort(sort: str | None, default: str = "created_at") -> tuple[str, bool]:
    """解析 `字段:asc|desc`，返回 (字段名, 是否倒序)。"""
    if not sort:
        return default, True
    field, _, direction = sort.partition(":")
    if not field:
        return default, True
    direction = direction.lower()
    if direction not in ("", "asc", "desc"):
        raise ValidationError("排序格式应为 字段:asc|desc")
    return field, direction != "asc"
