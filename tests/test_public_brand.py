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

    setting = (
        await session.execute(select(BrandSetting).limit(1))
    ).scalars().first()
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
