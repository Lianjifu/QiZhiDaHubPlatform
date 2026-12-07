from datetime import UTC, datetime
from uuid import uuid4

from app.models.support import Announcement, Ticket
from app.services.base import CrudService, transaction
from app.services.notification import NotificationService


class AnnouncementService(CrudService[Announcement]):
    """公告与消息推送。"""

    model = Announcement
    search_fields = ("title",)
    not_found_message = "公告不存在"

    async def publish(self, entity_id: str, author_id: str | None = None) -> Announcement:
        announcement = await self.get(entity_id)
        announcement.status = "published"
        announcement.publish_at = announcement.publish_at or datetime.now(UTC)
        if author_id and not announcement.author_id:
            announcement.author_id = author_id
        await self.session.commit()

        await NotificationService(self.session).notify(
            organization_id=announcement.organization_id,
            category="announcement",
            title=announcement.title,
            content=announcement.content,
            source_type="announcement",
            source_id=announcement.id,
            payload={"publish_type": announcement.publish_type},
        )
        return announcement


class TicketService(CrudService[Ticket]):
    """工单。"""

    model = Ticket
    search_fields = ("ticket_no", "title")
    not_found_message = "工单不存在"

    async def create_entity(self, data: dict) -> Ticket:
        data["ticket_no"] = f"TK{datetime.now(UTC):%Y%m%d}{uuid4().hex[:6].upper()}"
        async with transaction(self.session):
            return await self.repo.create(**data)

    async def assign(self, entity_id: str, assignee_id: str) -> Ticket:
        ticket = await self.get(entity_id)
        ticket.assignee_id = assignee_id
        if ticket.status == "open":
            ticket.status = "processing"
        await self.session.commit()
        return ticket

    async def resolve(self, entity_id: str, resolution: str) -> Ticket:
        ticket = await self.get(entity_id)
        ticket.resolution = resolution
        ticket.status = "resolved"
        ticket.resolved_at = datetime.now(UTC)
        await self.session.commit()
        return ticket
