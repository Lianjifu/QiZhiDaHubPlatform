"""增删改查往返与报错处理测试。

覆盖两类断言：

1. **CRUD 往返**——十个域里各挑一个代表资源，走「创建 → 读取 → 更新 →
   再读校验 → 删除 → 再读 404」，确认写操作真的落库、读操作真的取回。
2. **报错矩阵**——404 / 409 / 422 / 403 / 400 两类：

   - 通用错误（不存在、唯一冲突、缺字段、越界、无权限、跨租户）
   - 业务错误（变更管控拦截、状态机非法流转）
"""

from datetime import datetime

import pytest
from sqlalchemy import select

pytestmark = pytest.mark.asyncio

# --------------------------------------------------------------------------
# CRUD 往返样本：覆盖十个业务域
# --------------------------------------------------------------------------


def _case(path, payload, update, changed_field, expected):
    return {
        "path": path,
        "payload": payload,
        "update": update,
        "changed_field": changed_field,
        "expected": expected,
    }


CRUD_CASES = [
    # 模型资源
    _case(
        "/api/v1/catalog/providers",
        {
            "code": "case-provider",
            "name": "用例厂商",
            "provider_type": "openai",
            "base_url": "https://api.example.com/v1",
        },
        {"name": "用例厂商（已更新）"},
        "name",
        "用例厂商（已更新）",
    ),
    # 路由策略
    _case(
        "/api/v1/routing/fallback-policies",
        {"name": "用例降级", "code": "case-fallback"},
        {"max_retries": 5},
        "max_retries",
        5,
    ),
    # 流量管控
    _case(
        "/api/v1/traffic/cache-policies",
        {"name": "用例缓存"},
        {"ttl_seconds": 60},
        "ttl_seconds",
        60,
    ),
    # 安全合规
    _case(
        "/api/v1/security/guardrail-rules",
        {"name": "用例护栏", "code": "case-guard", "rule_type": "keyword"},
        {"action": "block"},
        "action",
        "block",
    ),
    # 组织与账户
    _case(
        "/api/v1/org/departments",
        {"name": "用例部门", "code": "case-dept"},
        {"name": "用例部门（已更新）"},
        "name",
        "用例部门（已更新）",
    ),
    _case(
        "/api/v1/org/plans",
        {"code": "case-plan", "name": "用例套餐"},
        {"price_monthly": 128.0},
        "price_monthly",
        128.0,
    ),
    # 平台设置
    _case(
        "/api/v1/system/notify-channels",
        {"name": "用例通知渠道", "channel_type": "webhook"},
        {"name": "用例通知渠道（已更新）"},
        "name",
        "用例通知渠道（已更新）",
    ),
    # 运营支持
    _case(
        "/api/v1/support/tickets",
        {"title": "用例工单"},
        {"priority": "high"},
        "priority",
        "high",
    ),
]


@pytest.mark.parametrize("case", CRUD_CASES, ids=lambda c: c["path"])
async def test_crud_round_trip(client, auth_headers, case):
    """创建 → 读取 → 更新 → 再读 → 删除 → 再读 404。"""
    path = case["path"]

    created = await client.post(path, headers=auth_headers, json=case["payload"])
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["code"] == 0
    item_id = body["data"]["id"]
    assert item_id

    fetched = await client.get(f"{path}/{item_id}", headers=auth_headers)
    assert fetched.status_code == 200, fetched.text
    assert fetched.json()["data"]["id"] == item_id

    updated = await client.put(f"{path}/{item_id}", headers=auth_headers, json=case["update"])
    assert updated.status_code == 200, updated.text
    assert updated.json()["data"][case["changed_field"]] == case["expected"]

    reread = await client.get(f"{path}/{item_id}", headers=auth_headers)
    assert reread.status_code == 200, reread.text
    assert reread.json()["data"][case["changed_field"]] == case["expected"]

    deleted = await client.delete(f"{path}/{item_id}", headers=auth_headers)
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["data"]["id"] == item_id

    gone = await client.get(f"{path}/{item_id}", headers=auth_headers)
    assert gone.status_code == 404, gone.text
    assert gone.json()["code"] == 10400


# --------------------------------------------------------------------------
# 通用报错
# --------------------------------------------------------------------------


async def test_get_missing_resource_returns_404(client, auth_headers):
    response = await client.get("/api/v1/catalog/providers/does-not-exist", headers=auth_headers)
    assert response.status_code == 404
    body = response.json()
    assert body["code"] == 10400
    assert body["data"] is None


async def test_duplicate_unique_key_returns_409(client, auth_headers):
    payload = {
        "code": "dup-provider",
        "name": "重复厂商",
        "provider_type": "openai",
        "base_url": "https://api.example.com/v1",
    }
    first = await client.post("/api/v1/catalog/providers", headers=auth_headers, json=payload)
    assert first.status_code == 201, first.text

    second = await client.post("/api/v1/catalog/providers", headers=auth_headers, json=payload)
    assert second.status_code == 409, second.text
    body = second.json()
    assert body["code"] == 10409


async def test_missing_required_field_returns_422(client, auth_headers):
    response = await client.post(
        "/api/v1/catalog/providers", headers=auth_headers, json={"name": "缺字段"}
    )
    assert response.status_code == 422, response.text
    body = response.json()
    assert body["code"] == 10001
    # 校验失败时 data 里带字段级错误列表
    assert body["data"]["errors"]


async def test_out_of_range_value_returns_422(client, auth_headers, session):
    from app.models.org import Organization

    org = (
        await session.execute(select(Organization).where(Organization.code == "demo"))
    ).scalar_one()
    response = await client.post(
        "/api/v1/traffic/quotas",
        headers=auth_headers,
        json={
            "target_type": "organization",
            "target_id": org.id,
            "quota_type": "tokens",
            "limit_value": -1,
        },
    )
    assert response.status_code == 422, response.text
    assert response.json()["code"] == 10001


async def test_gray_release_percent_out_of_range_returns_422(client, auth_headers, session):
    from app.models.catalog import ModelEntry, Provider
    from app.models.routing import Route

    provider = (
        await session.execute(select(Provider).where(Provider.code == "openai"))
    ).scalar_one()
    model = ModelEntry(
        organization_id=None,
        provider_id=provider.id,
        model_code="gpt-range-case",
        display_name="区间用例模型",
    )
    session.add(model)
    route = Route(name="区间用例路由", code="case-range-route", target_ids=[])
    session.add(route)
    await session.commit()

    response = await client.post(
        "/api/v1/routing/gray-releases",
        headers=auth_headers,
        json={
            "name": "区间用例灰度",
            "route_id": route.id,
            "target_model_id": model.id,
            "traffic_percent": 150,
        },
    )
    assert response.status_code == 422, response.text
    assert response.json()["code"] == 10001


async def test_member_without_permission_gets_403(client, session):
    """普通成员访问写接口被拒。"""
    from app.core.security import hash_password
    from app.models.org import Member, MemberRole, Organization, Role

    org = (
        await session.execute(select(Organization).where(Organization.code == "demo"))
    ).scalar_one()
    roles = {row.code: row for row in (await session.execute(select(Role))).scalars().all()}
    member = Member(
        organization_id=org.id,
        username="case_member",
        email="case_member@tenant.test",
        password_hash=hash_password("Passw0rd!2026"),
        display_name="用例成员",
        status="active",
    )
    session.add(member)
    await session.flush()
    session.add(MemberRole(member_id=member.id, role_id=roles["member"].id))
    await session.commit()

    login = await client.post(
        "/api/v1/auth/login", json={"username": "case_member", "password": "Passw0rd!2026"}
    )
    assert login.status_code == 200, login.text
    headers = {"Authorization": f"Bearer {login.json()['data']['access_token']}"}

    forbidden = await client.post(
        "/api/v1/catalog/providers",
        headers=headers,
        json={
            "code": "case-403",
            "name": "越权厂商",
            "provider_type": "openai",
            "base_url": "https://api.example.com/v1",
        },
    )
    assert forbidden.status_code == 403, forbidden.text
    assert forbidden.json()["code"] == 49002


async def test_cross_tenant_read_returns_404(client, session, auth_headers):
    """另一个租户读不到本租户的资源。"""
    from app.core.security import hash_password
    from app.models.org import Member, MemberRole, Role

    created = await client.post(
        "/api/v1/catalog/providers",
        headers=auth_headers,
        json={
            "code": "case-tenant-provider",
            "name": "租户隔离厂商",
            "provider_type": "openai",
            "base_url": "https://api.example.com/v1",
        },
    )
    assert created.status_code == 201, created.text
    provider_id = created.json()["data"]["id"]

    org_b = await client.post(
        "/api/v1/org/organizations",
        headers=auth_headers,
        json={"name": "用例组织B", "code": "case-org-b"},
    )
    assert org_b.status_code == 201, org_b.text
    org_b_id = org_b.json()["data"]["id"]

    roles = {row.code: row for row in (await session.execute(select(Role))).scalars().all()}
    member = Member(
        organization_id=org_b_id,
        username="case_b_admin",
        email="case_b_admin@tenant.test",
        password_hash=hash_password("Passw0rd!2026"),
        display_name="B 组织管理员",
        status="active",
    )
    session.add(member)
    await session.flush()
    session.add(MemberRole(member_id=member.id, role_id=roles["org_admin"].id))
    await session.commit()

    login = await client.post(
        "/api/v1/auth/login", json={"username": "case_b_admin", "password": "Passw0rd!2026"}
    )
    assert login.status_code == 200, login.text
    headers = {"Authorization": f"Bearer {login.json()['data']['access_token']}"}

    cross = await client.get(f"/api/v1/catalog/providers/{provider_id}", headers=headers)
    assert cross.status_code == 404, cross.text
    assert cross.json()["code"] == 10400


# --------------------------------------------------------------------------
# 变更管控：受控资源只能通过变更申请修改
# --------------------------------------------------------------------------


async def test_change_controlled_resource_rejects_direct_update(client, auth_headers, session):
    """路由、配额、凭证、密钥的直接修改被变更管控拦下。"""
    from app.models.catalog import Provider
    from app.models.org import Organization

    route = await client.post(
        "/api/v1/routing/routes",
        headers=auth_headers,
        json={"name": "受控路由", "code": "case-controlled-route", "target_ids": []},
    )
    assert route.status_code == 201, route.text
    route_id = route.json()["data"]["id"]

    response = await client.put(
        f"/api/v1/routing/routes/{route_id}", headers=auth_headers, json={"name": "改名"}
    )
    assert response.status_code == 400, response.text
    body = response.json()
    assert body["code"] == 10002
    assert "变更管控" in body["message"]

    org = (
        await session.execute(select(Organization).where(Organization.code == "demo"))
    ).scalar_one()
    quota = await client.post(
        "/api/v1/traffic/quotas",
        headers=auth_headers,
        json={
            "target_type": "organization",
            "target_id": org.id,
            "quota_type": "tokens",
            "limit_value": 1000,
        },
    )
    assert quota.status_code == 201, quota.text
    quota_response = await client.put(
        f"/api/v1/traffic/quotas/{quota.json()['data']['id']}",
        headers=auth_headers,
        json={"limit_value": 2000},
    )
    assert quota_response.status_code == 400, quota_response.text
    assert quota_response.json()["code"] == 10002

    provider = (
        await session.execute(select(Provider).where(Provider.code == "openai"))
    ).scalar_one()
    credential = await client.post(
        "/api/v1/catalog/provider-credentials",
        headers=auth_headers,
        json={"provider_id": provider.id, "name": "受控凭证", "secret": "sk-case-secret"},
    )
    assert credential.status_code == 201, credential.text
    credential_response = await client.put(
        f"/api/v1/catalog/provider-credentials/{credential.json()['data']['id']}",
        headers=auth_headers,
        json={"name": "受控凭证改名"},
    )
    assert credential_response.status_code == 400, credential_response.text
    assert credential_response.json()["code"] == 10002

    api_key = await client.post(
        "/api/v1/system/api-keys",
        headers=auth_headers,
        json={"name": "受控密钥", "scopes": ["model:invoke"]},
    )
    assert api_key.status_code == 201, api_key.text
    key_response = await client.put(
        f"/api/v1/system/api-keys/{api_key.json()['data']['id']}",
        headers=auth_headers,
        json={"name": "受控密钥改名"},
    )
    assert key_response.status_code == 400, key_response.text
    assert key_response.json()["code"] == 10002


# --------------------------------------------------------------------------
# 状态机：非法流转
# --------------------------------------------------------------------------


async def test_change_request_approve_requires_pending(client, auth_headers):
    created = await client.post(
        "/api/v1/audit/change-requests",
        headers=auth_headers,
        json={
            "change_type": "route",
            "title": "用例变更申请",
            "reason": "走查用",
            "resource_type": "route",
        },
    )
    assert created.status_code == 201, created.text
    change_id = created.json()["data"]["id"]
    assert created.json()["data"]["status"] == "pending"

    first = await client.post(
        f"/api/v1/audit/change-requests/{change_id}/approve",
        headers=auth_headers,
        json={"comment": "用例审批"},
    )
    assert first.status_code == 200, first.text
    assert first.json()["data"]["status"] == "approved"

    response = await client.post(
        f"/api/v1/audit/change-requests/{change_id}/approve",
        headers=auth_headers,
        json={"comment": "重复审批"},
    )
    assert response.status_code == 400, response.text
    body = response.json()
    assert body["code"] == 10002
    assert "待审批" in body["message"]


async def test_invoice_issue_requires_draft(client, auth_headers, session):
    from app.models.org import Organization, Plan, Subscription

    org = (
        await session.execute(select(Organization).where(Organization.code == "demo"))
    ).scalar_one()
    plan = (await session.execute(select(Plan).where(Plan.code == "standard"))).scalar_one()
    subscription = Subscription(
        organization_id=org.id,
        plan_id=plan.id,
        status="active",
        billing_cycle="monthly",
        start_at=datetime(2026, 1, 1),
        end_at=datetime(2026, 2, 1),
    )
    session.add(subscription)
    await session.commit()

    created = await client.post(
        "/api/v1/org/invoices",
        headers=auth_headers,
        json={
            "subscription_id": subscription.id,
            "amount": 100.0,
            "tax_amount": 6.0,
            "period_start": "2026-01-01T00:00:00",
            "period_end": "2026-01-31T00:00:00",
        },
    )
    assert created.status_code == 201, created.text
    invoice_id = created.json()["data"]["id"]

    issued = await client.post(f"/api/v1/org/invoices/{invoice_id}/issue", headers=auth_headers)
    assert issued.status_code == 200, issued.text
    assert issued.json()["data"]["status"] == "issued"

    again = await client.post(f"/api/v1/org/invoices/{invoice_id}/issue", headers=auth_headers)
    assert again.status_code == 400, again.text
    assert again.json()["code"] == 10002


async def test_alert_ack_requires_open(client, auth_headers, session):
    from app.models.org import Organization
    from app.models.overview import Alert
    from app.models.system import AlertRule

    org = (
        await session.execute(select(Organization).where(Organization.code == "demo"))
    ).scalar_one()
    rule = AlertRule(
        organization_id=org.id,
        name="用例告警规则",
        metric="error_rate",
        comparator="gt",
        threshold=0.1,
        duration_seconds=300,
        severity="warning",
    )
    session.add(rule)
    await session.flush()
    alert = Alert(
        organization_id=org.id,
        rule_id=rule.id,
        alert_type="error_rate",
        severity="warning",
        title="用例告警",
        status="resolved",
        fingerprint="case-alert-fingerprint",
        triggered_at=datetime(2026, 1, 1, 12, 0, 0),
    )
    session.add(alert)
    await session.commit()

    response = await client.post(
        f"/api/v1/overview/alerts/{alert.id}/ack",
        headers=auth_headers,
        json={"comment": "用例确认"},
    )
    assert response.status_code == 400, response.text
    assert response.json()["code"] == 10002


async def test_virtual_model_publish_requires_default_route(client, auth_headers):
    created = await client.post(
        "/api/v1/catalog/virtual-models",
        headers=auth_headers,
        json={"code": "case-virtual", "display_name": "用例虚拟模型"},
    )
    assert created.status_code == 201, created.text
    virtual_id = created.json()["data"]["id"]

    response = await client.post(
        f"/api/v1/catalog/virtual-models/{virtual_id}/publish", headers=auth_headers
    )
    assert response.status_code == 400, response.text
    body = response.json()
    assert body["code"] == 10002
    assert "路由" in body["message"]


async def test_content_review_handle_requires_pending(client, auth_headers, session):
    from app.models.org import Organization
    from app.models.security import ContentReview

    org = (
        await session.execute(select(Organization).where(Organization.code == "demo"))
    ).scalar_one()
    review = ContentReview(
        organization_id=org.id,
        source_type="prompt",
        request_id="case-review-request",
        stage="post",
        risk_category="pii",
        risk_level="medium",
        action="mask",
        review_status="approved",
    )
    session.add(review)
    await session.commit()

    response = await client.post(
        f"/api/v1/security/content-reviews/{review.id}/review",
        headers=auth_headers,
        json={"decision": "approved", "comment": "用例处理"},
    )
    assert response.status_code == 400, response.text
    assert response.json()["code"] == 10002
