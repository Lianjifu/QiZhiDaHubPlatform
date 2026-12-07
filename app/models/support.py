from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TenantMixin, TimestampMixin, UUIDMixin


class Announcement(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """公告与消息推送。"""

    __tablename__ = "announcements"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    publish_type: Mapped[str] = mapped_column(String(16), default="notice", nullable=False)
    target_scope: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    publish_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expire_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="draft", nullable=False)
    author_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("members.id"), nullable=True
    )
    view_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class Ticket(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """工单。"""

    __tablename__ = "tickets"

    ticket_no: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    priority: Mapped[str] = mapped_column(String(16), default="medium", nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="open", nullable=False)
    requester_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("members.id"), nullable=True
    )
    assignee_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("members.id"), nullable=True
    )
    channel: Mapped[str] = mapped_column(String(16), default="web", nullable=False)
    resolution: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Notification(UUIDMixin, TenantMixin, TimestampMixin, Base):
    """站内通知。告警、公告、订阅提醒等事件的收件箱。

    `member_id` 为空表示面向组织全员的通知（如订阅到期）。
    `delivery_status` 记录外部渠道投递结果：pending / sent / partial / failed。
    """

    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_org_member", "organization_id", "member_id"),
        Index("ix_notifications_unread", "organization_id", "is_read"),
    )

    member_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("members.id"), nullable=True
    )
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    level: Mapped[str] = mapped_column(String(16), default="info", nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivery_status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    delivered_channels: Mapped[list | None] = mapped_column(JSON, nullable=True)
    delivery_error: Mapped[str | None] = mapped_column(Text, nullable=True)
