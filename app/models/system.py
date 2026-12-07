from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TenantMixin, TimestampMixin, UUIDMixin


class BrandSetting(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """品牌与界面定制。组织级单例。"""

    __tablename__ = "brand_settings"

    logo_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    favicon_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    primary_color: Mapped[str | None] = mapped_column(String(32), nullable=True)
    login_bg_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    custom_css: Mapped[str | None] = mapped_column(Text, nullable=True)
    custom_js: Mapped[str | None] = mapped_column(Text, nullable=True)
    footer_text: Mapped[str | None] = mapped_column(String(255), nullable=True)
    theme: Mapped[str] = mapped_column(String(16), default="auto", nullable=False)
    extra: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class NotifyChannel(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """通知与告警渠道。"""

    __tablename__ = "notify_channels"

    name: Mapped[str] = mapped_column(String(128), nullable=False)
    channel_type: Mapped[str] = mapped_column(String(32), nullable=False)
    config: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    secret: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_test_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AlertRule(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """异常告警规则。"""

    __tablename__ = "alert_rules"

    name: Mapped[str] = mapped_column(String(128), nullable=False)
    metric: Mapped[str] = mapped_column(String(32), nullable=False)
    comparator: Mapped[str] = mapped_column(String(8), default="gt", nullable=False)
    threshold: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    severity: Mapped[str] = mapped_column(String(16), default="warning", nullable=False)
    scope: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    channel_ids: Mapped[list | None] = mapped_column(JSON, nullable=True)
    notify_target: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    silence_window_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class ApiKey(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """开放平台密钥。key_hash 存哈希，明文仅在创建与轮换时返回一次。"""

    __tablename__ = "api_keys"

    name: Mapped[str] = mapped_column(String(128), nullable=False)
    key_prefix: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    key_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    scopes: Mapped[list | None] = mapped_column(JSON, nullable=True)
    quota_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("quotas.id"), nullable=True)
    rate_limit_rule_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("rate_limit_rules.id"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_used_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("members.id"), nullable=True
    )
