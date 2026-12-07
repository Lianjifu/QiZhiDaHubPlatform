from datetime import date, datetime

from pydantic import BaseModel, Field

from app.common.enums import MemberStatus, OrgStatus, SubscriptionStatus
from app.schemas.common import ORMBase


# ---------------------------------------------------------------- 组织
class OrganizationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    code: str = Field(min_length=1, max_length=64)
    description: str | None = None
    contact_name: str | None = None
    contact_email: str | None = None
    settings: dict | None = None


class OrganizationUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=128)
    description: str | None = None
    status: OrgStatus | None = None
    contact_name: str | None = None
    contact_email: str | None = None
    settings: dict | None = None


class OrganizationRead(ORMBase):
    id: str
    name: str
    code: str
    description: str | None = None
    status: str
    owner_member_id: str | None = None
    contact_name: str | None = None
    contact_email: str | None = None
    settings: dict | None = None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------- 部门
class DepartmentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    code: str = Field(min_length=1, max_length=64)
    parent_id: str | None = None
    leader_member_id: str | None = None
    sort_order: int = 0


class DepartmentUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=128)
    parent_id: str | None = None
    leader_member_id: str | None = None
    sort_order: int | None = None
    status: str | None = None


class DepartmentRead(ORMBase):
    id: str
    organization_id: str | None = None
    parent_id: str | None = None
    name: str
    code: str
    path: str | None = None
    level: int
    leader_member_id: str | None = None
    sort_order: int
    status: str
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------- 成员
class MemberCreate(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    email: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=64)
    phone: str | None = None
    department_id: str | None = None
    job_title: str | None = None
    role_ids: list[str] = Field(default_factory=list)


class MemberUpdate(BaseModel):
    email: str | None = None
    display_name: str | None = None
    phone: str | None = None
    department_id: str | None = None
    job_title: str | None = None
    status: MemberStatus | None = None
    role_ids: list[str] | None = None


class MemberRead(ORMBase):
    id: str
    organization_id: str | None = None
    username: str
    email: str
    phone: str | None = None
    display_name: str
    avatar_url: str | None = None
    department_id: str | None = None
    job_title: str | None = None
    status: str
    is_super_admin: bool
    last_login_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class MemberInviteRequest(BaseModel):
    email: str
    display_name: str | None = None
    department_id: str | None = None
    role_ids: list[str] = Field(default_factory=list)


class MemberInviteResult(MemberRead):
    """邀请结果。初始口令只在这次返回中出现。"""

    initial_password: str


class BatchImportRequest(BaseModel):
    members: list[MemberCreate]


class ResetPasswordRequest(BaseModel):
    new_password: str = Field(min_length=8, max_length=128)


# ---------------------------------------------------------------- 角色与权限
class RoleCreate(BaseModel):
    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=64)
    description: str | None = None
    permission_ids: list[str] = Field(default_factory=list)


class RoleUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    status: str | None = None


class RoleRead(ORMBase):
    id: str
    organization_id: str | None = None
    code: str
    name: str
    description: str | None = None
    scope: str
    is_system: bool
    created_at: datetime
    updated_at: datetime


class RolePermissionUpdate(BaseModel):
    permission_ids: list[str]


class PermissionRead(ORMBase):
    id: str
    code: str
    name: str
    module: str
    description: str | None = None


# ---------------------------------------------------------------- 套餐
class PlanCreate(BaseModel):
    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=64)
    description: str | None = None
    price_monthly: float = 0.0
    price_yearly: float = 0.0
    currency: str = "CNY"
    included_tokens: int = 0
    included_requests: int = 0
    features: dict | None = None
    is_default: bool = False
    sort_order: int = 0


class PlanUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    price_monthly: float | None = None
    price_yearly: float | None = None
    included_tokens: int | None = None
    included_requests: int | None = None
    features: dict | None = None
    is_default: bool | None = None
    sort_order: int | None = None
    status: str | None = None


class PlanRead(ORMBase):
    id: str
    code: str
    name: str
    description: str | None = None
    price_monthly: float
    price_yearly: float
    currency: str
    included_tokens: int
    included_requests: int
    features: dict | None = None
    is_default: bool
    sort_order: int
    status: str
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------- 订阅
class SubscriptionCreate(BaseModel):
    plan_id: str
    billing_cycle: str = "monthly"
    start_at: datetime
    end_at: datetime
    auto_renew: bool = True
    renew_remind_days: int = 7


class SubscriptionUpdate(BaseModel):
    plan_id: str | None = None
    status: SubscriptionStatus | None = None
    billing_cycle: str | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    auto_renew: bool | None = None
    renew_remind_days: int | None = None


class SubscriptionRead(ORMBase):
    id: str
    organization_id: str | None = None
    plan_id: str
    status: str
    billing_cycle: str
    start_at: datetime
    end_at: datetime
    auto_renew: bool
    renew_remind_days: int
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------- 发票
class InvoiceCreate(BaseModel):
    subscription_id: str
    amount: float = 0.0
    tax_amount: float = 0.0
    currency: str = "CNY"
    period_start: datetime
    period_end: datetime


class InvoiceGenerateRequest(BaseModel):
    """按期间用量生成发票。"""

    period_start: date
    period_end: date
    tax_rate: float = Field(default=0.0, ge=0, le=1)


class InvoiceUpdate(BaseModel):
    amount: float | None = None
    tax_amount: float | None = None
    period_start: datetime | None = None
    period_end: datetime | None = None


class InvoiceRead(ORMBase):
    id: str
    organization_id: str | None = None
    subscription_id: str
    invoice_no: str
    amount: float
    tax_amount: float
    total_amount: float
    currency: str
    status: str
    period_start: datetime
    period_end: datetime
    issued_at: datetime | None = None
    paid_at: datetime | None = None
    pdf_url: str | None = None
    created_at: datetime
    updated_at: datetime
