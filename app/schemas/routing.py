from datetime import datetime

from pydantic import BaseModel, Field

from app.common.enums import RouteStrategy
from app.schemas.common import ORMBase


# ---------------------------------------------------------------- 路由规则
class RouteCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    code: str = Field(min_length=1, max_length=128)
    priority: int = 0
    match_conditions: dict | None = None
    target_type: str = "model"
    target_ids: list[str] = Field(default_factory=list)
    strategy: RouteStrategy = RouteStrategy.WEIGHTED
    weights: dict | None = None
    fallback_policy_id: str | None = None
    description: str | None = None


class RouteUpdate(BaseModel):
    name: str | None = None
    priority: int | None = None
    match_conditions: dict | None = None
    target_type: str | None = None
    target_ids: list[str] | None = None
    strategy: RouteStrategy | None = None
    weights: dict | None = None
    fallback_policy_id: str | None = None
    status: str | None = None
    description: str | None = None


class RouteRead(ORMBase):
    id: str
    organization_id: str | None = None
    name: str
    code: str
    priority: int
    match_conditions: dict | None = None
    target_type: str
    target_ids: list[str] | None = None
    strategy: str
    weights: dict | None = None
    fallback_policy_id: str | None = None
    status: str
    description: str | None = None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------- 降级策略
class FallbackPolicyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    code: str = Field(min_length=1, max_length=128)
    max_retries: int = 1
    retry_status_codes: list[int] | None = None
    timeout_ms: int = 30000
    backoff_strategy: str = "fixed"
    backoff_ms: int = 500
    breaker_threshold: int = 5
    breaker_cooldown_ms: int = 30000
    order_index: int = 0


class FallbackPolicyUpdate(BaseModel):
    name: str | None = None
    max_retries: int | None = None
    retry_status_codes: list[int] | None = None
    timeout_ms: int | None = None
    backoff_strategy: str | None = None
    backoff_ms: int | None = None
    breaker_threshold: int | None = None
    breaker_cooldown_ms: int | None = None
    breaker_state: str | None = None
    order_index: int | None = None
    status: str | None = None


class FallbackPolicyRead(ORMBase):
    id: str
    organization_id: str | None = None
    name: str
    code: str
    max_retries: int
    retry_status_codes: list[int] | None = None
    timeout_ms: int
    backoff_strategy: str
    backoff_ms: int
    breaker_threshold: int
    breaker_cooldown_ms: int
    breaker_state: str
    order_index: int
    status: str
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------- 灰度发布
class GrayReleaseCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    route_id: str
    target_model_id: str
    traffic_percent: int = Field(default=0, ge=0, le=100)
    dimension: dict | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    description: str | None = None


class GrayReleaseUpdate(BaseModel):
    name: str | None = None
    target_model_id: str | None = None
    traffic_percent: int | None = Field(default=None, ge=0, le=100)
    dimension: dict | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    description: str | None = None


class GrayReleaseStatusUpdate(BaseModel):
    status: str = Field(pattern="^(planned|running|paused|finished|rolled_back)$")


class GrayReleaseRead(ORMBase):
    id: str
    organization_id: str | None = None
    name: str
    route_id: str
    target_model_id: str
    traffic_percent: int
    dimension: dict | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    status: str
    description: str | None = None
    created_at: datetime
    updated_at: datetime
