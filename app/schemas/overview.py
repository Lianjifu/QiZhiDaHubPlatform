from datetime import datetime

from pydantic import BaseModel, Field

from app.common.enums import AlertStatus
from app.schemas.common import ORMBase


class AlertRead(ORMBase):
    id: str
    organization_id: str | None = None
    rule_id: str | None = None
    alert_type: str
    severity: str
    title: str
    description: str | None = None
    status: AlertStatus
    fingerprint: str | None = None
    resource_type: str | None = None
    resource_id: str | None = None
    metric_value: float | None = None
    threshold: float | None = None
    triggered_at: datetime
    acked_by: str | None = None
    acked_at: datetime | None = None
    silenced_until: datetime | None = None
    resolved_at: datetime | None = None
    created_at: datetime


class AlertAckRequest(BaseModel):
    comment: str | None = None


class AlertSilenceRequest(BaseModel):
    minutes: int = Field(default=30, ge=1, le=1440)


class DashboardSummary(BaseModel):
    total_requests: int = 0
    success_rate: float = 0.0
    avg_latency_ms: float = 0.0
    p95_latency_ms: float = 0.0
    total_tokens: int = 0
    total_cost: float = 0.0
    currency: str = "CNY"
    active_alerts: int = 0
    active_virtual_models: int = 0
    active_members: int = 0
    quota_usage_ratio: float = 0.0


class TrendPoint(BaseModel):
    date: str
    value: float


class TrendResponse(BaseModel):
    metric: str
    days: int
    series: list[TrendPoint] = Field(default_factory=list)
