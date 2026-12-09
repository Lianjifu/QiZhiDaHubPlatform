from datetime import datetime

from pydantic import BaseModel, Field

from app.common.enums import AlertSeverity, ResourceStatus
from app.schemas.common import ORMBase


# ---------------------------------------------------------------- 品牌定制
class BrandSettingUpdate(BaseModel):
    logo_url: str | None = None
    favicon_url: str | None = None
    primary_color: str | None = None
    login_bg_url: str | None = None
    custom_css: str | None = None
    custom_js: str | None = None
    footer_text: str | None = None
    theme: str | None = None
    extra: dict | None = None


class BrandSettingRead(ORMBase):
    id: str
    organization_id: str | None = None
    logo_url: str | None = None
    favicon_url: str | None = None
    primary_color: str | None = None
    login_bg_url: str | None = None
    custom_css: str | None = None
    custom_js: str | None = None
    footer_text: str | None = None
    theme: str
    extra: dict | None = None
    created_at: datetime
    updated_at: datetime


class PublicBrandRead(BaseModel):
    """公开品牌信息。

    登录页在拿到令牌之前就要渲染品牌，因此单独开一个只暴露展示字段的
    契约：`custom_css` / `custom_js` / `extra` 不对外，避免把可执行内容
    暴露给未认证的访客。
    """

    logo_url: str | None = None
    favicon_url: str | None = None
    primary_color: str | None = None
    login_bg_url: str | None = None
    footer_text: str | None = None


class DemoAccountRead(BaseModel):
    """演示账号。开发环境用，方便快速切换角色体验控制台。"""

    username: str
    display_name: str | None = None
    role_label: str | None = None


# ---------------------------------------------------------------- 通知渠道
class NotifyChannelCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    channel_type: str = Field(min_length=1, max_length=32)
    config: dict | None = None
    secret: str | None = None
    is_default: bool = False


class NotifyChannelUpdate(BaseModel):
    name: str | None = None
    config: dict | None = None
    secret: str | None = None
    status: ResourceStatus | None = None
    is_default: bool | None = None


class NotifyChannelRead(ORMBase):
    id: str
    organization_id: str | None = None
    name: str
    channel_type: str
    config: dict | None = None
    status: str
    is_default: bool
    last_test_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------- 告警规则
class AlertRuleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    metric: str = Field(min_length=1, max_length=32)
    comparator: str = "gt"
    threshold: float = 0.0
    duration_seconds: int = 60
    severity: AlertSeverity = AlertSeverity.WARNING
    scope: dict | None = None
    channel_ids: list[str] | None = None
    notify_target: dict | None = None
    silence_window_minutes: int = 30
    description: str | None = None


class AlertRuleUpdate(BaseModel):
    name: str | None = None
    comparator: str | None = None
    threshold: float | None = None
    duration_seconds: int | None = None
    severity: AlertSeverity | None = None
    scope: dict | None = None
    channel_ids: list[str] | None = None
    notify_target: dict | None = None
    enabled: bool | None = None
    silence_window_minutes: int | None = None
    description: str | None = None


class AlertRuleRead(ORMBase):
    id: str
    organization_id: str | None = None
    name: str
    metric: str
    comparator: str
    threshold: float
    duration_seconds: int
    severity: str
    scope: dict | None = None
    channel_ids: list[str] | None = None
    notify_target: dict | None = None
    enabled: bool
    silence_window_minutes: int
    description: str | None = None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------- 开放平台密钥
class ApiKeyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    scopes: list[str] = Field(default_factory=list)
    quota_id: str | None = None
    rate_limit_rule_id: str | None = None
    expires_at: datetime | None = None


class ApiKeyUpdate(BaseModel):
    name: str | None = None
    scopes: list[str] | None = None
    quota_id: str | None = None
    rate_limit_rule_id: str | None = None
    status: str | None = None
    expires_at: datetime | None = None


class ApiKeyRead(ORMBase):
    id: str
    organization_id: str | None = None
    name: str
    key_prefix: str
    scopes: list[str] | None = None
    quota_id: str | None = None
    rate_limit_rule_id: str | None = None
    status: str
    expires_at: datetime | None = None
    last_used_at: datetime | None = None
    last_used_ip: str | None = None
    created_by: str | None = None
    created_at: datetime
    updated_at: datetime


class ApiKeyCreated(ApiKeyRead):
    """创建/轮换时一次性返回明文密钥。"""

    key: str
