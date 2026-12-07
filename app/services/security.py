from datetime import UTC, datetime

from sqlalchemy import select

from app.core.exceptions import BusinessError
from app.models.security import ContentReview, DataPolicy, GuardrailRule, RiskReport
from app.services.base import CrudService
from app.services.notification import NotificationService


class GuardrailRuleService(CrudService[GuardrailRule]):
    """护栏规则。"""

    model = GuardrailRule
    search_fields = ("name", "code")
    not_found_message = "护栏规则不存在"


class ContentReviewService(CrudService[ContentReview]):
    """内容安全审核记录。"""

    model = ContentReview
    search_fields = ("request_id", "risk_category")
    not_found_message = "审核记录不存在"

    async def ingest(self, items: list[dict]) -> tuple[int, int]:
        """数据面回传审核结果入库。

        按 `request_id + stage + source_type` 幂等去重；命中拦截或高风险的记录
        置为待人工审核，并通知具备内容审核权限的成员。
        """
        notifications = NotificationService(self.session)
        accepted = 0
        duplicated = 0
        for item in items:
            request_id = item.get("request_id")
            stage = item.get("stage", "pre")
            source_type = item.get("source_type", "prompt")
            if request_id:
                existing = await self.session.scalar(
                    select(ContentReview.id).where(
                        ContentReview.request_id == request_id,
                        ContentReview.stage == stage,
                        ContentReview.source_type == source_type,
                        ContentReview.is_deleted.is_(False),
                    )
                )
                if existing:
                    duplicated += 1
                    continue

            action = item.get("action", "pass")
            risk_level = item.get("risk_level", "low")
            needs_review = action == "block" or risk_level in ("high", "critical")
            data = dict(item)
            data.pop("organization_id", None)
            data["organization_id"] = item.get("organization_id")
            data["review_status"] = "pending" if needs_review else "auto"
            data["matched_rules"] = item.get("matched_rules") or None
            review = await self.create_entity(data)
            accepted += 1

            if needs_review and review.organization_id:
                await notifications.notify(
                    organization_id=review.organization_id,
                    category="security",
                    level="critical" if risk_level == "critical" else "warning",
                    title="内容审核需要人工处理",
                    content=f"请求 {request_id or review.id} 命中风险规则，已拦截待复核。",
                    source_type="content_review",
                    source_id=review.id,
                    member_ids=await notifications.member_ids_with_permission(
                        "security:review:read"
                    ),
                )
        return accepted, duplicated

    async def decide(self, entity_id: str, decision: str, reviewer_id: str) -> ContentReview:
        review = await self.get(entity_id)
        if review.review_status != "pending":
            raise BusinessError("该记录不在待审核状态")
        review.review_status = decision
        review.reviewer_id = reviewer_id
        review.reviewed_at = datetime.now(UTC)
        await self.session.commit()
        return review


class DataPolicyService(CrudService[DataPolicy]):
    """数据安全与合规策略。"""

    model = DataPolicy
    search_fields = ("name",)
    not_found_message = "数据策略不存在"


class RiskReportService(CrudService[RiskReport]):
    """风险评估报告。"""

    model = RiskReport
    search_fields = ("report_name",)
    not_found_message = "风险报告不存在"

    async def publish(self, entity_id: str) -> RiskReport:
        report = await self.get(entity_id)
        report.status = "published"
        report.published_at = datetime.now(UTC)
        await self.session.commit()
        return report
