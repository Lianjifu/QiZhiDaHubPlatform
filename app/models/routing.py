from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TenantMixin, TimestampMixin, UUIDMixin


class Route(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """路由规则：一次调用应该走哪些后端。"""

    __tablename__ = "routes"

    name: Mapped[str] = mapped_column(String(128), nullable=False)
    code: Mapped[str] = mapped_column(String(128), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    match_conditions: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    target_type: Mapped[str] = mapped_column(String(32), default="model", nullable=False)
    target_ids: Mapped[list | None] = mapped_column(JSON, nullable=True)
    strategy: Mapped[str] = mapped_column(String(32), default="weighted", nullable=False)
    weights: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    fallback_policy_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("fallback_policies.id"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(16), default="enabled", nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class FallbackPolicy(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """重试、降级与熔断策略。"""

    __tablename__ = "fallback_policies"

    name: Mapped[str] = mapped_column(String(128), nullable=False)
    code: Mapped[str] = mapped_column(String(128), nullable=False)
    max_retries: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    retry_status_codes: Mapped[list | None] = mapped_column(JSON, nullable=True)
    timeout_ms: Mapped[int] = mapped_column(Integer, default=30000, nullable=False)
    backoff_strategy: Mapped[str] = mapped_column(String(16), default="fixed", nullable=False)
    backoff_ms: Mapped[int] = mapped_column(Integer, default=500, nullable=False)
    breaker_threshold: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    breaker_cooldown_ms: Mapped[int] = mapped_column(Integer, default=30000, nullable=False)
    breaker_state: Mapped[str] = mapped_column(String(16), default="closed", nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)


class GrayRelease(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """灰度发布：把部分流量切到新模型。"""

    __tablename__ = "gray_releases"

    name: Mapped[str] = mapped_column(String(128), nullable=False)
    route_id: Mapped[str] = mapped_column(String(36), ForeignKey("routes.id"), nullable=False)
    target_model_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("models.id"), nullable=False
    )
    traffic_percent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    dimension: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    start_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="planned", nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
