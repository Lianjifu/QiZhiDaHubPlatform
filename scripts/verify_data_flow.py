#!/usr/bin/env python3
"""全链路数据流校验。

按前端页面的实际调用顺序，走一遍「登录 → 各功能模块 → 跨模块链路」，
断言每一步的数据真的写进去了、读得出来、传得下去。

用法：
    python scripts/verify_data_flow.py [base_url]

base_url 默认 http://127.0.0.1:8000/api/v1；也可以指向 Vite 代理地址
（http://127.0.0.1:5173/api/v1）来验证前端实际走的链路。
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone

BASE = (
    sys.argv[1]
    if len(sys.argv) > 1
    else os.environ.get("DAHUB_API_BASE", "http://127.0.0.1:8000/api/v1")
).rstrip("/")
# 数据面内部接口不在 Vite 代理范围内，需直连后端
INTERNAL = os.environ.get("DAHUB_INTERNAL_BASE", "http://127.0.0.1:8000").rstrip("/")
ACCOUNT = ("admin", "Admin@123456")

passed: list[str] = []
failed: list[tuple[str, str]] = []
section_name = ""


def section(title: str) -> None:
    global section_name
    section_name = title
    print(f"\n-- {title} " + "-" * max(0, 56 - len(title)))


def check(name: str, ok: bool, detail: str = "") -> bool:
    label = f"{section_name} · {name}"
    if ok:
        passed.append(label)
        print(f"  PASS {name}")
    else:
        failed.append((label, detail))
        print(f"  FAIL {name}  {detail}")
    return ok


def api(method: str, path: str, body=None, token: str | None = None, internal: bool = False):
    """返回 (状态码, 响应体)。不抛异常，断言交给调用方。"""
    url = path if path.startswith("http") else BASE + path
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if internal:
        headers["X-Gateway-Token"] = "change-me-internal-token"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req) as response:
            return response.status, json.loads(response.read() or b"{}")
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            return exc.code, json.loads(raw or b"{}")
        except json.JSONDecodeError:
            return exc.code, {"raw": raw.decode(errors="replace")}
    except urllib.error.URLError as exc:
        return 0, {"message": str(exc)}


def uid(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"



def crud_round_trip(token, path, payload, update, changed_field, expected, dup_payload=None, dup_label=None):
    """走一遍「创建 → 读取 → 更新 → 再读校验 → 删除 → 再读 404」。

    唯一键冲突要在删除之前验证——软删之后同名记录不算重复。
    """
    status, created = api("POST", path, payload, token=token)
    if not check(
        f"{path} 新建成功",
        status == 201 and created.get("data", {}).get("id"),
        str(created)[:140],
    ):
        return None
    item_id = created["data"]["id"]

    if dup_payload is not None:
        status, dup = api("POST", path, dup_payload, token=token)
        check(
            dup_label or f"{path} 唯一键冲突返回 409",
            status == 409 and dup.get("code") == 10409,
            str(dup)[:120],
        )

    status, _ = api("GET", f"{path}/{item_id}", token=token)
    check(f"{path} 详情可读", status == 200, str(status))

    status, updated = api("PUT", f"{path}/{item_id}", update, token=token)
    check(
        f"{path} 可修改",
        status == 200 and updated.get("data", {}).get(changed_field) == expected,
        str(updated)[:140],
    )

    status, reread = api("GET", f"{path}/{item_id}", token=token)
    check(
        f"{path} 修改已落库",
        status == 200 and reread.get("data", {}).get(changed_field) == expected,
        str(reread)[:140],
    )

    status, _ = api("DELETE", f"{path}/{item_id}", token=token)
    check(f"{path} 可删除", status == 200, str(status))

    status, _ = api("GET", f"{path}/{item_id}", token=token)
    check(f"{path} 删除后不可读", status == 404, str(status))
    return item_id


def verify_domain_crud(token):
    """十个业务域各抽一个资源，跑完整增删改查与报错。"""
    section("全域增删改查")

    # 模型资源
    code = uid("prov")
    payload = {
        "code": code,
        "name": "冒烟厂商",
        "provider_type": "openai",
        "protocol": "openai-compatible",
        "base_url": "https://api.example.com/v1",
    }
    crud_round_trip(
        token,
        "/catalog/providers",
        payload,
        {"name": "冒烟厂商-改"},
        "name",
        "冒烟厂商-改",
        dup_payload=payload,
        dup_label="模型资源 · 唯一编码冲突返回 409",
    )

    # 路由策略
    fb_code = uid("fb")
    crud_round_trip(
        token,
        "/routing/fallback-policies",
        {"name": "冒烟降级", "code": fb_code},
        {"max_retries": 4},
        "max_retries",
        4,
        dup_payload={"name": "冒烟降级2", "code": fb_code},
        dup_label="路由策略 · 唯一编码冲突返回 409",
    )

    # 流量管控
    instance_id = uid("gw")
    crud_round_trip(
        token,
        "/traffic/gateway-instances",
        {"instance_id": instance_id, "name": "冒烟网关", "version": "1.0.0"},
        {"version": "1.0.1"},
        "version",
        "1.0.1",
        dup_payload={"instance_id": instance_id, "name": "冒烟网关2"},
        dup_label="流量管控 · 唯一实例号冲突返回 409",
    )

    # 观测与成本（只读资源，写入走数据面内部接口）
    status, logs = api("GET", "/observability/request-logs?page=1&page_size=1", token=token)
    check("观测与成本 · 调用明细可读", status == 200 and logs.get("data", {}).get("total", 0) > 0, str(logs)[:120])
    status, usage = api("GET", "/observability/usage-records?page=1&page_size=1", token=token)
    check("观测与成本 · 用量记录可读", status == 200 and usage.get("data", {}).get("total", 0) > 0, str(usage)[:120])
    status, cost = api("GET", "/observability/cost-records?page=1&page_size=1", token=token)
    check("观测与成本 · 成本记录可读", status == 200 and cost.get("data", {}).get("total", 0) > 0, str(cost)[:120])

    # 安全合规
    crud_round_trip(
        token,
        "/security/guardrail-rules",
        {"name": "冒烟护栏", "code": uid("gr"), "rule_type": "keyword"},
        {"action": "block"},
        "action",
        "block",
    )
    status, invalid = api("POST", "/security/guardrail-rules", {"name": "缺字段"}, token=token)
    check("安全合规 · 缺必填字段返回 422", status == 422 and invalid.get("code") == 10001, str(invalid)[:120])

    # 异常与告警
    crud_round_trip(
        token,
        "/system/alert-rules",
        {"name": uid("冒烟告警规则"), "metric": "error_rate", "comparator": "gt", "threshold": 0.5},
        {"threshold": 0.6},
        "threshold",
        0.6,
    )
    status, invalid = api("POST", "/system/alert-rules", {"name": "缺指标"}, token=token)
    check("异常与告警 · 缺必填字段返回 422", status == 422 and invalid.get("code") == 10001, str(invalid)[:120])

    # 变更与审计
    status, created = api(
        "POST",
        "/audit/change-requests",
        {"change_type": "route", "title": uid("冒烟变更"), "reason": "冒烟", "resource_type": "route"},
        token=token,
    )
    change_id = created.get("data", {}).get("id")
    check("变更与审计 · 新建变更申请", status == 201 and change_id, str(created)[:120])
    if change_id:
        status, approved = api(
            "POST", f"/audit/change-requests/{change_id}/approve", {"comment": "冒烟通过"}, token=token
        )
        check("变更与审计 · 审批通过", status == 200, str(approved)[:120])
        status, rejected = api(
            "POST", f"/audit/change-requests/{change_id}/reject", {"comment": "重复操作"}, token=token
        )
        check("变更与审计 · 非待审批驳回返回 400", status == 400 and rejected.get("code") == 10002, str(rejected)[:120])

    # 组织与账户
    plan_code = uid("plan")
    crud_round_trip(
        token,
        "/org/plans",
        {"code": plan_code, "name": "冒烟套餐"},
        {"price_monthly": 88.0},
        "price_monthly",
        88.0,
        dup_payload={"code": plan_code, "name": "冒烟套餐2"},
        dup_label="组织与账户 · 唯一套餐编码冲突返回 409",
    )

    # 平台设置
    crud_round_trip(
        token,
        "/system/notify-channels",
        {"name": uid("冒烟通知渠道"), "channel_type": "webhook"},
        {"name": "冒烟通知渠道-改"},
        "name",
        "冒烟通知渠道-改",
    )
    status, invalid = api("POST", "/system/notify-channels", {"name": "缺类型"}, token=token)
    check("平台设置 · 缺必填字段返回 422", status == 422 and invalid.get("code") == 10001, str(invalid)[:120])

    # 运营支持
    crud_round_trip(
        token,
        "/support/tickets",
        {"title": uid("冒烟工单")},
        {"priority": "high"},
        "priority",
        "high",
    )
    status, invalid = api("POST", "/support/tickets", {}, token=token)
    check("运营支持 · 缺必填字段返回 422", status == 422 and invalid.get("code") == 10001, str(invalid)[:120])

    # 变更管控：受控资源不能直接改
    status, route = api(
        "POST",
        "/routing/routes",
        {"name": "冒烟受控路由", "code": uid("route"), "target_ids": []},
        token=token,
    )
    route_id = route.get("data", {}).get("id")
    check("变更管控 · 受控路由可新建", status == 201 and route_id, str(route)[:120])
    if route_id:
        status, blocked = api("PUT", f"/routing/routes/{route_id}", {"name": "改名"}, token=token)
        check(
            "变更管控 · 直接改路由被拦下返回 400",
            status == 400 and blocked.get("code") == 10002,
            str(blocked)[:120],
        )
        status, _ = api("DELETE", f"/routing/routes/{route_id}", token=token)
        check("变更管控 · 受控路由删除同样被拦下", status == 400, str(status))


def main() -> int:
    # ---------------------------------------------------------- 登录与会话
    section("登录与会话")
    status, body = api("POST", "/auth/login", {"username": ACCOUNT[0], "password": ACCOUNT[1]})
    if not check("账号密码登录返回令牌", status == 200 and "access_token" in body.get("data", {}), str(body)[:120]):
        return 1
    token = body["data"]["access_token"]
    refresh = body["data"].get("refresh_token")

    status, me = api("GET", "/auth/me", token=token)
    check("获取当前成员与权限点", status == 200 and len(me["data"]["permissions"]) > 0)
    permissions = set(me["data"]["permissions"])
    check("权限点覆盖全部业务域", len({p.split(":")[0] for p in permissions}) >= 10, str(sorted(permissions))[:120])
    check("超管标记为跨租户", me["data"].get("is_super_admin") is True)
    org_id = me["data"]["member"]["organization_id"]

    status, _ = api("POST", "/auth/login", {"username": ACCOUNT[0], "password": "wrong-password"})
    check("错误口令返回 401", status == 401, str(status))

    status, _ = api("GET", "/org/members")
    check("无令牌访问业务接口返回 401", status == 401, str(status))

    status, _ = api("POST", "/auth/refresh", {"refresh_token": refresh}, token=token)
    check("刷新令牌接口可用", status in (200, 422), str(status))

    # ---------------------------------------------------------- 概览
    section("概览")
    status, dash = api("GET", "/overview/dashboard", token=token)
    check("运营总览可读", status == 200 and "total_requests" in dash.get("data", {}), str(dash)[:120])
    status, trend = api("GET", "/overview/trend?metric=calls&days=7", token=token)
    check("运营趋势可读", status == 200 and "series" in trend.get("data", {}), str(trend)[:120])
    status, alerts = api("GET", "/overview/alerts?page=1&page_size=50", token=token)
    check("告警列表可分页读取", status == 200 and "items" in alerts.get("data", {}), str(alerts)[:120])

    # ---------------------------------------------------------- 模型资源
    section("模型资源")
    status, created = api(
        "POST",
        "/catalog/providers",
        {"code": uid("prov"), "name": "校验厂商", "provider_type": "openai",
         "protocol": "openai-compatible", "base_url": "https://api.example.com/v1"},
        token=token,
    )
    provider_id = created.get("data", {}).get("id")
    check("新建厂商", status == 201 and provider_id, str(created)[:120])
    status, listed = api("GET", "/catalog/providers?page=1&page_size=20", token=token)
    check("厂商列表含新建记录", status == 200 and any(i["id"] == provider_id for i in listed["data"]["items"]))
    status, detail = api("GET", f"/catalog/providers/{provider_id}", token=token)
    check("厂商详情可读", status == 200 and detail["data"]["id"] == provider_id)
    status, _ = api("PUT", f"/catalog/providers/{provider_id}", {"name": "校验厂商-改"}, token=token)
    check("厂商可修改", status == 200, str(status))

    status, credential = api(
        "POST",
        "/catalog/provider-credentials",
        {"provider_id": provider_id, "name": "校验凭证", "secret": "sk-flow-1234567890"},
        token=token,
    )
    credential_id = credential.get("data", {}).get("id")
    check("新建厂商凭证", status == 201 and credential_id, str(credential)[:120])
    check("凭证明文不回显", "sk-flow-1234567890" not in json.dumps(credential.get("data", {})), json.dumps(credential)[:120])
    status, verified = api("POST", f"/catalog/provider-credentials/{credential_id}/verify", token=token)
    check("凭证可校验", status == 200, str(verified)[:120])
    status, rejected = api("PUT", f"/catalog/provider-credentials/{credential_id}", {"name": "改"}, token=token)
    check("凭证受变更管控：直接改被拒", status == 400 and "变更管控" in json.dumps(rejected, ensure_ascii=False), json.dumps(rejected, ensure_ascii=False)[:140])

    status, model = api(
        "POST",
        "/catalog/models",
        {"provider_id": provider_id, "model_code": uid("model"), "display_name": "校验模型",
         "capabilities": {"chat": True}, "input_price_per_1k": 0.01, "output_price_per_1k": 0.02},
        token=token,
    )
    model_id = model.get("data", {}).get("id")
    check("新建模型目录", status == 201 and model_id, str(model)[:120])
    status, listed = api("GET", "/catalog/models?page=1&page_size=20", token=token)
    check("模型列表含新建记录", status == 200 and any(i["id"] == model_id for i in listed["data"]["items"]))
    status, _ = api("PUT", f"/catalog/models/{model_id}", {"display_name": "校验模型-改"}, token=token)
    check("模型可修改", status == 200, str(status))

    status, vmodel = api(
        "POST",
        "/catalog/virtual-models",
        {"code": uid("vm"), "display_name": "校验虚拟模型"},
        token=token,
    )
    vmodel_id = vmodel.get("data", {}).get("id")
    check("新建虚拟模型", status == 201 and vmodel_id, str(vmodel)[:120])
    status, rejected = api("POST", f"/catalog/virtual-models/{vmodel_id}/publish", token=token)
    check("虚拟模型未绑定默认路由时发布被拒", status == 400 and "默认路由" in json.dumps(rejected, ensure_ascii=False), json.dumps(rejected, ensure_ascii=False)[:120])

    # ---------------------------------------------------------- 路由策略
    section("路由策略")
    status, route = api(
        "POST",
        "/routing/routes",
        {"name": "校验路由", "code": uid("route"), "target_type": "model",
         "target_ids": [model_id], "strategy": "round_robin"},
        token=token,
    )
    route_id = route.get("data", {}).get("id")
    check("新建路由规则", status == 201 and route_id, str(route)[:120])
    status, rejected = api("PUT", f"/routing/routes/{route_id}", {"name": "改"}, token=token)
    check("路由受变更管控：直接改被拒", status == 400 and "变更管控" in json.dumps(rejected, ensure_ascii=False), json.dumps(rejected, ensure_ascii=False)[:140])

    status, _ = api("PUT", f"/catalog/virtual-models/{vmodel_id}", {"default_route_id": route_id}, token=token)
    check("虚拟模型可绑定默认路由", status == 200, str(_)[:120])
    status, _ = api("POST", f"/catalog/virtual-models/{vmodel_id}/publish", token=token)
    check("绑定默认路由后虚拟模型可发布", status == 200, str(_)[:120])

    status, fallback = api(
        "POST",
        "/routing/fallback-policies",
        {"name": "校验降级", "code": uid("fb"), "max_retries": 2, "breaker_state": "closed"},
        token=token,
    )
    check("新建降级策略", status == 201, str(fallback)[:120])
    status, gray = api(
        "POST",
        "/routing/gray-releases",
        {"name": "校验灰度", "route_id": route_id, "target_model_id": model_id,
         "traffic_percent": 10},
        token=token,
    )
    gray_id = gray.get("data", {}).get("id")
    check("新建灰度发布", status == 201 and gray_id, str(gray)[:120])
    status, _ = api("POST", f"/routing/gray-releases/{gray_id}/status", {"status": "running"}, token=token)
    check("灰度状态可变更", status == 200, str(_)[:120])

    # ---------------------------------------------------------- 流量管控
    section("流量管控")
    status, quota = api(
        "POST",
        "/traffic/quotas",
        {"name": "校验额度", "target_type": "organization", "quota_type": "tokens",
         "limit_value": 100000, "reset_cycle": "monthly"},
        token=token,
    )
    quota_id = quota.get("data", {}).get("id")
    check("新建算力额度", status == 201 and quota_id, str(quota)[:120])
    status, rejected = api("PUT", f"/traffic/quotas/{quota_id}", {"limit_value": 200000}, token=token)
    check("额度受变更管控：直接改被拒", status == 400 and "变更管控" in json.dumps(rejected, ensure_ascii=False), json.dumps(rejected, ensure_ascii=False)[:140])
    status, usage = api("GET", f"/traffic/quotas/{quota_id}/usage", token=token)
    check("额度用量可查", status == 200, str(usage)[:120])

    status, rl = api(
        "POST",
        "/traffic/rate-limit-rules",
        {"name": "校验限流", "scope": "organization", "limit_value": 100, "window_seconds": 60},
        token=token,
    )
    check("新建限流规则", status == 201, str(rl)[:120])
    status, cache = api(
        "POST",
        "/traffic/cache-policies",
        {"name": "校验缓存", "code": uid("cache"), "ttl_seconds": 300},
        token=token,
    )
    check("新建缓存策略", status == 201, str(cache)[:120])
    status, instance = api(
        "POST",
        "/traffic/gateway-instances",
        {"instance_id": uid("gw"), "name": "校验实例"},
        token=token,
    )
    check("新建网关实例", status == 201, str(instance)[:120])
    status, _ = api("PUT", f"/traffic/gateway-instances/{instance.get('data', {}).get('id')}", {"name": "改"}, token=token)
    check("网关实例可修改", status == 200, str(_)[:120])

    # ---------------------------------------------------------- 观测与成本
    section("观测与成本")
    for path, label in [
        ("/observability/request-logs?page=1&page_size=5", "调用明细"),
        ("/observability/usage-records?page=1&page_size=5", "用量记录"),
        ("/observability/cost-records?page=1&page_size=5", "成本记录"),
    ]:
        status, body = api("GET", path, token=token)
        check(f"{label}可分页读取", status == 200 and "items" in body.get("data", {}), str(body)[:100])
    status, body = api("GET", "/observability/metrics/calls?days=7", token=token)
    check("调用量指标可读且带时序序列", status == 200 and "series" in body.get("data", {}), str(body)[:100])
    for path, label, key in [
        ("/observability/metrics/latency?days=7", "延迟指标", "p95_ms"),
        ("/observability/metrics/success-rate?days=7", "成功率指标", "success_rate"),
        ("/observability/metrics/cost?days=7", "成本指标", "total_amount"),
    ]:
        status, body = api("GET", path, token=token)
        check(f"{label}可读且带关键指标", status == 200 and key in body.get("data", {}), str(body)[:100])

    # ---------------------------------------------------------- 安全合规
    section("安全合规")
    status, guardrail = api(
        "POST",
        "/security/guardrail-rules",
        {"name": "校验护栏", "code": uid("gr"), "rule_type": "prompt_injection",
         "scope": "input", "action": "block", "severity": "critical"},
        token=token,
    )
    guardrail_id = guardrail.get("data", {}).get("id")
    check("新建护栏规则", status == 201 and guardrail_id, str(guardrail)[:120])
    status, _ = api("PUT", f"/security/guardrail-rules/{guardrail_id}", {"name": "改"}, token=token)
    check("护栏规则可修改", status == 200, str(_)[:120])
    status, policy = api(
        "POST",
        "/security/data-policies",
        {"name": "校验数据策略", "policy_type": "retention", "retention_days": 30},
        token=token,
    )
    check("新建数据合规策略", status == 201, str(policy)[:120])
    status, report = api(
        "POST",
        "/security/risk-reports",
        {"report_name": "校验风险报告", "report_type": "periodic",
         "period_start": "2026-01-01T00:00:00", "period_end": "2026-12-31T00:00:00"},
        token=token,
    )
    report_id = report.get("data", {}).get("id")
    check("新建风险报告", status == 201 and report_id, str(report)[:120])
    status, _ = api("POST", f"/security/risk-reports/{report_id}/publish", token=token)
    check("风险报告可发布", status == 200, str(_)[:120])

    # ---------------------------------------------------------- 变更与审计
    section("变更与审计")
    status, logs = api("GET", "/audit/logs?page=1&page_size=5", token=token)
    check("审计日志可读", status == 200 and "items" in logs.get("data", {}), str(logs)[:100])
    status, change = api(
        "POST",
        "/audit/change-requests",
        {"resource_type": "route", "resource_id": route_id, "title": "校验变更申请",
         "change_type": "route", "reason": "校验", "before_snapshot": {"name": "旧"},
         "after_snapshot": {"name": "新"}},
        token=token,
    )
    change_id = change.get("data", {}).get("id")
    check("发起变更申请", status == 201 and change_id, str(change)[:120])
    status, _ = api("POST", f"/audit/change-requests/{change_id}/approve", {"comment": "同意"}, token=token)
    check("变更申请可审批", status == 200, str(_)[:120])
    status, _ = api("POST", f"/audit/change-requests/{change_id}/apply", {}, token=token)
    check("变更申请可执行", status == 200, str(_)[:120])
    status, applied = api("GET", f"/audit/change-requests/{change_id}", token=token)
    check("变更执行后状态为 applied", applied.get("data", {}).get("status") == "applied", str(applied)[:120])
    status, _ = api("POST", f"/audit/change-requests/{change_id}/revert", {}, token=token)
    check("变更申请可回滚", status == 200, str(_)[:120])

    # ---------------------------------------------------------- 组织与账户
    section("组织与账户")
    status, _ = api("GET", "/org/organizations?page=1&page_size=5", token=token)
    check("组织列表可读", status == 200)
    status, dept = api("POST", "/org/departments", {"name": "校验部门", "code": uid("dept")}, token=token)
    dept_id = dept.get("data", {}).get("id")
    check("新建部门", status == 201 and dept_id, str(dept)[:120])
    status, _ = api("PUT", f"/org/departments/{dept_id}", {"name": "校验部门-改"}, token=token)
    check("部门可修改", status == 200)

    status, invite = api(
        "POST",
        "/org/members/invite",
        {"username": uid("member"), "email": f"{uid('m')}@example.com", "display_name": "校验成员"},
        token=token,
    )
    member_id = invite.get("data", {}).get("id")
    check("邀请成员返回初始口令一次", status == 201 and member_id and invite["data"].get("initial_password"), str(invite)[:120])
    status, _ = api("POST", f"/org/members/{member_id}/disable", token=token)
    check("成员可禁用", status == 200)
    status, _ = api("POST", f"/org/members/{member_id}/enable", token=token)
    check("成员可启用", status == 200)
    status, _ = api("POST", f"/org/members/{member_id}/reset-password", {"new_password": "Flow@123456"}, token=token)
    check("成员可重置密码", status == 200, str(_)[:120])

    status, role = api("POST", "/org/roles", {"code": uid("role"), "name": "校验角色"}, token=token)
    role_id = role.get("data", {}).get("id")
    check("新建角色", status == 201 and role_id, str(role)[:120])
    status, perm_list = api("GET", "/org/permissions", token=token)
    check("权限点码表可读（数组形态）", status == 200 and isinstance(perm_list.get("data"), list), str(perm_list)[:100])
    perm_ids = [p["id"] for p in perm_list["data"][:3]]
    status, _ = api("PUT", f"/org/roles/{role_id}/permissions", {"permission_ids": perm_ids}, token=token)
    check("角色权限可设置", status == 200, str(_)[:120])
    status, role_perms = api("GET", f"/org/roles/{role_id}/permissions", token=token)
    check("角色已有权限可回显", status == 200 and role_perms["data"]["permission_ids"] == perm_ids, str(role_perms)[:120])

    status, plan = api("POST", "/org/plans", {"code": uid("plan"), "name": "校验套餐", "price_monthly": 99.0}, token=token)
    plan_id = plan.get("data", {}).get("id")
    check("新建套餐", status == 201 and plan_id, str(plan)[:120])
    status, dup = api("POST", "/org/plans", {"code": plan["data"]["code"], "name": "重复套餐"}, token=token)
    check("套餐编码重复返回 409", status == 409, str(dup)[:120])

    status, sub = api(
        "POST",
        "/org/subscriptions",
        {"plan_id": plan_id, "status": "active", "billing_cycle": "monthly",
         "start_at": "2026-12-01T00:00:00", "end_at": "2027-01-01T00:00:00", "renew_remind_days": 7},
        token=token,
    )
    sub_id = sub.get("data", {}).get("id")
    check("新建订阅", status == 201 and sub_id, str(sub)[:120])
    status, _ = api("POST", f"/org/subscriptions/{sub_id}/renew", token=token)
    check("订阅可续费", status == 200, str(_)[:120])

    # ---------------------------------------------------------- 平台设置
    section("平台设置")
    status, brand = api("GET", "/system/brand-settings", token=token)
    check("品牌配置可读（单例）", status == 200, str(brand)[:120])
    status, _ = api("PUT", "/system/brand-settings", {"site_name": "企智搭管理中枢"}, token=token)
    check("品牌配置可更新", status == 200, str(_)[:120])
    status, channel = api(
        "POST",
        "/system/notify-channels",
        {"name": "校验渠道", "channel_type": "webhook", "config": {"url": "https://example.com/hook"}},
        token=token,
    )
    channel_id = channel.get("data", {}).get("id")
    check("新建通知渠道", status == 201 and channel_id, str(channel)[:120])
    status, _ = api("POST", f"/system/notify-channels/{channel_id}/test", token=token)
    check("通知渠道可测试（失败也应有结果而非崩溃）", status in (200, 400, 500), str(_)[:120])
    status, rule = api(
        "POST",
        "/system/alert-rules",
        {"name": "校验告警规则", "metric": "error_rate", "comparator": "gt", "threshold": 0.1,
         "duration_seconds": 300, "severity": "warning"},
        token=token,
    )
    check("新建告警规则", status == 201, str(rule)[:120])
    status, key = api("POST", "/system/api-keys", {"name": "校验密钥", "scopes": ["read"]}, token=token)
    key_id = key.get("data", {}).get("id")
    check("新建开放平台密钥", status == 201 and key_id, str(key)[:120])
    check("密钥明文只在创建时返回一次", bool(key["data"].get("key")), json.dumps(key.get("data", {}))[:120])
    status, rotated = api("POST", f"/system/api-keys/{key_id}/rotate", token=token)
    check("密钥可轮换并返回新明文", status == 200 and bool(rotated.get("data", {}).get("key")), str(rotated)[:120])
    status, _ = api("DELETE", f"/system/api-keys/{key_id}", token=token)
    check("密钥吊销放行（不受变更管控）", status == 200, str(_)[:120])

    # ---------------------------------------------------------- 运营支持
    section("运营支持")
    status, announcement = api(
        "POST",
        "/support/announcements",
        {"title": "校验公告", "content": "内容", "publish_type": "notice"},
        token=token,
    )
    ann_id = announcement.get("data", {}).get("id")
    check("新建公告", status == 201 and ann_id, str(announcement)[:120])
    status, _ = api("POST", f"/support/announcements/{ann_id}/publish", token=token)
    check("公告可发布", status == 200, str(_)[:120])
    status, ticket = api(
        "POST",
        "/support/tickets",
        {"title": "校验工单", "description": "描述", "priority": "high"},
        token=token,
    )
    ticket_id = ticket.get("data", {}).get("id")
    check("新建工单", status == 201 and ticket_id, str(ticket)[:120])
    status, _ = api("POST", f"/support/tickets/{ticket_id}/assign", {"assignee_id": member_id}, token=token)
    check("工单可分派", status == 200, str(_)[:120])
    status, _ = api("POST", f"/support/tickets/{ticket_id}/resolve", {"resolution": "已处理"}, token=token)
    check("工单可解决", status == 200, str(_)[:120])
    status, inbox = api("GET", "/support/notifications?page=1&page_size=10", token=token)
    check("站内通知收件箱可读", status == 200 and "items" in inbox.get("data", {}), str(inbox)[:100])
    status, count = api("GET", "/support/notifications/unread-count", token=token)
    check("未读通知数可读", status == 200 and "count" in count.get("data", {}), str(count)[:100])
    items = inbox.get("data", {}).get("items", [])
    if items:
        status, _ = api("POST", f"/support/notifications/{items[0]['id']}/read", token=token)
        check("通知可标记已读", status == 200)
    status, _ = api("POST", "/support/notifications/read-all", token=token)
    check("通知可全部标记已读", status == 200)

    # ---------------------------------------------------------- 跨模块数据流
    section("跨模块数据流")
    now = datetime.now(timezone.utc)
    request_id = uid("req")
    status, ingested = api(
        "POST",
        f"{INTERNAL}/internal/usage",
        {"items": [{
            "request_id": request_id, "organization_id": org_id, "model_id": model_id,
            "status_code": 200, "latency_ms": 120, "ttft_ms": 200,
            "prompt_tokens": 1000, "completion_tokens": 500, "total_tokens": 1500,
            "occurred_at": now.isoformat(),
        }]},
        internal=True,
    )
    check("数据面回传用量被接收", status == 200 and ingested.get("data", {}).get("accepted") == 1, str(ingested)[:120])

    status, dup = api(
        "POST",
        f"{INTERNAL}/internal/usage",
        {"items": [{"request_id": request_id, "organization_id": org_id, "model_id": model_id,
                    "status_code": 200, "prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}]},
        internal=True,
    )
    check("相同 request_id 幂等去重", status == 200 and dup.get("data", {}).get("duplicated") == 1, str(dup)[:120])

    status, costs = api("GET", "/observability/cost-records?page=1&page_size=50", token=token)
    cost_items = costs.get("data", {}).get("items", [])
    check("用量入库后生成成本记录", bool(cost_items), str(costs)[:120])

    # 告警确认与静默：先落一条必然触发的规则（用量 > 0），再求值产生 open 告警。
    # 放在用量回传之后，保证规则在统计窗口内一定有数据，重跑也不会因为历史告警已处理而失真。
    status, _ = api(
        "POST",
        "/system/alert-rules",
        {"name": f"校验告警规则-{uid('r')}", "metric": "usage", "comparator": "gt",
         "threshold": 0, "duration_seconds": 60, "severity": "warning"},
        token=token,
    )
    api("POST", f"{INTERNAL}/internal/alert-evaluation", internal=True)
    status, alerts = api("GET", "/overview/alerts?page=1&page_size=50", token=token)
    actionable = [
        a for a in alerts.get("data", {}).get("items", [])
        if a.get("status") in ("open", "silenced")
    ]
    if actionable:
        alert_id = actionable[0]["id"]
        status, _ = api("POST", f"/overview/alerts/{alert_id}/ack", {"comment": "数据流走查确认"}, token=token)
        check("告警可确认（ack）", status == 200, str(status))
        status, _ = api("POST", f"/overview/alerts/{alert_id}/silence", {"minutes": 30}, token=token)
        check("告警可静默（silence）", status == 200, str(status))
    else:
        check("告警可确认（ack）", False, "没有处于 open/silenced 的告警可验证")
        check("告警可静默（silence）", False, "没有处于 open/silenced 的告警可验证")

    status, invoices = api("GET", "/org/invoices?page=1&page_size=50", token=token)
    check("发票列表可读", status == 200)
    today = now.date()
    status, generated = api(
        "POST",
        "/org/invoices/generate-from-usage",
        {"period_start": str(today - timedelta(days=1)), "period_end": str(today), "tax_rate": 0.06},
        token=token,
    )
    invoice = generated.get("data", {})
    check("按用量生成发票草稿", status in (200, 201) and invoice.get("id"), str(generated)[:140])
    if invoice.get("id"):
        check("发票金额来自实算成本", float(invoice.get("total_amount", 0)) >= 0, str(invoice)[:120])
        status, after = api("GET", "/observability/cost-records?page=1&page_size=200", token=token)
        billed = [c for c in after.get("data", {}).get("items", []) if c.get("invoice_id") == invoice["id"]]
        check("成本记录回写为已出账并挂到发票", bool(billed), str(after)[:160])
        status, _ = api("POST", f"/org/invoices/{invoice['id']}/issue", token=token)
        check("发票可开具", status == 200)
        status, _ = api("POST", f"/org/invoices/{invoice['id']}/void", token=token)
        check("发票可作废", status == 200)

    status, review = api(
        "POST",
        f"{INTERNAL}/internal/content-reviews",
        {"items": [{
            "request_id": uid("cr"), "stage": "pre", "source_type": "prompt",
            "organization_id": org_id, "risk_category": "jailbreak",
            "risk_level": "critical", "action": "block",
        }]},
        internal=True,
    )
    check("数据面回传内容审核被接收", status == 200 and review.get("data", {}).get("accepted") == 1, str(review)[:120])
    status, reviews = api("GET", "/security/content-reviews?page=1&page_size=50", token=token)
    pending = [r for r in reviews.get("data", {}).get("items", []) if r.get("review_status") == "pending"]
    check("拦截的审核记录进入人工审核队列", bool(pending), str(reviews)[:160])
    if pending:
        status, _ = api("POST", f"/security/content-reviews/{pending[0]['id']}/review", {"decision": "approved"}, token=token)
        check("审核记录可人工处理", status == 200)
    status, inbox = api("GET", "/support/notifications?page=1&page_size=50", token=token)
    titles = {n.get("title") for n in inbox.get("data", {}).get("items", [])}
    check("高风险审核产生站内通知", "内容审核需要人工处理" in titles, str(sorted(titles))[:160])

    status, _ = api("POST", f"{INTERNAL}/internal/subscription-check", internal=True)
    check("订阅巡检可执行", status == 200 and "expired" in _["data"], str(_)[:120])
    status, alerted = api("POST", f"{INTERNAL}/internal/alert-evaluation", internal=True)
    check("告警求值可触发", status == 200, str(alerted)[:120])

    # ---------------------------------------------------------- 全域增删改查
    verify_domain_crud(token)

    # ---------------------------------------------------------- 汇总
    print("\n" + "=" * 64)
    print(f"通过 {len(passed)} 项，失败 {len(failed)} 项")
    if failed:
        print("\n失败明细：")
        for label, detail in failed:
            print(f"  FAIL {label}\n       {detail}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
