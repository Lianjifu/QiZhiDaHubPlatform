from datetime import datetime

from pydantic import BaseModel, Field

from app.common.enums import VirtualModelStatus
from app.schemas.common import ORMBase


# ---------------------------------------------------------------- 模型厂商
class ProviderCreate(BaseModel):
    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=128)
    provider_type: str = Field(min_length=1, max_length=32)
    protocol: str = "openai-compatible"
    base_url: str = Field(min_length=1, max_length=512)
    api_version: str | None = None
    description: str | None = None


class ProviderUpdate(BaseModel):
    name: str | None = None
    protocol: str | None = None
    base_url: str | None = None
    api_version: str | None = None
    status: str | None = None
    description: str | None = None


class ProviderRead(ORMBase):
    id: str
    organization_id: str | None = None
    code: str
    name: str
    provider_type: str
    protocol: str
    base_url: str
    api_version: str | None = None
    is_public: bool
    status: str
    description: str | None = None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------- 厂商凭证
class ProviderCredentialCreate(BaseModel):
    provider_id: str
    name: str = Field(min_length=1, max_length=128)
    secret: str = Field(min_length=1, description="明文密钥，仅写入时传输")
    credential_type: str = "api_key"
    endpoint_url: str | None = None
    weight: int = 100
    priority: int = 0
    expires_at: datetime | None = None


class ProviderCredentialUpdate(BaseModel):
    name: str | None = None
    secret: str | None = None
    endpoint_url: str | None = None
    weight: int | None = None
    priority: int | None = None
    status: str | None = None
    expires_at: datetime | None = None


class ProviderCredentialRead(ORMBase):
    id: str
    organization_id: str | None = None
    provider_id: str
    name: str
    credential_type: str
    key_prefix: str | None = None
    endpoint_url: str | None = None
    weight: int
    priority: int
    status: str
    expires_at: datetime | None = None
    last_verified_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------- 模型目录
class ModelCreate(BaseModel):
    provider_id: str
    model_code: str = Field(min_length=1, max_length=128)
    display_name: str = Field(min_length=1, max_length=128)
    capabilities: dict | None = None
    context_length: int | None = None
    max_output_tokens: int | None = None
    input_price_per_1k: float = 0.0
    output_price_per_1k: float = 0.0
    currency: str = "CNY"
    tags: list[str] | None = None
    description: str | None = None


class ModelUpdate(BaseModel):
    display_name: str | None = None
    capabilities: dict | None = None
    context_length: int | None = None
    max_output_tokens: int | None = None
    input_price_per_1k: float | None = None
    output_price_per_1k: float | None = None
    currency: str | None = None
    tags: list[str] | None = None
    status: str | None = None
    description: str | None = None


class ModelRead(ORMBase):
    id: str
    organization_id: str | None = None
    provider_id: str
    model_code: str
    display_name: str
    capabilities: dict | None = None
    context_length: int | None = None
    max_output_tokens: int | None = None
    input_price_per_1k: float
    output_price_per_1k: float
    currency: str
    tags: list[str] | None = None
    status: str
    description: str | None = None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------- 虚拟模型
class VirtualModelCreate(BaseModel):
    code: str = Field(min_length=1, max_length=128)
    display_name: str = Field(min_length=1, max_length=128)
    description: str | None = None
    guardrail_rule_id: str | None = None
    default_route_id: str | None = None
    fallback_policy_id: str | None = None
    ratelimit_rule_id: str | None = None
    quota_id: str | None = None
    tags: list[str] | None = None


class VirtualModelUpdate(BaseModel):
    display_name: str | None = None
    description: str | None = None
    guardrail_rule_id: str | None = None
    default_route_id: str | None = None
    fallback_policy_id: str | None = None
    ratelimit_rule_id: str | None = None
    quota_id: str | None = None
    tags: list[str] | None = None
    status: VirtualModelStatus | None = None


class VirtualModelRead(ORMBase):
    id: str
    organization_id: str | None = None
    code: str
    display_name: str
    description: str | None = None
    status: str
    guardrail_rule_id: str | None = None
    default_route_id: str | None = None
    fallback_policy_id: str | None = None
    ratelimit_rule_id: str | None = None
    quota_id: str | None = None
    tags: list[str] | None = None
    published_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
