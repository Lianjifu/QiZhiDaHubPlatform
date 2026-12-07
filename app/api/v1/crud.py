"""标准 CRUD 路由生成器。

十个业务域里有二十多个标准资源实体，其 CRUD 形态完全一致（列表 / 详情 /
创建 / 更新 / 删除），差异只在资源路径、权限点与 Schema。使用生成器收敛
这些重复样板，域特有操作仍由各域路由文件单独实现。
"""

from dataclasses import dataclass
from typing import TypeVar

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_permission
from app.core.config import settings
from app.core.exceptions import BusinessError
from app.core.pagination import PageParams, page_params
from app.core.responses import ApiResponse, PageData, ok
from app.db.session import get_db
from app.schemas.common import ORMBase
from app.services.base import CrudService

ReadT = TypeVar("ReadT", bound=ORMBase)
CreateT = TypeVar("CreateT", bound=BaseModel)
UpdateT = TypeVar("UpdateT", bound=BaseModel)


@dataclass
class CrudSpec:
    """一个标准 CRUD 资源的声明。"""

    prefix: str
    tag: str
    service: type[CrudService]
    read_schema: type[ReadT]
    create_schema: type[CreateT] | None = None
    update_schema: type[UpdateT] | None = None
    read_permission: str = ""
    write_permission: str = ""
    summary: str = ""
    change_type: str | None = None
    """变更申请使用的资源类型。设置后，该资源在 `CHANGE_APPROVAL_RESOURCES`
    名单内时，修改只能通过变更审批流程执行。"""
    govern_delete: bool = True
    """删除是否也受变更管控。

    对凭据类资源应设为 False：吊销泄露的密钥是应急止血动作，
    不能被审批流程挡住。
    """


def assert_not_under_change_control(spec: CrudSpec, action: str = "update") -> None:
    """变更管控关卡。`action` 为 `update` 或 `delete`。"""
    if not spec.change_type or spec.change_type not in settings.change_approval_resources:
        return
    if action == "delete" and not spec.govern_delete:
        return
    verb = "修改" if action == "update" else "删除"
    raise BusinessError(f"{spec.summary}受变更管控，{verb}请通过「变更申请 → 审批 → 执行」流程完成")


def _service_for(spec: CrudSpec, session: AsyncSession, user: CurrentUser) -> CrudService:
    return spec.service(
        session,
        user.organization_id,
        cross_tenant=user.is_super_admin,
    )


def build_crud_router(spec: CrudSpec) -> APIRouter:
    router = APIRouter(prefix=spec.prefix, tags=[spec.tag])
    read_guard = require_permission(spec.read_permission)
    write_guard = require_permission(spec.write_permission) if spec.write_permission else read_guard

    # 泛型参数化类只构造一次，保证响应模型与响应体中的类型完全一致
    PageModel = PageData[spec.read_schema]
    ListResponse = ApiResponse[PageModel]
    ItemResponse = ApiResponse[spec.read_schema]

    @router.get("", response_model=ListResponse, summary=f"列出{spec.summary}")
    async def list_items(
        params: PageParams = Depends(page_params),
        session: AsyncSession = Depends(get_db),
        user: CurrentUser = Depends(read_guard),
    ):
        service = _service_for(spec, session, user)
        items, total = await service.list(params)
        return ok(
            PageModel(
                items=[spec.read_schema.model_validate(item) for item in items],
                total=total,
                page=params.page,
                page_size=params.page_size,
            )
        )

    @router.get("/{item_id}", response_model=ItemResponse, summary=f"获取{spec.summary}详情")
    async def get_item(
        item_id: str,
        session: AsyncSession = Depends(get_db),
        user: CurrentUser = Depends(read_guard),
    ):
        service = _service_for(spec, session, user)
        entity = await service.get(item_id)
        return ok(spec.read_schema.model_validate(entity))

    if spec.create_schema is not None:

        @router.post(
            "",
            response_model=ItemResponse,
            status_code=status.HTTP_201_CREATED,
            summary=f"创建{spec.summary}",
        )
        async def create_item(
            payload: spec.create_schema,
            session: AsyncSession = Depends(get_db),
            user: CurrentUser = Depends(write_guard),
        ):
            service = _service_for(spec, session, user)
            data = payload.model_dump(exclude_unset=True)
            entity = await service.create(**data)
            return ok(spec.read_schema.model_validate(entity))

    if spec.update_schema is not None:

        @router.put("/{item_id}", response_model=ItemResponse, summary=f"更新{spec.summary}")
        async def update_item(
            item_id: str,
            payload: spec.update_schema,
            session: AsyncSession = Depends(get_db),
            user: CurrentUser = Depends(write_guard),
        ):
            assert_not_under_change_control(spec, "update")
            service = _service_for(spec, session, user)
            data = payload.model_dump(exclude_unset=True)
            entity = await service.update(item_id, **data)
            return ok(spec.read_schema.model_validate(entity))

    @router.delete("/{item_id}", response_model=ApiResponse[dict], summary=f"删除{spec.summary}")
    async def delete_item(
        item_id: str,
        session: AsyncSession = Depends(get_db),
        user: CurrentUser = Depends(write_guard),
    ):
        assert_not_under_change_control(spec, "delete")
        service = _service_for(spec, session, user)
        await service.delete(item_id)
        return ok({"id": item_id})

    return router
