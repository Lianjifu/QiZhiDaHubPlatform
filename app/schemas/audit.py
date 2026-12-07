from datetime import datetime

from pydantic import BaseModel, Field

from app.common.enums import ChangeRequestStatus
from app.schemas.common import ORMBase


class AuditLogRead(ORMBase):
    id: str
    organization_id: str | None = None
    actor_type: str
    actor_id: str | None = None
    action: str
    resource_type: str
    resource_id: str | None = None
    method: str | None = None
    path: str | None = None
    ip: str | None = None
    user_agent: str | None = None
    request_id: str | None = None
    before: dict | None = None
    after: dict | None = None
    result: str
    error_message: str | None = None
    created_at: datetime


class ChangeRequestCreate(BaseModel):
    change_type: str = Field(min_length=1, max_length=32)
    title: str = Field(min_length=1, max_length=255)
    reason: str | None = None
    resource_type: str | None = None
    resource_id: str | None = None
    before_snapshot: dict | None = None
    after_snapshot: dict | None = None


class ChangeRequestUpdate(BaseModel):
    title: str | None = None
    reason: str | None = None
    before_snapshot: dict | None = None
    after_snapshot: dict | None = None


class ChangeRequestDecision(BaseModel):
    comment: str | None = None


class ChangeRequestRead(ORMBase):
    id: str
    organization_id: str | None = None
    change_type: str
    title: str
    reason: str | None = None
    resource_type: str | None = None
    resource_id: str | None = None
    before_snapshot: dict | None = None
    after_snapshot: dict | None = None
    status: ChangeRequestStatus
    applicant_id: str
    approver_id: str | None = None
    applied_at: datetime | None = None
    reverted_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
