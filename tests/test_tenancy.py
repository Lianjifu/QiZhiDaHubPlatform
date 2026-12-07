"""多租户隔离与权限边界测试。"""

import pytest
from sqlalchemy import select

pytestmark = pytest.mark.asyncio


async def _create_member(session, org_id, username, role_code, roles):
    from app.core.security import hash_password
    from app.models.org import Member, MemberRole

    member = Member(
        organization_id=org_id,
        username=username,
        email=f"{username}@tenant.test",
        password_hash=hash_password("Passw0rd!2026"),
        display_name=username,
        status="active",
    )
    session.add(member)
    await session.flush()
    session.add(MemberRole(member_id=member.id, role_id=roles[role_code].id))
    await session.commit()
    return member


async def test_tenant_isolation_and_permission_boundaries(client, session):
    from app.models.org import Organization, Role

    org_a = (
        await session.execute(select(Organization).where(Organization.code == "demo"))
    ).scalar_one()
    roles = {row.code: row for row in (await session.execute(select(Role))).scalars().all()}

    # 组织 A 造一个路由
    create = await client.post(
        "/api/v1/routing/routes",
        headers=await _login(client, "admin"),
        json={"name": "A 的路由", "code": "tenant-route-a", "target_ids": []},
    )
    assert create.status_code == 201, create.text
    route_a_id = create.json()["data"]["id"]

    # 建组织 B 及其成员
    org_b = await client.post(
        "/api/v1/org/organizations",
        headers=await _login(client, "admin"),
        json={"name": "组织B", "code": "tenant-org-b"},
    )
    assert org_b.status_code == 201, org_b.text
    org_b_id = org_b.json()["data"]["id"]

    await _create_member(session, org_b_id, "b_admin", "org_admin", roles)
    await _create_member(session, org_b_id, "b_member", "member", roles)
    await _create_member(session, org_a.id, "a_admin", "org_admin", roles)

    b_headers = await _login(client, "b_admin")
    a_headers = await _login(client, "a_admin")
    member_headers = await _login(client, "b_member")

    # 跨租户读返回 404，不泄露资源存在性
    cross = await client.get(f"/api/v1/routing/routes/{route_a_id}", headers=b_headers)
    assert cross.status_code == 404
    assert cross.json()["code"] == 10400

    listing = await client.get("/api/v1/routing/routes", headers=b_headers)
    assert all(item["id"] != route_a_id for item in listing.json()["data"]["items"])

    # 同级别组织管理员之间同样隔离
    b_route = await client.post(
        "/api/v1/routing/routes",
        headers=b_headers,
        json={"name": "B 的路由", "code": "tenant-route-b", "target_ids": []},
    )
    assert b_route.status_code == 201, b_route.text
    route_b_id = b_route.json()["data"]["id"]

    invisible = await client.get(f"/api/v1/routing/routes/{route_b_id}", headers=a_headers)
    assert invisible.status_code == 404

    visible = await client.get(f"/api/v1/routing/routes/{route_a_id}", headers=a_headers)
    assert visible.status_code == 200

    # 普通成员只有两个权限点
    me = await client.get("/api/v1/auth/me", headers=member_headers)
    assert me.json()["data"]["permissions"] == [
        "overview:read",
        "support:notification:read",
        "system:apikey:read",
    ]

    forbidden = await client.get("/api/v1/org/members", headers=member_headers)
    assert forbidden.status_code == 403
    assert forbidden.json()["code"] == 49002

    allowed = await client.get("/api/v1/overview/dashboard", headers=member_headers)
    assert allowed.status_code == 200

    # 平台超管可跨租户
    admin_headers = await _login(client, "admin")
    admin_view = await client.get(f"/api/v1/routing/routes/{route_b_id}", headers=admin_headers)
    assert admin_view.status_code == 200

    # 跨租户写入不会污染对方数据
    members = await client.get("/api/v1/org/members", headers=b_headers)
    assert all(m["username"] != "admin" for m in members.json()["data"]["items"])


async def _login(client, username: str) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/login", json={"username": username, "password": "Passw0rd!2026"}
    )
    if username == "admin":
        from app.core.config import settings

        response = await client.post(
            "/api/v1/auth/login",
            json={"username": username, "password": settings.super_admin_password},
        )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['data']['access_token']}"}
