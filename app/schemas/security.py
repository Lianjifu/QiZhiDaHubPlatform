from datetime import datetime

from pydantic import BaseModel, Field

from app.common.enums import ResourceStatus
from app.schemas.common import ORMBase


# ---------------------------------------------------------------- 护栏规则
class GuardrailRuleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    code: str = Field(min_length=1, max_length=128)
    rule_type: str = Field(min_length=1, max_length=32)
    scope: str = "both"
    pattern: dict | None = None
    action: str = "warn"
    severity: str = "warning"
    priority: int = 0
    description: str | None = None


class GuardrailRuleUpdate(BaseModel):
    name: str | None = None
    scope: str | None = None
    pattern: dict | None = None
    action: str | None = None
    severity: str | None = None
    priority: int | None = None
    status: ResourceStatus | None = None
    description: str | None = None


class GuardrailRuleRead(ORMBase):
    id: str
    organization_id: str | None = None
    name: str
    code: str
    rule_type: str
    scope: str
    pattern: dict | None = None
    action: str
    severity: str
    priority: int
    status: str
    description: str | None = None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------- 内容审核
class ContentReviewRead(ORMBase):
    id: str
    organization_id: str | None = None
    source_type: str
    source_id: str | None = None
    request_id: str | None = None
    stage: str
    provider_id: str | None = None
    model_id: str | None = None
    risk_category: str | None = None
    risk_level: str
    matched_rules: list | None = None
    action: str
    review_status: str
    reviewer_id: str | None = None
    reviewed_at: datetime | None = None
    created_at: datetime


class ContentReviewDecision(BaseModel):
    decision: str = Field(pattern="^(approved|rejected)$")
    comment: str | None = None


# ---------------------------------------------------------------- 数据合规
class DataPolicyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    policy_type: str = Field(min_length=1, max_length=32)
    scope: dict | None = None
    mask_fields: list[str] | None = None
    retention_days: int | None = None
    backup_enabled: bool = False
    backup_cron: str | None = None
    encryption_algorithm: str | None = None
    encryption_key_id: str | None = None
    description: str | None = None


class DataPolicyUpdate(BaseModel):
    name: str | None = None
    scope: dict | None = None
    mask_fields: list[str] | None = None
    retention_days: int | None = None
    backup_enabled: bool | None = None
    backup_cron: str | None = None
    encryption_algorithm: str | None = None
    encryption_key_id: str | None = None
    status: str | None = None
    description: str | None = None


class DataPolicyRead(ORMBase):
    id: str
    organization_id: str | None = None
    name: str
    policy_type: str
    scope: dict | None = None
    mask_fields: list[str] | None = None
    retention_days: int | None = None
    backup_enabled: bool
    backup_cron: str | None = None
    encryption_algorithm: str | None = None
    encryption_key_id: str | None = None
    status: str
    description: str | None = None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------- 风险报告
class RiskReportCreate(BaseModel):
    report_name: str = Field(min_length=1, max_length=255)
    report_type: str = Field(min_length=1, max_length=32)
    period_start: datetime
    period_end: datetime
    risk_level: str = "low"
    summary: str | None = None
    findings: list | None = None
    metrics: dict | None = None
    file_url: str | None = None


class RiskReportUpdate(BaseModel):
    report_name: str | None = None
    risk_level: str | None = None
    summary: str | None = None
    findings: list | None = None
    metrics: dict | None = None
    file_url: str | None = None


class RiskReportRead(ORMBase):
    id: str
    organization_id: str | None = None
    report_name: str
    report_type: str
    period_start: datetime
    period_end: datetime
    risk_level: str
    summary: str | None = None
    findings: list | None = None
    metrics: dict | None = None
    generated_by: str
    status: str
    published_at: datetime | None = None
    file_url: str | None = None
    created_at: datetime
    updated_at: datetime
