"""数据面专用接口。

与业务路由物理隔离，使用独立的内部凭据鉴权，不出现在对外 OpenAPI 文档中。
数据面不得直连业务数据库，所有用量经 /internal/usage 回传。
"""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.crypto import decrypt
from app.core.exceptions import UnauthorizedError
from app.core.responses import ApiResponse, ok
from app.db.session import get_db
from app.models.catalog import ModelEntry, Provider, ProviderCredential, VirtualModel
from app.models.org import Organization
from app.models.routing import FallbackPolicy, Route
from app.models.security import GuardrailRule
from app.models.traffic import CachePolicy, GatewayInstance, Quota, RateLimitRule
from app.schemas.internal import (
    ContentReviewBatch,
    ContentReviewIngestResult,
    GatewayConfigResponse,
    HeartbeatPayload,
    HeartbeatResult,
    UsageBatch,
    UsageIngestResult,
)
from app.services.alerts import AlertEvaluationService
from app.services.org import SubscriptionService
from app.services.security import ContentReviewService
from app.services.usage import UsageIngestService

router = APIRouter(prefix="/internal", tags=["数据面内部接口"], include_in_schema=False)

_CONFIG_MODELS = (Route, VirtualModel, RateLimitRule, Quota, GuardrailRule, FallbackPolicy)


async def require_internal_token(x_gateway_token: str | None = Header(default=None)) -> str:
    if not x_gateway_token or x_gateway_token != settings.internal_api_token:
        raise UnauthorizedError("内部接口凭据无效")
    return x_gateway_token


def _serialize(model, exclude: tuple[str, ...] = ()) -> dict:
    return {
        column.name: getattr(model, column.name)
        for column in model.__table__.columns
        if column.name not in exclude
    }


async def _credentials(session: AsyncSession, organization_id: str) -> list[dict]:
    """凭证快照。

    上游密钥必须随快照下发到数据面，否则数据面无法调用上游。该接口仅在内网
    可达并受内部凭据保护；生产环境建议改为单向推送或 KMS 短期凭证。
    """
    rows = (
        (
            await session.execute(
                select(ProviderCredential).where(
                    ProviderCredential.organization_id == organization_id
                )
            )
        )
        .scalars()
        .all()
    )
    result = []
    for row in rows:
        data = _serialize(row, exclude=("secret_cipher",))
        try:
            data["secret"] = decrypt(row.secret_cipher)
        except ValueError:
            data["secret"] = ""
            data["secret_error"] = "主密钥不匹配，无法解密"
        result.append(data)
    return result


async def _config_version(session: AsyncSession) -> int:
    """配置版本号取各配置表最近一次更新的时间戳。"""
    candidates = []
    for model in _CONFIG_MODELS:
        value = await session.scalar(select(func.max(model.updated_at)))
        if value is not None:
            candidates.append(value)
    if not candidates:
        return 0
    latest = max(candidates)
    if latest.tzinfo is None:
        latest = latest.replace(tzinfo=UTC)
    return int(latest.timestamp())


async def _snapshot(session: AsyncSession, organization_id: str | None) -> list[dict]:
    """构建配置快照。"""
    if organization_id:
        org_rows = (
            (await session.execute(select(Organization).where(Organization.id == organization_id)))
            .scalars()
            .all()
        )
    else:
        org_rows = (await session.execute(select(Organization))).scalars().all()

    organizations = []
    for org in org_rows:

        async def rows_of(model, expr):
            return list((await session.execute(select(model).where(expr))).scalars().all())

        organizations.append(
            {
                "organization_id": org.id,
                "virtual_models": [
                    _serialize(row)
                    for row in await rows_of(VirtualModel, VirtualModel.organization_id == org.id)
                ],
                "routes": [
                    _serialize(row) for row in await rows_of(Route, Route.organization_id == org.id)
                ],
                "fallback_policies": [
                    _serialize(row)
                    for row in await rows_of(
                        FallbackPolicy, FallbackPolicy.organization_id == org.id
                    )
                ],
                "rate_limit_rules": [
                    _serialize(row)
                    for row in await rows_of(RateLimitRule, RateLimitRule.organization_id == org.id)
                ],
                "cache_policies": [
                    _serialize(row)
                    for row in await rows_of(CachePolicy, CachePolicy.organization_id == org.id)
                ],
                "quotas": [
                    _serialize(row) for row in await rows_of(Quota, Quota.organization_id == org.id)
                ],
                "guardrail_rules": [
                    _serialize(row)
                    for row in await rows_of(GuardrailRule, GuardrailRule.organization_id == org.id)
                ],
                "providers": [
                    _serialize(row)
                    for row in await rows_of(
                        Provider,
                        (Provider.organization_id == org.id) | (Provider.organization_id.is_(None)),
                    )
                ],
                "models": [
                    _serialize(row)
                    for row in await rows_of(
                        ModelEntry,
                        (ModelEntry.organization_id == org.id)
                        | (ModelEntry.organization_id.is_(None)),
                    )
                ],
                "credentials": await _credentials(session, org.id),
            }
        )
    return organizations


@router.get(
    "/gateway-config", response_model=ApiResponse[GatewayConfigResponse], summary="拉取配置快照"
)
async def get_gateway_config(
    version: int = Query(0, description="客户端当前配置版本"),
    organization_id: str | None = Query(None),
    session: AsyncSession = Depends(get_db),
    _token: str = Depends(require_internal_token),
):
    current_version = await _config_version(session)
    if current_version <= version:
        return ok(
            GatewayConfigResponse(
                config_version=current_version,
                generated_at=datetime.now(UTC),
                organizations=[],
            )
        )
    snapshot = await _snapshot(session, organization_id)
    return ok(
        GatewayConfigResponse(
            config_version=current_version,
            generated_at=datetime.now(UTC),
            organizations=snapshot,
        )
    )


@router.post(
    "/gateway-instances/{instance_id}/heartbeat",
    response_model=ApiResponse[HeartbeatResult],
    summary="网关实例心跳",
)
async def heartbeat(
    instance_id: str,
    payload: HeartbeatPayload,
    session: AsyncSession = Depends(get_db),
    _token: str = Depends(require_internal_token),
):
    instance = (
        await session.execute(
            select(GatewayInstance).where(GatewayInstance.instance_id == instance_id)
        )
    ).scalar_one_or_none()
    if instance is None:
        instance = GatewayInstance(instance_id=instance_id, name=instance_id)
        session.add(instance)
    instance.version = payload.version
    instance.status = payload.status
    instance.config_version = payload.config_version
    instance.instance_meta = payload.metadata
    instance.last_heartbeat_at = datetime.now(UTC)
    await session.commit()
    return ok(
        HeartbeatResult(
            instance_id=instance.instance_id,
            status=instance.status,
            config_version=instance.config_version,
            heartbeat_at=instance.last_heartbeat_at,
        )
    )


@router.post("/usage", response_model=ApiResponse[UsageIngestResult], summary="批量回传用量")
async def ingest_usage(
    payload: UsageBatch,
    session: AsyncSession = Depends(get_db),
    _token: str = Depends(require_internal_token),
):
    """按 request_id 幂等入库，并同步计算成本、扣减额度。"""
    accepted, duplicated = await UsageIngestService(session).ingest(payload.items)
    return ok(UsageIngestResult(accepted=accepted, duplicated=duplicated))


@router.post(
    "/content-reviews",
    response_model=ApiResponse[ContentReviewIngestResult],
    summary="批量回传内容审核结果",
)
async def ingest_content_reviews(
    payload: ContentReviewBatch,
    session: AsyncSession = Depends(get_db),
    _token: str = Depends(require_internal_token),
):
    """数据面回传护栏/内容审核结果，按 request_id + 阶段 + 来源幂等去重。"""
    accepted, duplicated = await ContentReviewService(session).ingest(
        [item.model_dump() for item in payload.items]
    )
    return ok(ContentReviewIngestResult(accepted=accepted, duplicated=duplicated))


@router.post("/subscription-check", response_model=ApiResponse[dict], summary="订阅生命周期巡检")
async def check_subscriptions(
    session: AsyncSession = Depends(get_db),
    _token: str = Depends(require_internal_token),
):
    """巡检到期订阅：置为过期并对临近到期订阅发续费提醒。供定时任务调用。"""
    result = await SubscriptionService(session).check_renewals()
    return ok(result)


@router.post("/alert-evaluation", response_model=ApiResponse[dict], summary="触发告警规则求值")
async def trigger_alert_evaluation(
    organization_id: str | None = Query(None),
    session: AsyncSession = Depends(get_db),
    _token: str = Depends(require_internal_token),
):
    """按告警规则求值并产生告警。供定时任务调用。"""
    created = await AlertEvaluationService(session).evaluate_all(organization_id)
    return ok({"created": len(created), "alerts": [alert.id for alert in created]})
