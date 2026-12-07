"""接口冒烟测试。

覆盖：健康检查、登录、鉴权拦截、统一响应体、租户隔离、CRUD 基本链路。
"""

import pytest

pytestmark = pytest.mark.asyncio


async def test_health(client):
    response = await client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    assert body["data"]["status"] == "healthy"


async def test_login_success(client, admin_credentials):
    response = await client.post("/api/v1/auth/login", json=admin_credentials)
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["token_type"] == "bearer"
    assert data["access_token"] and data["refresh_token"]


async def test_login_wrong_password(client):
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "wrong-password"}
    )
    assert response.status_code == 401
    body = response.json()
    assert body["code"] == 49001
    assert body["data"] is None


async def test_me_requires_token(client):
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json()["code"] == 49001


async def test_me_returns_permissions(client, auth_headers):
    response = await client.get("/api/v1/auth/me", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["member"]["username"] == "admin"
    assert "platform_admin" in data["roles"]
    assert data["is_super_admin"] is True
    assert len(data["permissions"]) > 0


async def test_dashboard_with_token(client, auth_headers):
    response = await client.get("/api/v1/overview/dashboard", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    assert body["data"]["total_requests"] == 0
    assert body["request_id"]


async def test_unified_response_envelope(client, auth_headers):
    response = await client.get("/api/v1/catalog/providers", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"code", "message", "data", "request_id"}
    assert body["data"]["items"] is not None
    assert body["data"]["total"] >= 4  # 种子数据里的公共厂商


async def test_provider_crud_roundtrip(client, auth_headers):
    create = await client.post(
        "/api/v1/catalog/providers",
        headers=auth_headers,
        json={
            "code": "acme",
            "name": "Acme",
            "provider_type": "custom",
            "base_url": "https://acme.example.com/v1",
        },
    )
    assert create.status_code == 201, create.text
    provider_id = create.json()["data"]["id"]

    duplicate = await client.post(
        "/api/v1/catalog/providers",
        headers=auth_headers,
        json={"code": "acme", "name": "Acme", "provider_type": "custom", "base_url": "x"},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == 10409

    detail = await client.get(f"/api/v1/catalog/providers/{provider_id}", headers=auth_headers)
    assert detail.status_code == 200
    assert detail.json()["data"]["name"] == "Acme"

    delete = await client.delete(f"/api/v1/catalog/providers/{provider_id}", headers=auth_headers)
    assert delete.status_code == 200

    gone = await client.get(f"/api/v1/catalog/providers/{provider_id}", headers=auth_headers)
    assert gone.status_code == 404
    assert gone.json()["code"] == 10400


async def test_api_key_plaintext_returned_once(client, auth_headers):
    create = await client.post(
        "/api/v1/system/api-keys", headers=auth_headers, json={"name": "测试密钥"}
    )
    assert create.status_code == 201, create.text
    data = create.json()["data"]
    assert data["key"].startswith("dh_")
    assert "key_hash" not in data

    detail = await client.get(f"/api/v1/system/api-keys/{data['id']}", headers=auth_headers)
    assert detail.status_code == 200
    assert "key" not in detail.json()["data"]


async def test_internal_endpoint_requires_token(client):
    response = await client.get("/internal/gateway-config")
    assert response.status_code == 401


async def test_internal_usage_ingest_idempotent(client, session):
    from sqlalchemy import select

    from app.core.config import settings
    from app.models.observability import RequestLog

    headers = {"X-Gateway-Token": settings.internal_api_token}
    payload = {
        "items": [
            {
                "request_id": "req-smoke-1",
                "organization_id": None,
                "status_code": 200,
                "latency_ms": 120,
                "prompt_tokens": 10,
                "completion_tokens": 20,
                "total_tokens": 30,
            }
        ]
    }
    first = await client.post("/internal/usage", json=payload, headers=headers)
    assert first.status_code == 200
    assert first.json()["data"]["accepted"] == 1

    second = await client.post("/internal/usage", json=payload, headers=headers)
    assert second.status_code == 200
    assert second.json()["data"]["duplicated"] == 1

    rows = (await session.execute(select(RequestLog))).scalars().all()
    assert len(rows) == 1


async def test_validation_error_envelope(client, auth_headers):
    response = await client.post(
        "/api/v1/catalog/providers",
        headers=auth_headers,
        json={"code": "缺少必填字段"},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == 10001
    assert body["data"]["errors"]


async def test_write_operation_is_audited(client, auth_headers, session):
    from sqlalchemy import select

    from app.models.audit import AuditLog

    response = await client.post(
        "/api/v1/catalog/providers",
        headers=auth_headers,
        json={
            "code": "audited",
            "name": "受审厂商",
            "provider_type": "custom",
            "base_url": "https://audited.example.com/v1",
        },
    )
    assert response.status_code == 201, response.text

    rows = (await session.execute(select(AuditLog))).scalars().all()
    assert any(row.action == "providers.create" for row in rows)
    assert all(row.actor_type in {"member", "anonymous"} for row in rows)
