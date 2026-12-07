from datetime import UTC, datetime

from app.core.exceptions import BusinessError
from app.models.security import ContentReview, DataPolicy, GuardrailRule, RiskReport
from app.services.base import CrudService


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
