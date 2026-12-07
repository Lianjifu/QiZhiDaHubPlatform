from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_permission
from app.api.v1.crud import CrudSpec, build_crud_router
from app.core.responses import ApiResponse, ok
from app.db.session import get_db
from app.schemas.security import (
    ContentReviewDecision,
    ContentReviewRead,
    DataPolicyCreate,
    DataPolicyRead,
    DataPolicyUpdate,
    GuardrailRuleCreate,
    GuardrailRuleRead,
    GuardrailRuleUpdate,
    RiskReportCreate,
    RiskReportRead,
    RiskReportUpdate,
)
from app.services.security import (
    ContentReviewService,
    DataPolicyService,
    GuardrailRuleService,
    RiskReportService,
)

TAG = "安全合规"

guardrail_router = build_crud_router(
    CrudSpec(
        prefix="/guardrail-rules",
        tag=TAG,
        service=GuardrailRuleService,
        read_schema=GuardrailRuleRead,
        create_schema=GuardrailRuleCreate,
        update_schema=GuardrailRuleUpdate,
        read_permission="security:guardrail:read",
        write_permission="security:guardrail:write",
        summary="护栏规则",
    )
)

reviews_router = build_crud_router(
    CrudSpec(
        prefix="/content-reviews",
        tag=TAG,
        service=ContentReviewService,
        read_schema=ContentReviewRead,
        read_permission="security:review:read",
        write_permission="security:review:write",
        summary="内容审核记录",
    )
)


@reviews_router.post(
    "/{review_id}/review", response_model=ApiResponse[ContentReviewRead], summary="处理内容审核"
)
async def decide_review(
    review_id: str,
    payload: ContentReviewDecision,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("security:review:write")),
):
    service = ContentReviewService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.decide(review_id, payload.decision, user.member_id)
    return ok(ContentReviewRead.model_validate(entity))


data_policies_router = build_crud_router(
    CrudSpec(
        prefix="/data-policies",
        tag=TAG,
        service=DataPolicyService,
        read_schema=DataPolicyRead,
        create_schema=DataPolicyCreate,
        update_schema=DataPolicyUpdate,
        read_permission="security:data:read",
        write_permission="security:data:write",
        summary="数据安全与合规策略",
    )
)

risk_reports_router = build_crud_router(
    CrudSpec(
        prefix="/risk-reports",
        tag=TAG,
        service=RiskReportService,
        read_schema=RiskReportRead,
        create_schema=RiskReportCreate,
        update_schema=RiskReportUpdate,
        read_permission="security:risk:read",
        write_permission="security:risk:write",
        summary="风险评估报告",
    )
)


@risk_reports_router.post(
    "/{report_id}/publish", response_model=ApiResponse[RiskReportRead], summary="发布风险报告"
)
async def publish_risk_report(
    report_id: str,
    session: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_permission("security:risk:write")),
):
    service = RiskReportService(session, user.organization_id, cross_tenant=user.is_super_admin)
    entity = await service.publish(report_id)
    return ok(RiskReportRead.model_validate(entity))


router = APIRouter(prefix="/security", tags=[TAG])
router.include_router(guardrail_router)
router.include_router(reviews_router)
router.include_router(data_policies_router)
router.include_router(risk_reports_router)
