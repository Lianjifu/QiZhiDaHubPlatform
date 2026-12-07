from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TenantMixin, TimestampMixin, UUIDMixin


class RateLimitRule(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """限流规则。"""

    __tablename__ = "rate_limit_rules"

    name: Mapped[str] = mapped_column(String(128), nullable=False)
    scope: Mapped[str] = mapped_column(String(32), nullable=False)
    limit_value: Mapped[int] = mapped_column(Integer, nullable=False)
    window_seconds: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    dimension: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    route_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("routes.id"), nullable=True)
    priority: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class Quota(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """算力额度。target_type/target_id 指向额度归属对象。"""

    __tablename__ = "quotas"

    target_type: Mapped[str] = mapped_column(String(32), nullable=False)
    target_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    quota_type: Mapped[str] = mapped_column(String(32), nullable=False)
    limit_value: Mapped[float] = mapped_column(Float, nullable=False)
    used_value: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    reset_cycle: Mapped[str] = mapped_column(String(16), default="monthly", nullable=False)
    reset_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    overage_policy: Mapped[str] = mapped_column(String(16), default="notify", nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)


class CachePolicy(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """缓存策略。"""

    __tablename__ = "cache_policies"

    name: Mapped[str] = mapped_column(String(128), nullable=False)
    mode: Mapped[str] = mapped_column(String(16), default="exact", nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    ttl_seconds: Mapped[int] = mapped_column(Integer, default=300, nullable=False)
    similarity_threshold: Mapped[float | None] = mapped_column(Float, nullable=True)
    scope: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    bypass_conditions: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)


class GatewayInstance(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """数据面网关实例注册表。"""

    __tablename__ = "gateway_instances"

    instance_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    endpoint: Mapped[str | None] = mapped_column(String(512), nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="healthy", nullable=False)
    config_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_heartbeat_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    instance_meta: Mapped[dict | None] = mapped_column(JSON, nullable=True)
