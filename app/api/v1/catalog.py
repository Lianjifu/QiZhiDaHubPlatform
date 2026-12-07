from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_permission
from app.api.v1.crud import CrudSpec, build_crud_router
from app.core.responses import ApiResponse, ok
from app.db.session import get_db
from app.schemas.catalog import (
    ModelCreate,
    ModelRead,
    ModelUpdate,
    ProviderCreate,
    ProviderCredentialCreate,
    ProviderCredentialRead,
    ProviderCredentialUpdate,
    ProviderRead,
    ProviderUpdate,
    VirtualModelCreate,
    VirtualModelRead,
    VirtualModelUpdate,
)
from app.services.catalog import (
    ModelService,
    ProviderCredentialService,
    ProviderService,
    VirtualModelService,
)

TAG = "模型资源"

providers_router = build_crud_router(
    CrudSpec(
        prefix="/providers",
        tag=TAG,
        service=ProviderService,
        read_schema=ProviderRead,
        create_schema=ProviderCreate,
        update_schema=ProviderUpdate,
        read_permission="catalog:provider:read",
        write_permission="catalog:provider:write",
        summary="模型厂商",
    )
)

credentials_router = build_crud_router(
    CrudSpec(
        prefix="/provider-credentials",
        tag=TAG,
        service=ProviderCredentialService,
        read_schema=ProviderCredentialRead,
        create_schema=ProviderCredentialCreate,
        update_schema=ProviderCredentialUpdate,
        read_permission="catalog:credential:read",
        write_permission="catalog:credential:write",
        summary="厂商凭证",
        change_type="credential",
        govern_delete=False,
    )
)


@credentials_router.post(
    "/{credential_id}/verify",
    response_model=ApiResponse[dict],
    summary="验证厂商凭证",
)
async def verify_credential(
    credential_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("catalog:credential:verify")),
):
    service = ProviderCredentialService(
        session, user.organization_id, cross_tenant=user.is_super_admin
    )
    return ok(await service.verify_credential(credential_id))


models_router = build_crud_router(
    CrudSpec(
        prefix="/models",
        tag=TAG,
        service=ModelService,
        read_schema=ModelRead,
        create_schema=ModelCreate,
        update_schema=ModelUpdate,
        read_permission="catalog:model:read",
        write_permission="catalog:model:write",
        summary="模型目录",
    )
)

virtual_models_router = build_crud_router(
    CrudSpec(
        prefix="/virtual-models",
        tag=TAG,
        service=VirtualModelService,
        read_schema=VirtualModelRead,
        create_schema=VirtualModelCreate,
        update_schema=VirtualModelUpdate,
        read_permission="catalog:virtual:read",
        write_permission="catalog:virtual:write",
        summary="虚拟模型",
    )
)


@virtual_models_router.post(
    "/{virtual_model_id}/publish",
    response_model=ApiResponse[VirtualModelRead],
    summary="发布虚拟模型",
)
async def publish_virtual_model(
    virtual_model_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("catalog:virtual:publish")),
):
    service = VirtualModelService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.publish(virtual_model_id)
    return ok(VirtualModelRead.model_validate(entity))


router = APIRouter(prefix="/catalog", tags=[TAG])
router.include_router(providers_router)
router.include_router(credentials_router)
router.include_router(models_router)
router.include_router(virtual_models_router)
