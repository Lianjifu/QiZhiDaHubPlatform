from datetime import date

from sqlalchemy import Boolean, Date, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TenantMixin, TimestampMixin, UUIDMixin


class RequestLog(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """调用明细。request_id 为幂等去重键。"""

    __tablename__ = "request_logs"
    __table_args__ = (
        Index("ix_request_logs_org_created", "organization_id", "created_at"),
        Index("ix_request_logs_model_created", "model_id", "created_at"),
    )

    request_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    trace_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    api_key_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("api_keys.id"), nullable=True
    )
    member_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("members.id"), nullable=True
    )
    provider_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("providers.id"), nullable=True
    )
    model_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("models.id"), nullable=True)
    route_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("routes.id"), nullable=True)
    virtual_model_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("virtual_models.id"), nullable=True
    )
    upstream_model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    upstream_endpoint: Mapped[str | None] = mapped_column(String(512), nullable=True)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ttft_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_cached: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    error_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_payload_masked: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_payload_masked: Mapped[str | None] = mapped_column(Text, nullable=True)
    client_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)


class UsageRecord(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """用量记录，按统计粒度聚合。"""

    __tablename__ = "usage_records"
    __table_args__ = (
        Index("ix_usage_records_org_date", "organization_id", "stat_date"),
        Index("ix_usage_records_member_date", "member_id", "stat_date"),
    )

    api_key_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("api_keys.id"), nullable=True
    )
    member_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("members.id"), nullable=True
    )
    provider_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("providers.id"), nullable=True
    )
    model_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("models.id"), nullable=True)
    route_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("routes.id"), nullable=True)
    request_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cached_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    billed_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="CNY", nullable=False)
    stat_date: Mapped[date] = mapped_column(Date, nullable=False)
    stat_hour: Mapped[int | None] = mapped_column(Integer, nullable=True)


class CostRecord(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """成本记录，用于出账与成本归因。"""

    __tablename__ = "cost_records"
    __table_args__ = (Index("ix_cost_records_org_date", "organization_id", "stat_date"),)

    usage_record_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("usage_records.id"), nullable=True
    )
    cost_type: Mapped[str] = mapped_column(String(32), default="token", nullable=False)
    model_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("models.id"), nullable=True)
    quantity: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    unit: Mapped[str] = mapped_column(String(32), default="token", nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="CNY", nullable=False)
    stat_date: Mapped[date] = mapped_column(Date, nullable=False)
    billing_status: Mapped[str] = mapped_column(String(16), default="unbilled", nullable=False)
    invoice_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("invoices.id"), nullable=True, index=True
    )
