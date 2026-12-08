from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_permission
from app.api.v1.crud import CrudSpec, build_crud_router
from app.core.responses import ApiResponse, ok
from app.db.session import get_db
from app.schemas.org import (
    BatchImportRequest,
    DepartmentCreate,
    DepartmentRead,
    DepartmentUpdate,
    InvoiceCreate,
    InvoiceGenerateRequest,
    InvoiceRead,
    InvoiceUpdate,
    MemberCreate,
    MemberInviteRequest,
    MemberInviteResult,
    MemberRead,
    MemberUpdate,
    OrganizationCreate,
    OrganizationRead,
    OrganizationUpdate,
    PermissionRead,
    PlanCreate,
    PlanRead,
    PlanUpdate,
    ResetPasswordRequest,
    RoleCreate,
    RolePermissionUpdate,
    RoleRead,
    RoleUpdate,
    SubscriptionCreate,
    SubscriptionRead,
    SubscriptionUpdate,
)
from app.services.org import (
    DepartmentService,
    InvoiceService,
    MemberService,
    OrganizationService,
    PlanService,
    RoleService,
    SubscriptionService,
)

TAG = "组织与账户"

router = APIRouter(prefix="/org", tags=[TAG])

organizations_router = build_crud_router(
    CrudSpec(
        prefix="/organizations",
        tag=TAG,
        service=OrganizationService,
        read_schema=OrganizationRead,
        create_schema=OrganizationCreate,
        update_schema=OrganizationUpdate,
        read_permission="org:organization:read",
        write_permission="org:organization:write",
        summary="组织",
    )
)

departments_router = build_crud_router(
    CrudSpec(
        prefix="/departments",
        tag=TAG,
        service=DepartmentService,
        read_schema=DepartmentRead,
        create_schema=DepartmentCreate,
        update_schema=DepartmentUpdate,
        read_permission="org:department:read",
        write_permission="org:department:write",
        summary="部门",
    )
)

members_router = build_crud_router(
    CrudSpec(
        prefix="/members",
        tag=TAG,
        service=MemberService,
        read_schema=MemberRead,
        create_schema=MemberCreate,
        update_schema=MemberUpdate,
        read_permission="org:member:read",
        write_permission="org:member:write",
        summary="成员",
    )
)


@members_router.post(
    "/{member_id}/disable", response_model=ApiResponse[MemberRead], summary="禁用成员"
)
async def disable_member(
    member_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("org:member:write")),
):
    service = MemberService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.set_status(member_id, "disabled")
    return ok(MemberRead.model_validate(entity))


@members_router.post(
    "/{member_id}/enable", response_model=ApiResponse[MemberRead], summary="启用成员"
)
async def enable_member(
    member_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("org:member:write")),
):
    service = MemberService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.set_status(member_id, "active")
    return ok(MemberRead.model_validate(entity))


@members_router.post(
    "/{member_id}/reset-password", response_model=ApiResponse[dict], summary="重置成员密码"
)
async def reset_member_password(
    member_id: str,
    payload: ResetPasswordRequest,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("org:member:write")),
):
    service = MemberService(session, user.organization_id, cross_tenant=user.is_super_admin)
    await service.reset_password(member_id, payload.new_password)
    return ok({"id": member_id, "message": "密码已重置"})


@members_router.post(
    "/invite",
    response_model=ApiResponse[MemberInviteResult],
    status_code=status.HTTP_201_CREATED,
    summary="邀请成员",
)
async def invite_member(
    payload: MemberInviteRequest,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("org:member:invite")),
):
    """创建成员账号，初始口令随机生成且只在本次响应中返回一次。"""
    service = MemberService(session, user.organization_id, cross_tenant=user.is_super_admin)
    member, initial_password = await service.invite(payload.model_dump(exclude_unset=True))
    return ok(
        MemberInviteResult(
            **MemberRead.model_validate(member).model_dump(),
            initial_password=initial_password,
        )
    )


@members_router.post(
    "/batch-import",
    response_model=ApiResponse[list[MemberRead]],
    status_code=status.HTTP_201_CREATED,
    summary="批量导入成员",
)
async def batch_import_members(
    payload: BatchImportRequest,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("org:member:import")),
):
    service = MemberService(session, user.organization_id, cross_tenant=user.is_super_admin)
    created = await service.batch_import([item.model_dump() for item in payload.members])
    return ok([MemberRead.model_validate(item) for item in created])


roles_router = build_crud_router(
    CrudSpec(
        prefix="/roles",
        tag=TAG,
        service=RoleService,
        read_schema=RoleRead,
        create_schema=RoleCreate,
        update_schema=RoleUpdate,
        read_permission="org:role:read",
        write_permission="org:role:write",
        summary="角色",
    )
)


@roles_router.put(
    "/{role_id}/permissions", response_model=ApiResponse[RoleRead], summary="设置角色权限"
)
async def set_role_permissions(
    role_id: str,
    payload: RolePermissionUpdate,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("org:role:write")),
):
    service = RoleService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.set_permissions(role_id, payload.permission_ids)
    return ok(RoleRead.model_validate(entity))


@roles_router.get(
    "/{role_id}/permissions", response_model=ApiResponse[dict], summary="查询角色已分配的权限点"
)
async def get_role_permissions(
    role_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("org:role:read")),
):
    service = RoleService(session, user.organization_id, cross_tenant=user.is_super_admin)
    return ok({"permission_ids": await service.role_permission_ids(role_id)})


@router.get("/permissions", response_model=ApiResponse[list[PermissionRead]], summary="权限点码表")
async def list_permissions(
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("org:role:read")),
):
    service = RoleService(session, user.organization_id, cross_tenant=user.is_super_admin)
    permissions = await service.list_permissions()
    return ok([PermissionRead.model_validate(item) for item in permissions])


plans_router = build_crud_router(
    CrudSpec(
        prefix="/plans",
        tag=TAG,
        service=PlanService,
        read_schema=PlanRead,
        create_schema=PlanCreate,
        update_schema=PlanUpdate,
        read_permission="org:billing:read",
        write_permission="org:billing:write",
        summary="套餐",
    )
)

subscriptions_router = build_crud_router(
    CrudSpec(
        prefix="/subscriptions",
        tag=TAG,
        service=SubscriptionService,
        read_schema=SubscriptionRead,
        create_schema=SubscriptionCreate,
        update_schema=SubscriptionUpdate,
        read_permission="org:billing:read",
        write_permission="org:billing:write",
        summary="订阅",
    )
)


@subscriptions_router.post(
    "/{subscription_id}/renew", response_model=ApiResponse[SubscriptionRead], summary="续费订阅"
)
async def renew_subscription(
    subscription_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("org:billing:write")),
):
    service = SubscriptionService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.renew(subscription_id)
    return ok(SubscriptionRead.model_validate(entity))


invoices_router = build_crud_router(
    CrudSpec(
        prefix="/invoices",
        tag=TAG,
        service=InvoiceService,
        read_schema=InvoiceRead,
        create_schema=InvoiceCreate,
        update_schema=InvoiceUpdate,
        read_permission="org:billing:read",
        write_permission="org:billing:write",
        summary="发票",
    )
)


@invoices_router.post(
    "/{invoice_id}/issue", response_model=ApiResponse[InvoiceRead], summary="开具发票"
)
async def issue_invoice(
    invoice_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("org:billing:write")),
):
    service = InvoiceService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.issue(invoice_id)
    return ok(InvoiceRead.model_validate(entity))


@invoices_router.post(
    "/{invoice_id}/void", response_model=ApiResponse[InvoiceRead], summary="作废发票"
)
async def void_invoice(
    invoice_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("org:billing:write")),
):
    service = InvoiceService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.void(invoice_id)
    return ok(InvoiceRead.model_validate(entity))


@invoices_router.post(
    "/generate-from-usage", response_model=ApiResponse[InvoiceRead], summary="按用量生成发票"
)
async def generate_invoice_from_usage(
    payload: InvoiceGenerateRequest,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("org:billing:write")),
):
    """汇总期间内未出账的成本记录生成发票草稿，账单与用量同源。"""
    service = InvoiceService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.generate_from_usage(
        user.organization_id,
        payload.period_start,
        payload.period_end,
        payload.tax_rate,
    )
    return ok(InvoiceRead.model_validate(entity))


router.include_router(organizations_router)
router.include_router(departments_router)
router.include_router(members_router)
router.include_router(roles_router)
router.include_router(plans_router)
router.include_router(subscriptions_router)
router.include_router(invoices_router)
