"""端到端流程测试。

覆盖用量入库（成本 + 配额）、告警规则求值、变更审批闭环、成员邀请。
"""

import pytest
from sqlalchemy import select

pytestmark = pytest.mark.asyncio


async def _demo_org(session):
    from app.models.org import Organization

    return (
        await session.execute(select(Organization).where(Organization.code == "demo"))
    ).scalar_one()


async def _internal_headers():
    from app.core.config import settings

    return {"X-Gateway-Token": settings.internal_api_token}


async def test_usage_ingest_computes_cost_and_deducts_quota(client, session):
    from app.models.catalog import ModelEntry, Provider
    from app.models.observability import CostRecord
    from app.models.traffic import Quota

    org = await _demo_org(session)
    provider = (
        await session.execute(select(Provider).where(Provider.code == "openai"))
    ).scalar_one()
    model = ModelEntry(
        organization_id=None,
        provider_id=provider.id,
        model_code="gpt-test",
        display_name="测试模型",
        input_price_per_1k=0.01,
        output_price_per_1k=0.02,
        currency="CNY",
    )
    session.add(model)
    quota = Quota(
        organization_id=org.id,
        target_type="organization",
        target_id=org.id,
        quota_type="tokens",
        limit_value=100000,
        used_value=0,
        reset_cycle="monthly",
        overage_policy="notify",
    )
    session.add(quota)
    await session.commit()

    payload = {
        "items": [
            {
                "request_id": "req-cost-1",
                "organization_id": org.id,
                "model_id": model.id,
                "status_code": 200,
                "latency_ms": 150,
                "prompt_tokens": 1000,
                "completion_tokens": 500,
                "total_tokens": 1500,
            }
        ]
    }
    response = await client.post("/internal/usage", json=payload, headers=await _internal_headers())
    assert response.status_code == 200, response.text
    assert response.json()["data"]["accepted"] == 1

    costs = (await session.execute(select(CostRecord))).scalars().all()
    assert len(costs) == 1
    # 1000/1000*0.01 + 500/1000*0.02 = 0.02
    assert abs(costs[0].amount - 0.02) < 1e-6

    await session.refresh(quota)
    assert quota.used_value == 1500


async def test_alert_rule_produces_alert(client, auth_headers, session):
    from app.models.overview import Alert

    org = await _demo_org(session)
    payload = {
        "items": [
            {
                "request_id": "req-fail-1",
                "organization_id": org.id,
                "status_code": 500,
                "latency_ms": 80,
                "total_tokens": 10,
            }
        ]
    }
    await client.post("/internal/usage", json=payload, headers=await _internal_headers())

    rule = await client.post(
        "/api/v1/system/alert-rules",
        headers=auth_headers,
        json={
            "name": "错误率过高",
            "metric": "error_rate",
            "comparator": "gt",
            "threshold": 0.5,
            "duration_seconds": 300,
            "severity": "critical",
        },
    )
    assert rule.status_code == 201, rule.text

    evaluation = await client.post("/internal/alert-evaluation", headers=await _internal_headers())
    assert evaluation.status_code == 200, evaluation.text
    assert evaluation.json()["data"]["created"] == 1

    alerts = (await session.execute(select(Alert))).scalars().all()
    assert len(alerts) == 1
    assert alerts[0].alert_type == "error_rate"
    assert alerts[0].severity == "critical"

    # 同一时间桶内重复求值不应产生重复告警
    again = await client.post("/internal/alert-evaluation", headers=await _internal_headers())
    assert again.json()["data"]["created"] == 0


async def test_change_request_approval_applies(client, auth_headers):
    route = await client.post(
        "/api/v1/routing/routes",
        headers=auth_headers,
        json={
            "name": "原始路由",
            "code": "route-for-change",
            "target_ids": [],
        },
    )
    assert route.status_code == 201, route.text
    route_id = route.json()["data"]["id"]

    submitted = await client.post(
        "/api/v1/audit/change-requests",
        headers=auth_headers,
        json={
            "change_type": "route",
            "title": "调整路由名称",
            "reason": "命名规范调整",
            "resource_type": "routes",
            "resource_id": route_id,
            "before_snapshot": {"name": "原始路由"},
            "after_snapshot": {"name": "规范化路由"},
        },
    )
    assert submitted.status_code == 201, submitted.text
    change_id = submitted.json()["data"]["id"]
    assert submitted.json()["data"]["status"] == "pending"

    approved = await client.post(
        f"/api/v1/audit/change-requests/{change_id}/approve",
        headers=auth_headers,
        json={"comment": "同意"},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["data"]["status"] == "approved"

    applied = await client.post(
        f"/api/v1/audit/change-requests/{change_id}/apply", headers=auth_headers
    )
    assert applied.status_code == 200, applied.text
    assert applied.json()["data"]["status"] == "applied"

    detail = await client.get(f"/api/v1/routing/routes/{route_id}", headers=auth_headers)
    assert detail.status_code == 200
    assert detail.json()["data"]["name"] == "规范化路由"

    reverted = await client.post(
        f"/api/v1/audit/change-requests/{change_id}/revert", headers=auth_headers
    )
    assert reverted.status_code == 200, reverted.text
    assert reverted.json()["data"]["status"] == "reverted"

    after = await client.get(f"/api/v1/routing/routes/{route_id}", headers=auth_headers)
    assert after.json()["data"]["name"] == "原始路由"


async def test_change_control_blocks_direct_update(client, auth_headers, monkeypatch):
    """受管控资源的修改只能走变更审批流程。"""
    from app.core.config import settings

    route = await client.post(
        "/api/v1/routing/routes",
        headers=auth_headers,
        json={"name": "受控路由", "code": "controlled-route", "target_ids": []},
    )
    assert route.status_code == 201, route.text
    route_id = route.json()["data"]["id"]

    # 未开启管控时可以直接改
    monkeypatch.setattr(settings, "change_approval_resources", [])
    direct = await client.put(
        f"/api/v1/routing/routes/{route_id}",
        headers=auth_headers,
        json={"name": "直接修改"},
    )
    assert direct.status_code == 200, direct.text

    monkeypatch.setattr(settings, "change_approval_resources", ["route"])

    blocked = await client.put(
        f"/api/v1/routing/routes/{route_id}",
        headers=auth_headers,
        json={"name": "绕过审批"},
    )
    assert blocked.status_code == 400, blocked.text
    assert "变更" in blocked.json()["message"]

    blocked_delete = await client.delete(f"/api/v1/routing/routes/{route_id}", headers=auth_headers)
    assert blocked_delete.status_code == 400, blocked_delete.text

    # 走审批流程可以改
    submitted = await client.post(
        "/api/v1/audit/change-requests",
        headers=auth_headers,
        json={
            "change_type": "route",
            "title": "受控改名",
            "resource_type": "routes",
            "resource_id": route_id,
            "before_snapshot": {"name": "直接修改"},
            "after_snapshot": {"name": "审批后修改"},
        },
    )
    assert submitted.status_code == 201, submitted.text
    change_id = submitted.json()["data"]["id"]

    await client.post(
        f"/api/v1/audit/change-requests/{change_id}/approve", headers=auth_headers, json={}
    )
    applied = await client.post(
        f"/api/v1/audit/change-requests/{change_id}/apply", headers=auth_headers
    )
    assert applied.status_code == 200, applied.text

    detail = await client.get(f"/api/v1/routing/routes/{route_id}", headers=auth_headers)
    assert detail.json()["data"]["name"] == "审批后修改"


async def test_invite_member_returns_initial_password(client, auth_headers):
    response = await client.post(
        "/api/v1/org/members/invite",
        headers=auth_headers,
        json={"email": "newcomer@example.com", "display_name": "新同学"},
    )
    assert response.status_code == 201, response.text
    data = response.json()["data"]
    assert data["initial_password"]
    assert data["email"] == "newcomer@example.com"
    assert data["username"].startswith("newcomer")


async def test_change_password_invalidates_existing_token(client, auth_headers):
    from app.core.config import settings

    me = await client.get("/api/v1/auth/me", headers=auth_headers)
    assert me.status_code == 200

    changed = await client.post(
        "/api/v1/auth/change-password",
        headers=auth_headers,
        json={
            "old_password": settings.super_admin_password,
            "new_password": "NewAdminPassword123",
        },
    )
    assert changed.status_code == 200, changed.text

    stale = await client.get("/api/v1/auth/me", headers=auth_headers)
    assert stale.status_code == 401
    assert stale.json()["code"] == 49001

    login = await client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "NewAdminPassword123"},
    )
    assert login.status_code == 200, login.text


async def test_change_control_scope_and_revocation_exemptions(client, auth_headers):
    """管控默认开启；吊销类操作始终放行。"""
    from app.core.config import settings

    assert settings.change_approval_resources == ["route", "quota", "credential", "apikey"]

    me = await client.get("/api/v1/auth/me", headers=auth_headers)
    org_id = me.json()["data"]["member"]["organization_id"]

    # 厂商凭证：修改受管控，吊销放行
    provider = await client.post(
        "/api/v1/catalog/providers",
        headers=auth_headers,
        json={
            "code": "controlled-vendor",
            "name": "受控厂商",
            "provider_type": "custom",
            "base_url": "https://controlled.example.com/v1",
        },
    )
    assert provider.status_code == 201, provider.text
    credential = await client.post(
        "/api/v1/catalog/provider-credentials",
        headers=auth_headers,
        json={
            "provider_id": provider.json()["data"]["id"],
            "name": "受控凭证",
            "secret": "sk-controlled-1234",
        },
    )
    assert credential.status_code == 201, credential.text
    credential_id = credential.json()["data"]["id"]

    blocked = await client.put(
        f"/api/v1/catalog/provider-credentials/{credential_id}",
        headers=auth_headers,
        json={"name": "直接改名"},
    )
    assert blocked.status_code == 400, blocked.text
    assert "变更" in blocked.json()["message"]

    revoked = await client.delete(
        f"/api/v1/catalog/provider-credentials/{credential_id}", headers=auth_headers
    )
    assert revoked.status_code == 200, revoked.text

    # 开放平台密钥：修改受管控，吊销放行
    api_key = await client.post(
        "/api/v1/system/api-keys", headers=auth_headers, json={"name": "受控密钥"}
    )
    assert api_key.status_code == 201, api_key.text
    key_id = api_key.json()["data"]["id"]

    blocked_key = await client.put(
        f"/api/v1/system/api-keys/{key_id}", headers=auth_headers, json={"name": "直接改名"}
    )
    assert blocked_key.status_code == 400, blocked_key.text

    revoked_key = await client.delete(f"/api/v1/system/api-keys/{key_id}", headers=auth_headers)
    assert revoked_key.status_code == 200, revoked_key.text

    # 算力额度：修改与删除都受管控
    quota = await client.post(
        "/api/v1/traffic/quotas",
        headers=auth_headers,
        json={
            "target_type": "organization",
            "target_id": org_id,
            "quota_type": "tokens",
            "limit_value": 1000,
        },
    )
    assert quota.status_code == 201, quota.text
    quota_id = quota.json()["data"]["id"]

    blocked_quota = await client.put(
        f"/api/v1/traffic/quotas/{quota_id}", headers=auth_headers, json={"limit_value": 10}
    )
    assert blocked_quota.status_code == 400, blocked_quota.text

    blocked_quota_delete = await client.delete(
        f"/api/v1/traffic/quotas/{quota_id}", headers=auth_headers
    )
    assert blocked_quota_delete.status_code == 400, blocked_quota_delete.text


async def test_credential_secret_rotation_through_approval(client, auth_headers):
    """凭证密钥通过审批流轮换，落库仍是密文。"""
    provider = await client.post(
        "/api/v1/catalog/providers",
        headers=auth_headers,
        json={
            "code": "rotate-vendor",
            "name": "轮换厂商",
            "provider_type": "custom",
            "base_url": "https://rotate.example.com/v1",
        },
    )
    assert provider.status_code == 201, provider.text
    credential = await client.post(
        "/api/v1/catalog/provider-credentials",
        headers=auth_headers,
        json={
            "provider_id": provider.json()["data"]["id"],
            "name": "轮换凭证",
            "secret": "sk-old-secret-0001",
        },
    )
    assert credential.status_code == 201, credential.text
    credential_id = credential.json()["data"]["id"]

    submitted = await client.post(
        "/api/v1/audit/change-requests",
        headers=auth_headers,
        json={
            "change_type": "credential",
            "title": "轮换上游密钥",
            "resource_type": "provider-credentials",
            "resource_id": credential_id,
            "before_snapshot": {"key_prefix": credential.json()["data"]["key_prefix"]},
            "after_snapshot": {"secret": "sk-new-secret-9999"},
        },
    )
    assert submitted.status_code == 201, submitted.text
    change_id = submitted.json()["data"]["id"]

    await client.post(
        f"/api/v1/audit/change-requests/{change_id}/approve", headers=auth_headers, json={}
    )
    applied = await client.post(
        f"/api/v1/audit/change-requests/{change_id}/apply", headers=auth_headers
    )
    assert applied.status_code == 200, applied.text

    detail = await client.get(
        f"/api/v1/catalog/provider-credentials/{credential_id}", headers=auth_headers
    )
    assert detail.status_code == 200, detail.text
    assert detail.json()["data"]["key_prefix"].endswith("9999")
    assert "secret_cipher" not in detail.json()["data"]


async def test_duplicate_plan_code_returns_conflict(client, auth_headers):
    """唯一约束冲突必须返回 409，不能漏成 500。"""
    payload = {"code": "dup-plan", "name": "重复套餐", "price_monthly": 100.0}
    first = await client.post("/api/v1/org/plans", json=payload, headers=auth_headers)
    assert first.status_code == 201, first.text

    second = await client.post("/api/v1/org/plans", json=payload, headers=auth_headers)
    assert second.status_code == 409, second.text
    body = second.json()
    assert body["code"] == 10409
    assert body["data"] is None


async def test_calls_metric_series_is_populated(client, session, auth_headers):
    """调用量指标的时序序列不能是空数组（前端趋势图依赖它）。"""
    from app.models.observability import RequestLog
    from app.models.org import Organization

    org = (
        await session.execute(select(Organization).where(Organization.code == "demo"))
    ).scalar_one()
    session.add(
        RequestLog(
            organization_id=org.id,
            request_id="metric-series-1",
            status_code=200,
            latency_ms=120,
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150,
        )
    )
    await session.commit()

    response = await client.get("/api/v1/observability/metrics/calls?days=7", headers=auth_headers)
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["total_requests"] >= 1
    assert data["series"], "调用量指标的时序序列不应为空"
    assert {"date", "value"} <= set(data["series"][0].keys())
