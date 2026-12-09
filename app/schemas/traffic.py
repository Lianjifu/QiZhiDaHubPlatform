from datetime import datetime

from pydantic import BaseModel, Field

from app.common.enums import ResourceStatus
from app.schemas.common import ORMBase


# ---------------------------------------------------------------- 限流规则
class RateLimitRuleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    scope: str = Field(min_length=1, max_length=32)
    limit_value: int = Field(ge=0)
    window_seconds: int = Field(default=60, ge=1, le=86400)
    dimension: dict | None = None
    route_id: str | None = None
    priority: int = 0
    description: str | None = None


class RateLimitRuleUpdate(BaseModel):
    name: str | None = None
    scope: str | None = None
    limit_value: int | None = Field(default=None, ge=0)
    window_seconds: int | None = Field(default=None, ge=1, le=86400)
    dimension: dict | None = None
    route_id: str | None = None
    priority: int | None = None
    status: str | None = None
    description: str | None = None


class RateLimitRuleRead(ORMBase):
    id: str
    organization_id: str | None = None
    name: str
    scope: str
    limit_value: int
    window_seconds: int
    dimension: dict | None = None
    route_id: str | None = None
    priority: int
    status: str
    description: str | None = None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------- 算力额度
class QuotaCreate(BaseModel):
    target_type: str = Field(min_length=1, max_length=32)
    target_id: str | None = None
    quota_type: str = Field(min_length=1, max_length=32)
    limit_value: float = Field(ge=0)
    reset_cycle: str = "monthly"
    reset_at: datetime | None = None
    overage_policy: str = "notify"


class QuotaUpdate(BaseModel):
    limit_value: float | None = Field(default=None, ge=0)
    reset_cycle: str | None = None
    reset_at: datetime | None = None
    overage_policy: str | None = None
    status: str | None = None


class QuotaRead(ORMBase):
    id: str
    organization_id: str | None = None
    target_type: str
    target_id: str | None = None
    quota_type: str
    limit_value: float
    used_value: float
    reset_cycle: str
    reset_at: datetime | None = None
    overage_policy: str
    status: str
    created_at: datetime
    updated_at: datetime


class QuotaUsageRead(BaseModel):
    quota_id: str
    limit_value: float
    used_value: float
    usage_ratio: float = Field(description="已用占比，0~1")
    reset_at: datetime | None = None


# ---------------------------------------------------------------- 缓存策略
class CachePolicyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    mode: str = "exact"
    enabled: bool = True
    ttl_seconds: int = 300
    similarity_threshold: float | None = None
    scope: dict | None = None
    bypass_conditions: dict | None = None


class CachePolicyUpdate(BaseModel):
    name: str | None = None
    mode: str | None = None
    enabled: bool | None = None
    ttl_seconds: int | None = None
    similarity_threshold: float | None = None
    scope: dict | None = None
    bypass_conditions: dict | None = None
    status: ResourceStatus | None = None


class CachePolicyRead(ORMBase):
    id: str
    organization_id: str | None = None
    name: str
    mode: str
    enabled: bool
    ttl_seconds: int
    similarity_threshold: float | None = None
    scope: dict | None = None
    bypass_conditions: dict | None = None
    status: str
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------- 网关实例
class GatewayInstanceCreate(BaseModel):
    instance_id: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=128)
    version: str | None = None
    endpoint: str | None = None
    instance_meta: dict | None = None


class GatewayInstanceUpdate(BaseModel):
    name: str | None = None
    version: str | None = None
    endpoint: str | None = None
    status: str | None = None
    instance_meta: dict | None = None


class GatewayInstanceRead(ORMBase):
    id: str
    organization_id: str | None = None
    instance_id: str
    name: str
    version: str | None = None
    endpoint: str | None = None
    status: str
    config_version: int
    last_heartbeat_at: datetime | None = None
    instance_meta: dict | None = None
    created_at: datetime
    updated_at: datetime
