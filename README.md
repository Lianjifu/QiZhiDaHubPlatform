# 企智搭 · 管理中枢 (DaHub)

企智搭全家族的 **AI 网关控制面 + 统一治理底座**。对外收敛所有 AI 能力调用，对内统一治理组织、权限、额度、成本与合规。

> 完整设计见 [docs/架构方案.md](docs/架构方案.md)

---

## 快速开始

```bash
# 1. 安装依赖（uv 会自动创建 .venv 并安装 Python 3.12）
uv sync --python 3.12 --extra dev

# 2. 准备环境变量
cp .env.example .env

# 3. 建表（初始迁移已随仓库提供）
uv run alembic upgrade head

# 4. 种子数据（权限点、内置角色、超管、默认组织与套餐、公共厂商）
uv run python -m app.db.seed

# 5. 启动
uv run uvicorn app.main:app --reload
```

打开 http://127.0.0.1:8000/docs 查看 OpenAPI 文档（106 条路径 / 11 组路由）。

默认超管账号：`admin` / `Admin@123456`（生产必须改）。

---

## 前端控制台

前端是独立工程，在 `frontend/` 目录（Vue 3 + Vite + TypeScript + Element Plus），覆盖 10 个业务域共 38 个页面。

```bash
cd frontend
npm install
npm run dev        # http://127.0.0.1:5173 ，/api 已代理到后端 8000
```

设计与约定见 [docs/前端方案.md](docs/前端方案.md)，工程说明见 [frontend/README.md](frontend/README.md)。

**核心约定**：新增一个标准资源只写一份 `ResourceDef` 描述符（列、表单字段、权限点、额外操作），`CrudPage.vue` 负责渲染——与后端 `build_crud_router` 生成器一一对应。前端不重复后端规则：状态机、计价、限额、审批流转以后端返回为准。

**质量门禁**：`npm run lint` + `npm run typecheck` + `npm run test`（29 个用例）+ `npm run build` 全绿方可提交。

---

## 校验脚本

| 脚本 | 作用 |
|---|---|
| `scripts/verify_data_flow.py` | **全链路数据流校验**：按前端页面的调用顺序走一遍「登录 → 10 个业务域 → 跨模块链路」，共 103 项断言。可指向 Vite 代理地址以验证前端实际走的链路 |
| `scripts/check_frontend_contract.py` | **前后端字段契约校验**：把前端资源描述符的表单字段与后端 OpenAPI 的创建/更新请求体逐条比对，拦截「后端必填前端没有」与「前端字段后端不认」 |

```bash
# 起后端与前端后，跑全链路校验（走前端代理）
python scripts/verify_data_flow.py http://127.0.0.1:5173/api/v1

# 字段契约校验（静态，不需要起服务）
python scripts/check_frontend_contract.py
```

---

## 技术栈

Python 3.12 · FastAPI · SQLAlchemy 2.0 (async) · Alembic · Pydantic v2 · uv · pytest

开发用 SQLite（`aiosqlite`），生产用 PostgreSQL（`asyncpg`），改 `DATABASE_URL` 即可，代码不含方言分支。

---

## 分层结构

```
api → service → repository → model
              ↑
           schemas
```

| 目录 | 职责 |
|---|---|
| `app/api` | 路由、参数解析、鉴权声明 |
| `app/services` | 业务编排、事务边界、领域规则 |
| `app/repositories` | 数据访问、租户隔离 |
| `app/models` | ORM 实体（38 张表） |
| `app/schemas` | Pydantic 输入输出契约 |
| `app/core` | 配置、日志、异常、响应、分页、安全、权限、加密、统计（零内部依赖） |
| `app/db` | 基类与会话、种子数据 |
| `app/middleware` | 请求 ID、访问日志、审计留痕 |

关键约定：

- 事务边界在 service 层；repository 只 flush 不 commit
- 异常统一在 `core/exceptions.py` 定义，全局 handler 转换，api 层不写 try/except
- 租户隔离在 repository 层强制注入 `organization_id`；跨租户只影响**读**范围，写入始终归操作者所在组织
- `is_deleted` 软删标记挂在声明式基类上，所有表统一具备，删除即置位
- 权限点码表在 `core/permissions.py`，前后端共用

---

## 业务域（10 个）

| 域 | 前缀 | 说明 |
|---|---|---|
| 概览 | `/overview` | 运营数据总览、异常与告警中心 |
| 模型资源 | `/catalog` | 厂商、凭证、模型目录、虚拟模型 |
| 路由策略 | `/routing` | 路由规则、重试降级熔断、灰度发布 |
| 流量管控 | `/traffic` | 限流、算力额度、缓存策略、网关实例 |
| 观测与成本 | `/observability` | 调用明细、用量、成本、指标 |
| 安全合规 | `/security` | 护栏、内容审核、数据合规、风险报告 |
| 变更与审计 | `/audit` | 审计日志、变更申请与审批 |
| 组织与账户 | `/org` | 组织、部门、成员、RBAC、订阅账单 |
| 平台设置 | `/system` | 品牌、通知渠道、告警规则、开放平台密钥 |
| 运营支持 | `/support` | 公告、工单、站内通知 |

---

## 统一响应

```json
{ "code": 0, "message": "ok", "data": {}, "request_id": "b7f3..." }
```

分页 `data` 为 `{ items, total, page, page_size }`。错误时 `code != 0`、`data` 为 `null`（参数校验错误附带字段明细）。

---

## 三条关键运行链路

**用量 → 成本 → 额度**（入库即算）
数据面回传调用后，控制面在同一事务内完成：按 `request_id` 幂等去重 → 落调用明细与用量记录 → 按模型目录单价算成本 → 扣减组织/成员/密钥三个维度的额度 → 更新密钥最后使用时间。

**站内通知收件箱**
告警、公告、订阅到期提醒、内容审核待办统一落 `notifications`，站内记录必生成，邮件 / Webhook / 钉钉 / 飞书 / 企业微信作为附加投递（失败只记录不阻断）。成员通过 `/support/notifications` 查看未读、标记已读。

**账单与用量同源**
`POST /org/invoices/generate-from-usage` 汇总期间内未出账的 `cost_records` 生成发票草稿，并把成本记录标记为已出账并挂到发票上；账单金额来自实算用量而非人工填写。

**告警规则求值**
`POST /internal/alert-evaluation` 按规则统计窗口内的指标（`error_rate` / `latency_p95` / `ttft` / `usage` / `cost` / `quota`）并与阈值比较，命中则生成告警。同一时间桶内同一规则不重复告警。

**变更管控（事前关卡）**
`CHANGE_APPROVAL_RESOURCES` 列出受管控的资源类型，**默认开启**（`route` / `quota` / `credential` / `apikey`）。这些资源的修改被拒绝，必须走「变更申请 → 审批 → 执行 →（可回滚）」。

吊销类操作始终放行：厂商凭证与开放平台密钥的删除（吊销）不受管控——密钥泄露后的应急止血动作不能被审批流程挡住。`route` / `quota` 的删除受管控。置 `CHANGE_APPROVAL_RESOURCES=[]` 可整体关闭。

---

## 数据面契约

数据面（网关引擎）是独立服务，只读配置快照、只写用量，**不得直连业务数据库**。

| 接口 | 说明 |
|---|---|
| `GET /internal/gateway-config?version=` | 增量拉取配置快照（含上游密钥，仅内网可达） |
| `POST /internal/gateway-instances/{id}/heartbeat` | 实例心跳 |
| `POST /internal/usage` | 批量回传用量，幂等去重 |
| `POST /internal/content-reviews` | 批量回传内容审核结果，幂等去重 |
| `POST /internal/alert-evaluation` | 触发告警求值 |
| `POST /internal/subscription-check` | 订阅生命周期巡检 |

内部接口使用 `X-Gateway-Token` 头鉴权，不出现在对外 OpenAPI 文档中。

---

## 测试与验证

```bash
uv run pytest -q        # 33 个用例
uv run ruff check app tests
```

用例覆盖：健康检查、登录与登出、鉴权拦截（401/403）、统一响应体、CRUD 往返与冲突、软删可见性、密钥明文只返回一次、凭证加密与脱敏、用量幂等与成本计算、额度扣减、告警求值与去重、变更申请审批执行回滚、邀请返回初始口令、改密使旧令牌失效、审计留痕、跨租户隔离。

---

## 常用命令

```bash
uv run alembic revision --autogenerate -m "描述"   # 生成迁移
uv run alembic upgrade head                        # 应用迁移
uv run ruff check app tests                        # 静态检查
uv run ruff format app tests                       # 格式化
```
