from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TenantMixin, TimestampMixin, UUIDMixin


class GuardrailRule(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """护栏规则：提示注入、越狱、敏感词、PII 等 AI 特有安全策略。"""

    __tablename__ = "guardrail_rules"

    name: Mapped[str] = mapped_column(String(128), nullable=False)
    code: Mapped[str] = mapped_column(String(128), nullable=False)
    rule_type: Mapped[str] = mapped_column(String(32), nullable=False)
    scope: Mapped[str] = mapped_column(String(16), default="both", nullable=False)
    pattern: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    action: Mapped[str] = mapped_column(String(16), default="warn", nullable=False)
    severity: Mapped[str] = mapped_column(String(16), default="warning", nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class ContentReview(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """内容安全审核记录。"""

    __tablename__ = "content_reviews"

    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    source_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    stage: Mapped[str] = mapped_column(String(16), nullable=False)
    provider_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("providers.id"), nullable=True
    )
    model_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("models.id"), nullable=True)
    risk_category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    risk_level: Mapped[str] = mapped_column(String(16), default="low", nullable=False)
    matched_rules: Mapped[list | None] = mapped_column(JSON, nullable=True)
    action: Mapped[str] = mapped_column(String(16), default="pass", nullable=False)
    review_status: Mapped[str] = mapped_column(String(16), default="auto", nullable=False)
    reviewer_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("members.id"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DataPolicy(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """数据安全与合规策略：脱敏、备份、留存、匿名化。"""

    __tablename__ = "data_policies"

    name: Mapped[str] = mapped_column(String(128), nullable=False)
    policy_type: Mapped[str] = mapped_column(String(32), nullable=False)
    scope: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    mask_fields: Mapped[list | None] = mapped_column(JSON, nullable=True)
    retention_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    backup_enabled: Mapped[bool] = mapped_column(default=False, nullable=False)
    backup_cron: Mapped[str | None] = mapped_column(String(64), nullable=True)
    encryption_algorithm: Mapped[str | None] = mapped_column(String(32), nullable=True)
    encryption_key_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class RiskReport(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """风险评估报告。"""

    __tablename__ = "risk_reports"

    report_name: Mapped[str] = mapped_column(String(255), nullable=False)
    report_type: Mapped[str] = mapped_column(String(32), nullable=False)
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    risk_level: Mapped[str] = mapped_column(String(16), default="low", nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    findings: Mapped[list | None] = mapped_column(JSON, nullable=True)
    metrics: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    generated_by: Mapped[str] = mapped_column(String(32), default="system", nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="draft", nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    file_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
