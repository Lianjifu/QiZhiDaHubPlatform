from datetime import date, datetime

from pydantic import BaseModel, Field

from app.schemas.common import ORMBase


class RequestLogRead(ORMBase):
    id: str
    organization_id: str | None = None
    request_id: str
    trace_id: str | None = None
    api_key_id: str | None = None
    member_id: str | None = None
    provider_id: str | None = None
    model_id: str | None = None
    route_id: str | None = None
    virtual_model_id: str | None = None
    upstream_model: str | None = None
    status_code: int
    latency_ms: int
    ttft_ms: int | None = None
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    is_cached: bool
    error_type: str | None = None
    error_message: str | None = None
    client_ip: str | None = None
    created_at: datetime


class UsageRecordRead(ORMBase):
    id: str
    organization_id: str | None = None
    api_key_id: str | None = None
    member_id: str | None = None
    provider_id: str | None = None
    model_id: str | None = None
    route_id: str | None = None
    request_count: int
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cached_tokens: int
    billed_amount: float
    currency: str
    stat_date: date
    stat_hour: int | None = None
    created_at: datetime


class CostRecordRead(ORMBase):
    id: str
    organization_id: str | None = None
    usage_record_id: str | None = None
    cost_type: str
    model_id: str | None = None
    quantity: float
    unit: str
    unit_price: float
    amount: float
    currency: str
    stat_date: date
    billing_status: str
    invoice_id: str | None = None
    created_at: datetime


class MetricSeriesPoint(BaseModel):
    date: date
    value: float


class CallsMetric(BaseModel):
    total_requests: int
    total_tokens: int
    prompt_tokens: int
    completion_tokens: int
    cached_tokens: int
    series: list[MetricSeriesPoint] = Field(default_factory=list)


class LatencyMetric(BaseModel):
    avg_ms: float
    p50_ms: float
    p95_ms: float
    p99_ms: float
    avg_ttft_ms: float | None = None


class SuccessRateMetric(BaseModel):
    total: int
    succeeded: int
    failed: int
    success_rate: float = Field(description="成功率，0~1")


class CostMetric(BaseModel):
    total_amount: float
    currency: str
    by_model: list[dict] = Field(default_factory=list)
    by_member: list[dict] = Field(default_factory=list)
