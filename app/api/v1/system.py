from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_permission
from app.api.v1.crud import CrudSpec, assert_not_under_change_control, build_crud_router
from app.core.pagination import PageParams, page_params
from app.core.responses import ApiResponse, PageData, ok
from app.db.session import get_db
from app.schemas.system import (
    AlertRuleCreate,
    AlertRuleRead,
    AlertRuleUpdate,
    ApiKeyCreate,
    ApiKeyCreated,
    ApiKeyRead,
    ApiKeyUpdate,
    BrandSettingRead,
    BrandSettingUpdate,
    NotifyChannelCreate,
    NotifyChannelRead,
    NotifyChannelUpdate,
)
from app.services.system import (
    AlertRuleService,
    ApiKeyService,
    BrandSettingService,
    NotifyChannelService,
)

TAG = "平台设置"

router = APIRouter(prefix="/system", tags=[TAG])


@router.get(
    "/brand-settings", response_model=ApiResponse[BrandSettingRead], summary="获取品牌与界面定制"
)
async def get_brand_settings(
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("system:brand:read")),
):
    service = BrandSettingService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.get_current()
    return ok(BrandSettingRead.model_validate(entity))


@router.put(
    "/brand-settings", response_model=ApiResponse[BrandSettingRead], summary="更新品牌与界面定制"
)
async def update_brand_settings(
    payload: BrandSettingUpdate,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("system:brand:write")),
):
    service = BrandSettingService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.update_current(payload.model_dump(exclude_unset=True))
    return ok(BrandSettingRead.model_validate(entity))


channels_router = build_crud_router(
    CrudSpec(
        prefix="/notify-channels",
        tag=TAG,
        service=NotifyChannelService,
        read_schema=NotifyChannelRead,
        create_schema=NotifyChannelCreate,
        update_schema=NotifyChannelUpdate,
        read_permission="system:channel:read",
        write_permission="system:channel:write",
        summary="通知渠道",
    )
)


@channels_router.post(
    "/{channel_id}/test", response_model=ApiResponse[dict], summary="测试通知渠道"
)
async def test_channel(
    channel_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("system:channel:write")),
):
    service = NotifyChannelService(session, user.organization_id, cross_tenant=user.is_super_admin)
    return ok(await service.test_channel(channel_id))


alert_rules_router = build_crud_router(
    CrudSpec(
        prefix="/alert-rules",
        tag=TAG,
        service=AlertRuleService,
        read_schema=AlertRuleRead,
        create_schema=AlertRuleCreate,
        update_schema=AlertRuleUpdate,
        read_permission="system:alert:read",
        write_permission="system:alert:write",
        summary="告警规则",
    )
)

api_keys_router = APIRouter(prefix="/api-keys", tags=[TAG])

API_KEY_SPEC = CrudSpec(
    prefix="/api-keys",
    tag=TAG,
    service=ApiKeyService,
    read_schema=ApiKeyRead,
    read_permission="system:apikey:read",
    write_permission="system:apikey:write",
    summary="开放平台密钥",
    change_type="apikey",
    govern_delete=False,
)


@api_keys_router.get("", response_model=ApiResponse[PageData[ApiKeyRead]], summary="列出密钥")
async def list_api_keys(
    params: PageParams = Depends(page_params),
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("system:apikey:read")),
):
    service = ApiKeyService(session, user.organization_id, cross_tenant=user.is_super_admin)
    items, total = await service.list(params)
    return ok(
        PageData[ApiKeyRead](
            items=[ApiKeyRead.model_validate(item) for item in items],
            total=total,
            page=params.page,
            page_size=params.page_size,
        )
    )


@api_keys_router.get("/{key_id}", response_model=ApiResponse[ApiKeyRead], summary="获取密钥详情")
async def get_api_key(
    key_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("system:apikey:read")),
):
    service = ApiKeyService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.get(key_id)
    return ok(ApiKeyRead.model_validate(entity))


@api_keys_router.post(
    "",
    response_model=ApiResponse[ApiKeyCreated],
    status_code=status.HTTP_201_CREATED,
    summary="创建密钥（明文仅返回一次）",
)
async def create_api_key(
    payload: ApiKeyCreate,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("system:apikey:write")),
):
    service = ApiKeyService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity, raw_key = await service.create_key(
        payload.model_dump(exclude_unset=True), user.member_id
    )
    return ok(ApiKeyCreated(**ApiKeyRead.model_validate(entity).model_dump(), key=raw_key))


@api_keys_router.put("/{key_id}", response_model=ApiResponse[ApiKeyRead], summary="更新密钥")
async def update_api_key(
    key_id: str,
    payload: ApiKeyUpdate,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("system:apikey:write")),
):
    assert_not_under_change_control(API_KEY_SPEC, "update")
    service = ApiKeyService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.update(key_id, **payload.model_dump(exclude_unset=True))
    return ok(ApiKeyRead.model_validate(entity))


@api_keys_router.post(
    "/{key_id}/rotate", response_model=ApiResponse[ApiKeyCreated], summary="轮换密钥"
)
async def rotate_api_key(
    key_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("system:apikey:rotate")),
):
    service = ApiKeyService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity, raw_key = await service.rotate_key(key_id)
    return ok(ApiKeyCreated(**ApiKeyRead.model_validate(entity).model_dump(), key=raw_key))


@api_keys_router.delete("/{key_id}", response_model=ApiResponse[dict], summary="吊销密钥")
async def revoke_api_key(
    key_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("system:apikey:write")),
):
    # 吊销是密钥泄露后的应急止血动作，不受变更管控约束
    service = ApiKeyService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.revoke(key_id)
    return ok({"id": entity.id, "status": entity.status})


router.include_router(channels_router)
router.include_router(alert_rules_router)
router.include_router(api_keys_router)
