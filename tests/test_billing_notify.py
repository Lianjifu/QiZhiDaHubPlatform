"""账单与站内通知测试。

覆盖：内容审核回传入库、订阅到期巡检与续费提醒、按用量生成发票、通知收件箱。
"""

from datetime import UTC, date, datetime, timedelta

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


async def _demo_plan(session):
    from app.models.org import Plan

    return (await session.execute(select(Plan))).scalars().first()


async def test_content_review_ingest_is_idempotent(client, session):
    from app.models.security import ContentReview

    org = await _demo_org(session)
    payload = {
        "items": [
            {
                "organization_id": org.id,
                "request_id": "cr-1",
                "stage": "pre",
                "source_type": "prompt",
                "risk_category": "prompt_injection",
                "risk_level": "high",
                "action": "block",
            }
        ]
    }
    response = await client.post(
        "/internal/content-reviews", json=payload, headers=await _internal_headers()
    )
    assert response.status_code == 200, response.text
    assert response.json()["data"]["accepted"] == 1

    # 同 request_id + 阶段 + 来源 重复回传被去重
    again = await client.post(
        "/internal/content-reviews", json=payload, headers=await _internal_headers()
    )
    assert again.json()["data"]["duplicated"] == 1

    reviews = (await session.execute(select(ContentReview))).scalars().all()
    assert len(reviews) == 1
    # 被拦截的记录进入人工审核队列
    assert reviews[0].review_status == "pending"
    assert reviews[0].action == "block"


async def test_content_review_visible_in_api(client, auth_headers):
    response = await client.get("/api/v1/security/content-reviews", headers=auth_headers)
    assert response.status_code == 200, response.text
    assert response.json()["data"]["total"] == 0


async def test_content_review_ingest_requires_token(client):
    response = await client.post("/internal/content-reviews", json={"items": []})
    assert response.status_code == 401


async def test_subscription_check_expires_and_reminds(client, session):
    from app.models.org import Subscription

    org = await _demo_org(session)
    plan = await _demo_plan(session)
    now = datetime.now(UTC)
    session.add_all(
        [
            Subscription(
                organization_id=org.id,
                plan_id=plan.id,
                status="active",
                billing_cycle="monthly",
                start_at=now - timedelta(days=30),
                end_at=now - timedelta(days=1),
                auto_renew=False,
                renew_remind_days=7,
            ),
            Subscription(
                organization_id=org.id,
                plan_id=plan.id,
                status="active",
                billing_cycle="monthly",
                start_at=now - timedelta(days=28),
                end_at=now + timedelta(days=3),
                auto_renew=False,
                renew_remind_days=7,
            ),
        ]
    )
    await session.commit()

    response = await client.post("/internal/subscription-check", headers=await _internal_headers())
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["expired"] == 1
    assert data["reminded"] == 1

    subscriptions = (await session.execute(select(Subscription))).scalars().all()
    assert {row.status for row in subscriptions} == {"expired", "active"}

    # 提醒落进站内通知
    inbox = await client.get("/api/v1/support/notifications", headers=await _auth(client))
    assert inbox.status_code == 200, inbox.text
    titles = [item["title"] for item in inbox.json()["data"]["items"]]
    assert "订阅即将到期" in titles
    assert "订阅已到期" in titles


async def _auth(client) -> dict[str, str]:
    from app.core.config import settings

    response = await client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": settings.super_admin_password},
    )
    token = response.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


async def test_invoice_generated_from_usage(client, session):
    from app.models.observability import CostRecord
    from app.models.org import Subscription

    org = await _demo_org(session)
    plan = await _demo_plan(session)
    now = datetime.now(UTC)
    subscription = Subscription(
        organization_id=org.id,
        plan_id=plan.id,
        status="active",
        billing_cycle="monthly",
        start_at=now - timedelta(days=10),
        end_at=now + timedelta(days=20),
        auto_renew=False,
        renew_remind_days=7,
    )
    session.add(subscription)
    session.add_all(
        [
            CostRecord(
                organization_id=org.id,
                cost_type="token",
                quantity=1000,
                unit="token",
                unit_price=0.01,
                amount=1.5,
                currency="CNY",
                stat_date=date.today(),
                billing_status="unbilled",
            ),
            CostRecord(
                organization_id=org.id,
                cost_type="token",
                quantity=1000,
                unit="token",
                unit_price=0.01,
                amount=2.5,
                currency="CNY",
                stat_date=date.today(),
                billing_status="unbilled",
            ),
        ]
    )
    await session.commit()

    headers = await _auth(client)
    response = await client.post(
        "/api/v1/org/invoices/generate-from-usage",
        json={
            "period_start": str(date.today() - timedelta(days=1)),
            "period_end": str(date.today() + timedelta(days=1)),
            "tax_rate": 0.1,
        },
        headers=headers,
    )
    assert response.status_code == 200, response.text
    invoice = response.json()["data"]
    assert invoice["status"] == "draft"
    assert abs(invoice["amount"] - 4.0) < 1e-6
    assert abs(invoice["tax_amount"] - 0.4) < 1e-6
    assert abs(invoice["total_amount"] - 4.4) < 1e-6

    # 成本记录被标记为已出账并挂到发票上
    records = (
        (await session.execute(select(CostRecord).where(CostRecord.billing_status == "billed")))
        .scalars()
        .all()
    )
    assert len(records) == 2
    assert all(row.invoice_id == invoice["id"] for row in records)


async def test_notification_inbox_read_flow(client, session):
    from app.models.support import Notification

    org = await _demo_org(session)
    session.add(
        Notification(
            organization_id=org.id,
            category="announcement",
            level="info",
            title="测试通知",
            content="正文",
        )
    )
    await session.commit()

    headers = await _auth(client)
    listing = await client.get("/api/v1/support/notifications", headers=headers)
    assert listing.status_code == 200, listing.text
    items = listing.json()["data"]["items"]
    assert items[0]["title"] == "测试通知"
    notification_id = items[0]["id"]

    count = await client.get("/api/v1/support/notifications/unread-count", headers=headers)
    assert count.json()["data"]["count"] == 1

    marked = await client.post(
        f"/api/v1/support/notifications/{notification_id}/read", headers=headers
    )
    assert marked.status_code == 200
    assert marked.json()["data"]["is_read"] is True

    count = await client.get("/api/v1/support/notifications/unread-count", headers=headers)
    assert count.json()["data"]["count"] == 0
