from datetime import datetime

from pydantic import BaseModel, Field

from app.common.enums import TicketPriority, TicketStatus
from app.schemas.common import ORMBase


# ---------------------------------------------------------------- 公告
class AnnouncementCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    content: str = Field(min_length=1)
    publish_type: str = "notice"
    target_scope: dict | None = None
    publish_at: datetime | None = None
    expire_at: datetime | None = None


class AnnouncementUpdate(BaseModel):
    title: str | None = None
    content: str | None = None
    publish_type: str | None = None
    target_scope: dict | None = None
    publish_at: datetime | None = None
    expire_at: datetime | None = None


class AnnouncementRead(ORMBase):
    id: str
    organization_id: str | None = None
    title: str
    content: str
    publish_type: str
    target_scope: dict | None = None
    publish_at: datetime | None = None
    expire_at: datetime | None = None
    status: str
    author_id: str | None = None
    view_count: int
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------- 站内通知
class NotificationRead(ORMBase):
    id: str
    organization_id: str | None = None
    member_id: str | None = None
    category: str
    level: str
    title: str
    content: str | None = None
    source_type: str | None = None
    source_id: str | None = None
    payload: dict | None = None
    is_read: bool
    read_at: datetime | None = None
    delivery_status: str | None = None
    delivered_channels: list | None = None
    delivery_error: str | None = None
    created_at: datetime


# ---------------------------------------------------------------- 工单
class TicketCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    category: str | None = None
    priority: TicketPriority = TicketPriority.MEDIUM
    channel: str = "web"
    requester_id: str | None = None


class TicketUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    category: str | None = None
    priority: TicketPriority | None = None
    status: TicketStatus | None = None


class TicketAssign(BaseModel):
    assignee_id: str


class TicketResolve(BaseModel):
    resolution: str = Field(min_length=1)


class TicketRead(ORMBase):
    id: str
    organization_id: str | None = None
    ticket_no: str
    title: str
    description: str | None = None
    category: str | None = None
    priority: str
    status: str
    requester_id: str | None = None
    assignee_id: str | None = None
    channel: str
    resolution: str | None = None
    resolved_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
