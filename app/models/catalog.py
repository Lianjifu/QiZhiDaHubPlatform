from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TenantMixin, TimestampMixin, UUIDMixin


class Provider(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """模型厂商。organization_id 为 NULL 表示平台公共厂商，所有租户可见。"""

    __tablename__ = "providers"

    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    provider_type: Mapped[str] = mapped_column(String(32), nullable=False)
    protocol: Mapped[str] = mapped_column(String(32), nullable=False, default="openai-compatible")
    base_url: Mapped[str] = mapped_column(String(512), nullable=False)
    api_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class ProviderCredential(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """厂商凭证。secret_cipher 存密文，key_prefix 仅用于前端脱敏展示。"""

    __tablename__ = "provider_credentials"

    provider_id: Mapped[str] = mapped_column(String(36), ForeignKey("providers.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    credential_type: Mapped[str] = mapped_column(String(32), default="api_key", nullable=False)
    secret_cipher: Mapped[str] = mapped_column(Text, nullable=False)
    key_prefix: Mapped[str | None] = mapped_column(String(16), nullable=True)
    endpoint_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    weight: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class ModelEntry(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """模型目录。organization_id 为 NULL 表示公共目录。"""

    __tablename__ = "models"

    provider_id: Mapped[str] = mapped_column(String(36), ForeignKey("providers.id"), nullable=False)
    model_code: Mapped[str] = mapped_column(String(128), nullable=False)
    display_name: Mapped[str] = mapped_column(String(128), nullable=False)
    capabilities: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    context_length: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    input_price_per_1k: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    output_price_per_1k: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="CNY", nullable=False)
    tags: Mapped[list | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class VirtualModel(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """虚拟模型：网关对业务方暴露的稳定服务契约。

    组合底层路由、护栏、降级、限流与额度，使模型换代对业务方零影响。
    """

    __tablename__ = "virtual_models"

    code: Mapped[str] = mapped_column(String(128), nullable=False)
    display_name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="draft", nullable=False)
    guardrail_rule_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("guardrail_rules.id"), nullable=True
    )
    default_route_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("routes.id"), nullable=True
    )
    fallback_policy_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("fallback_policies.id"), nullable=True
    )
    ratelimit_rule_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("rate_limit_rules.id"), nullable=True
    )
    quota_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("quotas.id"), nullable=True)
    tags: Mapped[list | None] = mapped_column(JSON, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
