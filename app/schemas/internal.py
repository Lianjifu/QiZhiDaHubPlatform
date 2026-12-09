from datetime import datetime

from pydantic import BaseModel, Field


class UsageItem(BaseModel):
    """数据面回传的单条调用用量。

    计数与金额类字段一律非负：负数会让额度扣减被反向抵消，等于绕过配额。
    """

    request_id: str = Field(max_length=64)
    trace_id: str | None = None
    organization_id: str | None = None
    api_key_id: str | None = None
    member_id: str | None = None
    provider_id: str | None = None
    model_id: str | None = None
    route_id: str | None = None
    virtual_model_id: str | None = None
    upstream_model: str | None = None
    upstream_endpoint: str | None = None
    status_code: int = Field(default=0, ge=0, le=599)
    latency_ms: int = Field(default=0, ge=0)
    ttft_ms: int | None = Field(default=None, ge=0)
    prompt_tokens: int = Field(default=0, ge=0)
    completion_tokens: int = Field(default=0, ge=0)
    total_tokens: int = Field(default=0, ge=0)
    is_cached: bool = False
    error_type: str | None = None
    error_message: str | None = None
    client_ip: str | None = None
    occurred_at: datetime | None = None


class UsageBatch(BaseModel):
    items: list[UsageItem] = Field(default_factory=list)


class UsageIngestResult(BaseModel):
    accepted: int
    duplicated: int


class HeartbeatPayload(BaseModel):
    version: str | None = None
    status: str = "healthy"
    config_version: int = 0
    metadata: dict | None = None


class HeartbeatResult(BaseModel):
    instance_id: str
    status: str
    config_version: int
    heartbeat_at: datetime


class ContentReviewItem(BaseModel):
    """数据面回传的单条内容审核结果。"""

    organization_id: str | None = None
    source_type: str = "prompt"
    source_id: str | None = None
    request_id: str | None = None
    stage: str = "pre"
    provider_id: str | None = None
    model_id: str | None = None
    risk_category: str | None = None
    risk_level: str = "low"
    matched_rules: list[dict] = Field(default_factory=list)
    action: str = "pass"


class ContentReviewBatch(BaseModel):
    items: list[ContentReviewItem] = Field(default_factory=list)


class ContentReviewIngestResult(BaseModel):
    accepted: int
    duplicated: int


class GatewayConfigResponse(BaseModel):
    config_version: int
    generated_at: datetime
    organizations: list[dict]
