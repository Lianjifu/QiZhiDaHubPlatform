# 企智搭 · 管理中枢 (DaHub)

企智搭全家族的 **AI 网关控制面 + 统一治理底座**。对外收敛所有 AI 能力调用，对内统一治理组织、权限、额度、成本与合规。

| 维度 | 规模 |
|---|---|
| 业务域 | 10 个 |
| 数据表 | 38 张 |
| 权限点 | 68 个细粒度权限码 |
| 后端接口 | 108 条路径（另含 6 条仅内网可达的数据面接口） |
| 控制台页面 | 38 个（Vue 3 + Vite + Element Plus） |

**文档索引**

| 文档 | 内容 |
|---|---|
| [docs/架构方案.md](docs/架构方案.md) | 业务域拆分、数据模型、权限体系、链路设计 |
| [docs/前端方案.md](docs/前端方案.md) | 前端工程结构、资源描述符约定、页面清单 |
| [docs/前端视觉方案.md](docs/前端视觉方案.md) | 设计令牌、布局骨架、组件改造与验收标准 |
| [docs/种子数据与测试方案.md](docs/种子数据与测试方案.md) | 种子数据口径、用例设计、校验脚本 |

---

## 快速开始

### 后端

```bash
# 1. 安装依赖（uv 会自动创建 .venv 并安装 Python 3.12）
uv sync --python 3.12 --extra dev

# 2. 准备环境变量
cp .env.example .env

# 3. 建表（初始迁移已随仓库提供）
uv run alembic upgrade head

# 4. 基础种子：权限点、内置角色、超管、默认组织与套餐、公共厂商
uv run python -m app.db.seed

# 5. 业务演示数据（可选，脚本幂等，可重复执行）
uv run python scripts/seed_business_data.py            # 增量写入
uv run python scripts/seed_business_data.py --reset    # 先清空业务表再写入

# 6. 启动
uv run uvicorn app.main:app --reload
```

打开 http://127.0.0.1:8000/docs 查看 OpenAPI 文档。

默认超管账号：`admin` / `Admin@123456`（生产必须改）。种子数据里的演示账号统一使用同一口令，登录页的「演示账号」卡片直接来自数据库。

### 前端控制台

前端是独立工程，位于 `frontend/` 目录。

```bash
cd frontend
npm install
npm run dev        # http://127.0.0.1:5173 ，/api 已代理到后端 8000
```

| 命令 | 作用 |
|---|---|
| `npm run dev` | 开发服务器 |
| `npm run lint` | ESLint 检查 |
| `npm run typecheck` | `vue-tsc --noEmit` 类型检查 |
| `npm run test` | Vitest（52 个用例） |
| `npm run build` | 生产构建 |

---

## 技术栈

**后端**：Python 3.12 · FastAPI · SQLAlchemy 2.0 (async) · Alembic · Pydantic v2 · uv · pytest · ruff

开发用 SQLite（`aiosqlite`），生产用 PostgreSQL（`asyncpg`），改 `DATABASE_URL` 即可，代码不含方言分支。

**前端**：Vue 3.5 · Vite 6 · TypeScript 5.8 · Element Plus 2.14 · Pinia 3 · vue-router 4 · axios · ECharts 5

---

## 分层结构

```
api → service → repository → model
              ↑
           schemas
```

| 目录 | 职责 |
|---|---|
| `app/api` | 路由、参数解析、鉴权声明（含 `v1/` 业务路由、`public.py` 公开只读接口、`internal.py` 数据面接口） |
| `app/services` | 业务编排、事务边界、领域规则 |
| `app/repositories` | 数据访问、租户隔离 |
| `app/models` | ORM 实体（38 张表） |
| `app/schemas` | Pydantic 输入输出契约 |
| `app/core` | 配置、日志、异常、响应、分页、安全、权限、加密、时间、统计（零内部依赖） |
| `app/db` | 基类与会话、种子数据 |
| `app/middleware` | 请求 ID、访问日志、审计留痕 |

关键约定：

- 事务边界在 service 层；repository 只 flush 不 commit
- 异常统一在 `core/exceptions.py` 定义，全局 handler 转换，api 层不写 try/except
- 租户隔离在 repository 层强制注入 `organization_id`；跨租户只影响**读**范围，写入始终归操作者所在组织
- `is_deleted` 软删标记挂在声明式基类上，所有表统一具备，删除即置位
- SQLite 存的是 naive datetime，跨时区比较前统一走 `core/time.py` 的 `as_utc()`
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

## 统一响应与错误码

```json
{ "code": 0, "message": "ok", "data": {}, "request_id": "b7f3..." }
```

分页 `data` 为 `{ items, total, page, page_size }`。错误时 `code != 0`、`data` 为 `null`（参数校验错误附带字段明细）。

| 异常 | HTTP | code |
|---|---|---|
| `ValidationError` | 422 | 10001 |
| `BusinessError` | 400 | 10002 |
| `UnauthorizedError` | 401 | 49001 |
| `PermissionDeniedError` | 403 | 49002 |
| `NotFoundError` | 404 | 10400 |
| `ConflictError` | 409 | 10409 |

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

## 登录与品牌

登录页在拿到令牌之前就要渲染，因此有两个**无需鉴权**的公开只读接口：

| 接口 | 说明 |
|---|---|
| `GET /api/v1/public/brand` | 返回 Logo、favicon、主色、登录背景、页脚文案；只暴露展示字段，`custom_css` / `custom_js` / `extra` 等可执行内容不对外 |
| `GET /api/v1/public/demo-accounts` | 演示账号列表（来自数据库中的真实成员，不含口令）；生产环境（`APP_ENV=production`）下返回 404 |

品牌主色会覆盖到页面的 `--brand` 与 `--el-color-primary`（含深浅档），接口失败时登录页回落内置默认，不弹错误提示。

---

## 前端控制台

**核心约定**：新增一个标准资源只写一份 `ResourceDef` 描述符（列、表单字段、权限点、额外操作），`CrudPage.vue` 负责渲染——与后端 `build_crud_router` 生成器一一对应。前端不重复后端规则：状态机、计价、限额、审批流转以后端返回为准。

**导航与账号**：侧边栏承载 9 个业务域分组；「平台设置」是平台级配置项，入口收在侧边栏底部的账号菜单里，与「修改密码」同级，二级菜单（品牌与界面 / 通知渠道 / 告警规则 / 开放平台密钥）用缩进加竖线表达层级。隐藏分组只影响导航入口，路由与权限点不变，全局搜索仍能搜到这些页面。

**会话**：「在本设备保持登录」是真实的存储策略切换——勾选写 `localStorage`（持久），不勾选写 `sessionStorage`（会话级）。

**质量门禁**：`npm run lint` + `npm run typecheck` + `npm run test`（52 个用例）+ `npm run build` 全绿方可提交。

---

## 测试与校验

```bash
uv run pytest -q                              # 59 个用例
uv run ruff check app tests

cd frontend && npx vitest run                 # 52 个用例

uv run python scripts/verify_data_flow.py     # 全链路数据流：170 项断言
uv run python scripts/check_frontend_contract.py   # 前后端字段契约：27 个资源，0 阻断
```

`verify_data_flow.py` 按前端页面的调用顺序走一遍「登录 → 10 个业务域 → 跨模块链路」，可以指向 Vite 代理地址以验证前端实际走的链路：

```bash
uv run python scripts/verify_data_flow.py http://127.0.0.1:5173/api/v1
```

后端用例覆盖：健康检查、登录与登出、鉴权拦截（401/403）、统一响应体、CRUD 往返与冲突、软删可见性、密钥明文只返回一次、凭证加密与脱敏、用量幂等与成本计算、额度扣减、告警求值与去重、变更申请审批执行回滚、邀请返回初始口令、改密使旧令牌失效、审计留痕、跨租户隔离、公开品牌与演示账号接口。

---

## 常用命令

```bash
uv run alembic revision --autogenerate -m "描述"   # 生成迁移
uv run alembic upgrade head                        # 应用迁移
uv run ruff check app tests                        # 静态检查
uv run ruff format app tests                       # 格式化
uv run python -m app.db.seed                       # 基础种子（幂等）
```
