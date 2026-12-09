"""负向回归测试：异常路径下的稳定性与健壮性。

正向用例证明功能可用，负向用例证明功能在**被错误使用**时不会崩、不会漏、
不会越权。本文件只做非正向验证，分五组：

1. 认证与令牌——伪造、过期、串用、登出后复用；
2. 分页与排序——越界取值、非法排序字段、注入串；
3. 资源边界——不存在的 ID、路径穿越、超长与缺字段载荷；
4. 数据面内部接口——凭据校验、负数用量、幂等；
5. 错误契约——所有错误响应都必须是统一响应体，且不泄露内部细节。
"""

import pytest
from sqlalchemy import select

pytestmark = pytest.mark.asyncio

ENVELOPE_KEYS = {"code", "message", "data", "request_id"}


async def _login(client, username: str = "admin", password: str | None = None) -> dict[str, str]:
    from app.core.config import settings

    body = {"username": username, "password": password or settings.super_admin_password}
    response = await client.post("/api/v1/auth/login", json=body)
    assert response.status_code == 200, response.text
    token = response.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _assert_envelope(response) -> dict:
    """断言响应体是统一响应体结构，并返回它。"""
    body = response.json()
    assert ENVELOPE_KEYS <= set(body), f"响应体缺少统一字段：{body}"
    assert body["code"] != 0, f"错误响应不应返回成功码：{body}"
    assert isinstance(body["message"], str) and body["message"], f"错误响应缺少文案：{body}"
    return body


# ==========================================================================
# 一、认证与令牌
# ==========================================================================


@pytest.mark.parametrize(
    "headers",
    [
        pytest.param({}, id="完全无令牌"),
        pytest.param({"Authorization": ""}, id="空 Authorization"),
        pytest.param({"Authorization": "Bearer "}, id="Bearer 后无令牌"),
        pytest.param({"Authorization": "Basic YWRtaW46YWRtaW4="}, id="非 Bearer 方案"),
        pytest.param({"Authorization": "bearer xxx"}, id="小写 bearer"),
        pytest.param({"Authorization": "Bearer not.a.jwt"}, id="垃圾 JWT"),
        pytest.param({"Authorization": "Bearer a" * 400}, id="超长令牌"),
    ],
)
async def test_broken_authorization_is_rejected(client, headers):
    """缺失或畸形的 Authorization 一律 401，不落到业务逻辑。"""
    response = await client.get("/api/v1/catalog/providers", headers=headers)
    assert response.status_code == 401, response.text
    _assert_envelope(response)


async def test_tampered_token_is_rejected(client, auth_headers):
    """篡改签名（改最后一位）的令牌必须被拒绝。"""
    token = auth_headers["Authorization"].removeprefix("Bearer ")
    tampered = token[:-2] + ("a" if token[-2] != "a" else "b") + token[-1]
    response = await client.get(
        "/api/v1/catalog/providers", headers={"Authorization": f"Bearer {tampered}"}
    )
    assert response.status_code == 401, response.text
    _assert_envelope(response)


async def test_token_signed_with_foreign_secret_is_rejected(client):
    """用别的密钥签发的令牌不能通过校验。"""
    import jwt

    forged = jwt.encode(
        {"sub": "someone", "type": "access", "exp": 9999999999},
        "another-secret-key",
        algorithm="HS256",
    )
    response = await client.get(
        "/api/v1/catalog/providers", headers={"Authorization": f"Bearer {forged}"}
    )
    assert response.status_code == 401, response.text
    _assert_envelope(response)


async def test_refresh_token_cannot_be_used_as_access_token(client, admin_credentials):
    """令牌类型必须隔离：刷新令牌当访问令牌用应被拒绝。"""
    response = await client.post("/api/v1/auth/login", json=admin_credentials)
    refresh_token = response.json()["data"]["refresh_token"]

    response = await client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {refresh_token}"}
    )
    assert response.status_code == 401, response.text
    _assert_envelope(response)


async def test_access_token_cannot_be_used_as_refresh_token(client, auth_headers):
    """反向隔离：访问令牌当刷新令牌用应被拒绝。"""
    access_token = auth_headers["Authorization"].removeprefix("Bearer ")
    response = await client.post("/api/v1/auth/refresh", json={"refresh_token": access_token})
    assert response.status_code == 401, response.text
    _assert_envelope(response)


async def test_logout_invalidates_access_and_refresh_token(client, admin_credentials):
    """登出后旧令牌全部作废：既不能访问，也不能再刷新出新令牌。"""
    response = await client.post("/api/v1/auth/login", json=admin_credentials)
    tokens = response.json()["data"]
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    logout = await client.post("/api/v1/auth/logout", headers=headers)
    assert logout.status_code == 200, logout.text

    me = await client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 401, me.text
    _assert_envelope(me)

    refresh = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert refresh.status_code == 401, "登出后刷新令牌仍可换取新访问令牌"
    _assert_envelope(refresh)


async def test_change_password_invalidates_refresh_token(client, admin_credentials):
    """改密后旧刷新令牌同样作废，否则改密形同虚设。"""
    response = await client.post("/api/v1/auth/login", json=admin_credentials)
    tokens = response.json()["data"]
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    changed = await client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={
            "old_password": admin_credentials["password"],
            "new_password": "NegCase@2026Pass",
        },
    )
    assert changed.status_code == 200, changed.text

    refresh = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert refresh.status_code == 401, "改密后刷新令牌仍可换取新访问令牌"
    _assert_envelope(refresh)


async def test_disabled_member_token_is_rejected(client, session, admin_credentials):
    """成员被停用后，其已签发的令牌立即失效。"""
    from app.models.org import Member

    response = await client.post("/api/v1/auth/login", json=admin_credentials)
    access_token = response.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    member = (await session.execute(select(Member).where(Member.username == "admin"))).scalar_one()
    member.status = "disabled"
    await session.commit()

    me = await client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 401, me.text
    _assert_envelope(me)

    login = await client.post("/api/v1/auth/login", json=admin_credentials)
    assert login.status_code == 401, login.text


async def test_login_does_not_leak_account_existence(client):
    """用户不存在与密码错误必须返回同一文案，避免账号枚举。"""
    unknown = await client.post(
        "/api/v1/auth/login", json={"username": "no-such-user-xyz", "password": "whatever"}
    )
    wrong = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "wrong-password"}
    )
    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json()["message"] == wrong.json()["message"]


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({}, id="空对象"),
        pytest.param({"username": "admin"}, id="缺密码"),
        pytest.param({"password": "x"}, id="缺用户名"),
        pytest.param({"username": "", "password": "x"}, id="空用户名"),
        pytest.param({"username": "admin", "password": ""}, id="空密码"),
        pytest.param({"username": 123, "password": "x"}, id="用户名类型错误"),
        pytest.param({"username": "a" * 200, "password": "x"}, id="用户名超长"),
        pytest.param({"username": "admin", "password": "b" * 500}, id="密码超长"),
    ],
)
async def test_login_payload_garbage_returns_422(client, payload):
    """畸形登录载荷一律 422，不进业务层。"""
    response = await client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 422, response.text
    _assert_envelope(response)


async def test_malformed_json_body_returns_422(client):
    """非法 JSON 语法返回 422 而不是 500。"""
    response = await client.post(
        "/api/v1/auth/login",
        content=b"{not json",
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422, response.text
    _assert_envelope(response)


async def test_empty_json_body_returns_422(client):
    """空 body 返回 422。"""
    response = await client.post(
        "/api/v1/auth/login", content=b"", headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422, response.text
    _assert_envelope(response)


# ==========================================================================
# 二、分页、排序与查询
# ==========================================================================

PROVIDERS = "/api/v1/catalog/providers"


@pytest.mark.parametrize(
    "params",
    [
        pytest.param({"page": 0}, id="页码为 0"),
        pytest.param({"page": -1}, id="页码为负"),
        pytest.param({"page_size": 0}, id="每页为 0"),
        pytest.param({"page_size": -10}, id="每页为负"),
        pytest.param({"page_size": 201}, id="每页超上限"),
        pytest.param({"page_size": 10**9}, id="每页极大"),
    ],
)
async def test_pagination_out_of_range_returns_422(client, auth_headers, params):
    """分页参数越界一律 422，不静默截断也不打穿数据库。"""
    response = await client.get(PROVIDERS, headers=auth_headers, params=params)
    assert response.status_code == 422, response.text
    _assert_envelope(response)


async def test_huge_page_number_returns_empty_page(client, auth_headers):
    """页码大到越界时返回空列表，不报错也不返回全量数据。"""
    response = await client.get(PROVIDERS, headers=auth_headers, params={"page": 10**9})
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["items"] == []
    assert data["total"] >= 0


@pytest.mark.parametrize(
    "sort",
    [
        pytest.param("registry:asc", id="模型非列属性"),
        pytest.param("__table__:asc", id="双下划线表对象"),
        pytest.param("metadata:asc", id="metadata"),
        pytest.param("nonexistent_column:asc", id="不存在的列"),
        pytest.param("id:asc;drop table x", id="注入串"),
        pytest.param("created_at:asc:desc", id="多余分隔符"),
    ],
)
async def test_invalid_sort_field_is_rejected(client, auth_headers, sort):
    """非法排序字段返回 422，不能变成未捕获异常（500）。

    排序字段直接来自查询串，早期实现用 `getattr(model, field)` 取值，
    能取到 `registry` 这类非列属性，排序时抛 AttributeError 变成 500。
    """
    response = await client.get(PROVIDERS, headers=auth_headers, params={"sort": sort})
    assert response.status_code == 422, f"排序字段 {sort} 应被拒绝，实际 {response.status_code}"
    _assert_envelope(response)


async def test_valid_sort_still_works(client, auth_headers):
    """收紧排序字段后，正常排序不能被误伤。"""
    for sort in ("created_at:asc", "created_at:desc", "name:asc", "code:desc"):
        response = await client.get(PROVIDERS, headers=auth_headers, params={"sort": sort})
        assert response.status_code == 200, f"{sort} -> {response.text}"
        assert response.json()["data"]["items"] is not None


async def test_keyword_sql_injection_is_inert(client, auth_headers):
    """关键字里的注入串只当普通文本，不执行、不报错、不泄漏数据。"""
    response = await client.get(PROVIDERS, headers=auth_headers, params={"keyword": "' OR 1=1 --"})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["data"]["total"] == 0, "注入串被当成了查询条件"


async def test_keyword_with_sql_metacharacters(client, auth_headers):
    """关键字里的 SQL 元字符不会引发 500。"""
    for keyword in ["%", "_", "'; DROP TABLE providers; --", "\\", "100%"]:
        response = await client.get(PROVIDERS, headers=auth_headers, params={"keyword": keyword})
        assert response.status_code == 200, f"{keyword} -> {response.text}"


# ==========================================================================
# 三、资源边界
# ==========================================================================


@pytest.mark.parametrize(
    "item_id",
    [
        pytest.param("no-such-id", id="不存在的 ID"),
        pytest.param("not-a-uuid", id="非 UUID"),
        pytest.param("../../etc/passwd", id="路径穿越"),
        pytest.param("x" * 500, id="超长 ID"),
    ],
)
async def test_read_unknown_resource_returns_404(client, auth_headers, item_id):
    """读不存在的资源统一 404。"""
    response = await client.get(f"{PROVIDERS}/{item_id}", headers=auth_headers)
    assert response.status_code == 404, response.text
    _assert_envelope(response)


async def test_trailing_slash_does_not_crash(client, auth_headers):
    """尾斜杠走重定向到列表，不得 500。"""
    response = await client.get(f"{PROVIDERS}/", headers=auth_headers)
    assert response.status_code in (200, 307), response.text
    if response.status_code == 307:
        response = await client.get(f"{PROVIDERS}", headers=auth_headers)
        assert response.status_code == 200, response.text


async def test_update_and_delete_unknown_resource_return_404(client, auth_headers):
    """更新与删除不存在的资源统一 404。"""
    update = await client.put(f"{PROVIDERS}/no-such-id", headers=auth_headers, json={"name": "x"})
    assert update.status_code == 404, update.text
    _assert_envelope(update)

    delete = await client.delete(f"{PROVIDERS}/no-such-id", headers=auth_headers)
    assert delete.status_code == 404, delete.text
    _assert_envelope(delete)


async def test_duplicate_create_returns_409(client, auth_headers):
    """重复的唯一键返回 409，不落第二条数据。"""
    payload = {
        "code": "neg-dup-provider",
        "name": "重复厂商",
        "provider_type": "openai",
        "base_url": "https://api.example.com/v1",
    }
    first = await client.post(PROVIDERS, headers=auth_headers, json=payload)
    assert first.status_code == 201, first.text

    second = await client.post(PROVIDERS, headers=auth_headers, json=payload)
    assert second.status_code == 409, second.text
    _assert_envelope(second)


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({}, id="全空"),
        pytest.param({"name": "只有名称"}, id="缺必填"),
        pytest.param({"code": "x", "name": "y", "provider_type": "openai"}, id="缺 base_url"),
    ],
)
async def test_create_missing_required_fields_returns_422(client, auth_headers, payload):
    """缺必填字段返回 422。"""
    response = await client.post(PROVIDERS, headers=auth_headers, json=payload)
    assert response.status_code == 422, response.text
    _assert_envelope(response)


async def test_create_with_oversized_field_returns_422(client, auth_headers):
    """超长字段返回 422，而不是被静默截断后入库。"""
    response = await client.post(
        PROVIDERS,
        headers=auth_headers,
        json={
            "code": "neg-long",
            "name": "X" * 5000,
            "provider_type": "openai",
            "base_url": "https://api.example.com/v1",
        },
    )
    assert response.status_code == 422, response.text
    _assert_envelope(response)


async def test_create_with_wrong_field_type_returns_422(client, auth_headers):
    """字段类型错误返回 422。"""
    response = await client.post(
        PROVIDERS,
        headers=auth_headers,
        json={
            "code": 12345,
            "name": "类型错误",
            "provider_type": "openai",
            "base_url": "https://api.example.com/v1",
        },
    )
    assert response.status_code == 422, response.text
    _assert_envelope(response)


async def test_negative_window_seconds_rejected(client, auth_headers):
    """限流规则的窗口秒数为负应被拒绝。"""
    response = await client.post(
        "/api/v1/traffic/rate-limit-rules",
        headers=auth_headers,
        json={"name": "负窗口", "scope": "org", "limit_value": 10, "window_seconds": -60},
    )
    assert response.status_code == 422, response.text
    _assert_envelope(response)


# ==========================================================================
# 四、数据面内部接口
# ==========================================================================


async def _internal_headers() -> dict[str, str]:
    from app.core.config import settings

    return {"X-Gateway-Token": settings.internal_api_token}


@pytest.mark.parametrize(
    "headers",
    [
        pytest.param({}, id="无凭据"),
        pytest.param({"X-Gateway-Token": ""}, id="空凭据"),
        pytest.param({"X-Gateway-Token": "wrong-token"}, id="错误凭据"),
        pytest.param({"X-Gateway-Token": "change-me-internal-tokenx"}, id="前缀相同凭据"),
    ],
)
async def test_internal_endpoint_requires_valid_token(client, headers):
    """内部接口凭据不合法一律 401。"""
    response = await client.get("/internal/gateway-config", headers=headers)
    assert response.status_code == 401, response.text
    _assert_envelope(response)


async def test_internal_usage_rejects_negative_tokens(client, session):
    """负数用量返回 422，且额度不被反向扣减。

    负数 token 会把 `quota.used_value` 拉成负值，等于凭空放大可用额度。
    """
    from app.models.org import Organization
    from app.models.traffic import Quota

    org = (
        await session.execute(select(Organization).where(Organization.code == "demo"))
    ).scalar_one()
    quota = Quota(
        organization_id=org.id,
        target_type="organization",
        target_id=org.id,
        quota_type="tokens",
        limit_value=1000,
        used_value=0,
        reset_cycle="monthly",
        status="active",
    )
    session.add(quota)
    await session.commit()

    response = await client.post(
        "/internal/usage",
        headers=await _internal_headers(),
        json={
            "items": [
                {
                    "request_id": "neg-tokens-1",
                    "organization_id": org.id,
                    "total_tokens": -500,
                    "prompt_tokens": -500,
                    "completion_tokens": 0,
                }
            ]
        },
    )
    assert response.status_code == 422, response.text
    _assert_envelope(response)

    await session.refresh(quota)
    assert quota.used_value == 0, f"负数用量把额度拉成了 {quota.used_value}"


async def test_internal_usage_rejects_negative_latency(client):
    """负数延迟返回 422。"""
    response = await client.post(
        "/internal/usage",
        headers=await _internal_headers(),
        json={
            "items": [
                {
                    "request_id": "neg-latency-1",
                    "status_code": 200,
                    "latency_ms": -1,
                    "total_tokens": 10,
                }
            ]
        },
    )
    assert response.status_code == 422, response.text
    _assert_envelope(response)


async def test_internal_usage_is_idempotent(client, session):
    """同一 request_id 重复回传只入库一次。"""
    from app.models.observability import RequestLog

    payload = {
        "items": [
            {
                "request_id": "neg-idem-1",
                "status_code": 200,
                "latency_ms": 10,
                "total_tokens": 5,
            }
        ]
    }
    headers = await _internal_headers()
    first = await client.post("/internal/usage", headers=headers, json=payload)
    assert first.json()["data"]["accepted"] == 1
    second = await client.post("/internal/usage", headers=headers, json=payload)
    assert second.json()["data"]["duplicated"] == 1

    rows = (await session.execute(select(RequestLog))).scalars().all()
    assert len([r for r in rows if r.request_id == "neg-idem-1"]) == 1


# ==========================================================================
# 五、错误契约
# ==========================================================================


async def test_unknown_route_returns_unified_envelope(client):
    """未知路由的 404 也必须是统一响应体，而不是 FastAPI 默认的 detail。"""
    response = await client.get("/api/v1/this-route-does-not-exist")
    assert response.status_code == 404, response.text
    _assert_envelope(response)


async def test_method_not_allowed_returns_unified_envelope(client):
    """方法不允许的 405 也必须是统一响应体。"""
    response = await client.delete("/api/v1/auth/login")
    assert response.status_code == 405, response.text
    _assert_envelope(response)


async def test_error_response_does_not_leak_internals(client, auth_headers):
    """错误响应里不能出现堆栈、SQL 或文件路径。"""
    probes = [
        await client.get(PROVIDERS, headers=auth_headers, params={"sort": "registry:asc"}),
        await client.get(f"{PROVIDERS}/no-such-id", headers=auth_headers),
        await client.post("/api/v1/auth/login", json={"username": "admin", "password": "x"}),
        await client.get("/api/v1/nope"),
    ]
    for response in probes:
        text = response.text
        for leak in ("Traceback", "SQLAlchemy", "SELECT ", "app/", "site-packages", "sqlite3"):
            assert leak not in text, f"错误响应泄露了内部信息：{leak} -> {text[:200]}"
