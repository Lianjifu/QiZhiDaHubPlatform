"""公开品牌接口测试。

登录页在拿到令牌之前就要渲染品牌，因此这个接口必须：无鉴权可访问、
只返回展示字段、不能泄露可执行内容。
"""

import pytest
from sqlalchemy import select

pytestmark = pytest.mark.asyncio


async def test_public_brand_is_readable_without_token(client):
    response = await client.get("/api/v1/public/brand")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["code"] == 0
    assert set(body["data"]) == {
        "logo_url",
        "favicon_url",
        "primary_color",
        "login_bg_url",
        "footer_text",
    }


async def test_public_brand_hides_executable_fields(client, session):
    """`custom_css` / `custom_js` / `extra` 属于可执行内容，不对外暴露。"""
    from app.models.system import BrandSetting

    setting = (await session.execute(select(BrandSetting).limit(1))).scalars().first()
    if setting is None:
        setting = BrandSetting()
        session.add(setting)
    setting.custom_css = "body { display: none }"
    setting.custom_js = "alert('x')"
    setting.extra = {"secret": "x"}
    await session.commit()

    response = await client.get("/api/v1/public/brand")
    assert response.status_code == 200
    data = response.json()["data"]
    assert "custom_css" not in data
    assert "custom_js" not in data
    assert "extra" not in data


async def test_public_brand_returns_configured_values(client, session, auth_headers):
    """平台设置里改过的品牌信息，公开接口要能读到。"""
    from app.models.system import BrandSetting

    setting = BrandSetting(
        primary_color="#0ea5e9",
        footer_text="私有化部署",
        favicon_url="/favicon.svg",
    )
    session.add(setting)
    await session.commit()

    response = await client.get("/api/v1/public/brand")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["primary_color"] == "#0ea5e9"
    assert data["footer_text"] == "私有化部署"
    assert data["favicon_url"] == "/favicon.svg"


async def test_public_brand_does_not_need_login(client):
    """没有令牌也能拿到品牌，登录页才能在提交前渲染。"""
    response = await client.get("/api/v1/public/brand")
    assert response.status_code == 200
    assert response.json()["data"] is not None


async def test_demo_accounts_come_from_members(client, session):
    """演示账号列表来自数据库里的真实成员，不含口令。"""
    from app.core.security import hash_password
    from app.models.org import Member, MemberRole, Organization, Role

    org = (
        await session.execute(select(Organization).where(Organization.code == "demo"))
    ).scalar_one()
    role = (await session.execute(select(Role).where(Role.code == "operator"))).scalar_one()
    member = Member(
        organization_id=org.id,
        username="demo_probe",
        email="demo_probe@tenant.test",
        password_hash=hash_password("x"),
        display_name="走查成员",
        status="active",
    )
    session.add(member)
    await session.flush()
    session.add(MemberRole(member_id=member.id, role_id=role.id))
    await session.commit()

    response = await client.get("/api/v1/public/demo-accounts")
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    usernames = [item["username"] for item in data]
    assert "demo_probe" in usernames
    probe = next(item for item in data if item["username"] == "demo_probe")
    assert probe["display_name"] == "走查成员"
    # 响应里不能带口令字段
    assert set(probe) == {"username", "display_name", "role_label"}
