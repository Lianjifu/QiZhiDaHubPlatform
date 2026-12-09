<p align="center">
  <img src="./docs/images/brand/logo-wordmark.svg" alt="企智搭 · 管理中枢" width="320" />
</p>

<p align="center">
  <strong>企业级 AI 网关控制面 · 统一治理底座</strong><br/>
  把模型接入、统一路由、流量配额与成本出账收进同一个控制面，让每一次调用可控、可核算、可追溯。
</p>

<p align="center">
  <em>调用可控 · 成本可算 · 变更可审</em>
</p>

<p align="center">
  <a href="#快速开始"><img alt="Quick Start" src="https://img.shields.io/badge/Quick%20Start-3%20min-6828d8?style=for-the-badge" /></a>
  <a href="#功能模块"><img alt="Domains" src="https://img.shields.io/badge/Domains-10%20Ready-f87818?style=for-the-badge" /></a>
  <a href="#技术架构"><img alt="Tables" src="https://img.shields.io/badge/Tables-38-0f766e?style=for-the-badge" /></a>
  <a href="https://github.com/Lianjifu/QiZhiDaDaHubPlatform/blob/main/LICENSE"><img alt="License" src="https://img.shields.io/badge/License-AGPL--3.0-blue?style=for-the-badge" /></a>
</p>

<p align="center">
  <a href="#项目介绍">项目介绍</a> ·
  <a href="#产品价值">产品价值</a> ·
  <a href="#核心能力">核心能力</a> ·
  <a href="#快速开始">快速开始</a> ·
  <a href="#控制台一览">控制台一览</a> ·
  <a href="#功能模块">功能模块</a> ·
  <a href="#技术架构">技术架构</a> ·
  <a href="#部署与校验">部署与校验</a>
</p>

---

## <img src="./docs/images/icons/book.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> 项目介绍

**企智搭（QIZHIDA）· 管理中枢（DaHub）** 是一个面向企业组织的 **AI 网关控制面**：把模型厂商、凭证、模型目录、路由规则、限流额度、成本与合规策略，装配成一条**可被业务系统直接调用**的 AI 能力通道，在受控边界内完成每一次调用。

> 与「模型广场」「Prompt 玩具」不同，企智搭以「**调用可控、成本可算、变更可审**」为中心运营：能力先纳管再放行，规则先声明再生效，改动先审批再落地。

| 我们是 | 我们不是 |
|--------|----------|
| 以「调用可控、成本可算、变更可审」为中心的治理控制面 | 模型广场、Prompt 玩具或裸跑的模型代理 |
| 全链路留痕的用量与成本账本 | 只统计 token、不对账的看板 |
| 事前关卡 + 事后审计的变更管控 | 改完再说、先改后补的运维方式 |
| 面向企业多租户的 RBAC 与额度治理 | 只区分「登录 / 未登录」的权限模型 |

**开箱即用**：一条命令写入演示数据——厂商、模型、路由、限流、调用明细、成本与告警全部落到真实数据库，控制台 38 个页面直接读库，不做假数据。

---

## <img src="./docs/images/icons/gem.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> 产品价值

### 我们相信什么

| 我们相信 | 落地形态 |
|----------|----------|
| **每一次调用都该被授权** | 68 个细粒度权限点、10 个业务域的 RBAC、租户隔离在数据访问层强制注入 |
| **每一次调用都该被算清** | 入库即算：去重 → 用量 → 单价算成本 → 三维度扣额度，一条链路不出事务 |
| **每一次改动都该被审过** | 受管控资源的修改必须走「变更申请 → 审批 → 执行 → 可回滚」，事后审计只读留痕 |

### 三大产品价值

| 支柱 | 含义 | 落地 |
|------|------|------|
| <img src="./docs/images/icons/shield-fill.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> **调用可控** | 守住身份、权限、配额与执行边界 | RBAC 权限点隔离、限流与算力额度、缓存与灰度、变更审批关卡、审计留痕 |
| <img src="./docs/images/icons/graph.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> **成本可算** | 让每一次调用的花费可度量、可归属 | 调用明细 / 用量记录 / 成本记录三层账本、单价目录、订阅套餐与发票出账 |
| <img src="./docs/images/icons/rocket.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> **变更可审** | 让每一次改动都可追责、可回滚 | 事前审批 + 事后审计双保险，密钥吊销等止血动作始终放行 |

### 价值流转

```text
能力接入（厂商 / 凭证 / 模型） → 路由与限额声明 → 调用放行与计量 → 成本出账 → 审计与复盘
```

---

## <img src="./docs/images/icons/sparkles-fill.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> 核心能力

### <img src="./docs/images/icons/cpu.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> 模型接入 · 统一路由

**先纳管，再放行。** 厂商、凭证、模型目录与虚拟模型统一纳管，路由规则、重试降级与灰度发布一处配置。

- **厂商与凭证**：凭证加密存储、列表脱敏，明文只在创建时返回一次
- **模型目录**：对外计价的单价与上下文上限在此声明，是成本计算的唯一依据
- **路由规则**：按模型 / 组织 / 优先级匹配，支持重试降级、熔断与灰度发布
- **虚拟模型**：对外发布的服务名与真实模型的映射，业务方不必感知底层切换

### <img src="./docs/images/icons/sliders.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> 流量配额 · 成本出账

**用量即成本，额度即闸门。** 限流规则、算力额度与缓存策略管住用量，用量记录、成本记录到发票出账逐笔可核。

- **三层限流**：组织 / 成员 / 密钥三个维度独立配额，超限即拒
- **入库即算**：数据面回传调用后，同一事务内完成去重 → 用量 → 成本 → 扣减额度
- **账本一致**：调用明细、用量记录、成本记录同源；发票由未出账的成本记录生成草稿，不是人工填的金额
- **订阅生命周期**：套餐、订阅与到期巡检，到期提醒进站内通知收件箱

### <img src="./docs/images/icons/shield-fill.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> 安全合规 · 变更审计

**事前设关卡，事后留证据。** 护栏规则、内容审核与数据合规策略拦截风险，路由、凭证与密钥的改动走审批并留痕。

- **护栏与审核**：输入输出策略命中即拦截或转人工，内容审核结果批量回传
- **变更管控**：受管控资源（默认 route / quota / credential / apikey）的修改被拒绝，必须先申请后审批
- **止血优先**：厂商凭证与开放平台密钥的吊销始终放行——泄露后的应急动作不能被审批挡住
- **审计只读**：审计日志记录每一次变更的申请人、审批人、前后值与来源

### <img src="./docs/images/icons/archive.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> 组织与账户

**租户边界写在数据访问层。** 组织、部门、成员、角色、权限点码表、套餐订阅与发票，构成企业的账户底座。

- **多租户隔离**：repository 层强制注入 `organization_id`，跨租户只影响读范围，写入始终归操作者所在组织
- **RBAC**：68 个权限点按业务域编码，角色是权限点的集合，超管持有全部
- **软删统一**：所有表带 `is_deleted` 标记，删除即置位，历史数据可追溯

### <img src="./docs/images/icons/broadcast.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> 观测与运营支持

**异常自己找人。** 告警规则按指标窗口求值，命中即生成告警并投递；公告、工单与站内通知构成对外服务闭环。

- **告警求值**：`error_rate` / `latency_p95` / `ttft` / `usage` / `cost` / `quota` 六类指标，同一时间桶内同一规则不重复告警
- **通知收件箱**：站内记录必生成，邮件 / Webhook / 钉钉 / 飞书 / 企业微信作为附加投递，投递失败只记录不阻断
- **运营支持**：公告、工单、站内通知三件套

---

## <img src="./docs/images/icons/rocket.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> 快速开始

本机联调最短路径，**约 3 分钟**：

```bash
# 1) 后端：装依赖 → 建表 → 写种子 → 起服务
uv sync --python 3.12 --extra dev
cp .env.example .env
uv run alembic upgrade head
uv run python -m app.db.seed          # 权限点 / 内置角色 / 超管 / 默认组织
uv run python scripts/seed_business_data.py   # 业务演示数据（幂等，--reset 可重来）
uv run uvicorn app.main:app --reload   # http://127.0.0.1:8000

# 2) 前端：另开一个终端
cd frontend && npm install && npm run dev   # http://127.0.0.1:5173
```

打开 http://127.0.0.1:8000/docs 查看 OpenAPI（108 条对外路径）；控制台 http://127.0.0.1:5173 ，用 `admin` / `Admin@123456` 登录（生产必须改）。

**验收清单**：

1. **运营总览** → 今日调用量 / Token 消耗 / 今日成本都有数，图表与配额仪表正常渲染
2. **模型资源 → 模型目录** → 厂商与模型列表有数据，能新建一条模型（单价决定后续成本计算）
3. **观测与成本 → 成本记录** → 成本由用量与单价算出来，不是手填的
4. **路由策略 → 路由规则** → 受管控资源的修改会被拒绝，走「变更与审计 → 变更申请」提交并审批
5. **账号菜单 → 平台设置** → 二级菜单能跳到品牌与界面 / 通知渠道 / 告警规则 / 开放平台密钥

---

## <img src="./docs/images/icons/device-desktop.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> 控制台一览

| 登录 | 运营总览 |
|:---:|:---:|
| <img src="./docs/images/product/login.png" alt="登录页" /> | <img src="./docs/images/product/dashboard.png" alt="运营总览" /> |
| 品牌叙事区 + 工作台表单区，演示账号来自数据库 | KPI、用量与 Token 趋势、额度仪表 |

| 模型目录 | 成本记录 |
|:---:|:---:|
| <img src="./docs/images/product/models.png" alt="模型目录" /> | <img src="./docs/images/product/cost.png" alt="成本记录" /> |
| 厂商 / 模型统一纳管，单价即计价依据 | 成本由用量与单价算出，可归属到密钥 |

| 路由规则 | 品牌与界面 |
|:---:|:---:|
| <img src="./docs/images/product/routing.png" alt="路由规则" /> | <img src="./docs/images/product/brand.png" alt="品牌与界面" /> |
| 匹配、重试降级、熔断与灰度一处配置 | 平台级外观配置，主色与页脚直连登录页 |

> 原图：[`docs/images/product/`](docs/images/product/)；资产说明见 [`docs/images/README.md`](docs/images/README.md)。

---

## <img src="./docs/images/icons/map.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> 功能模块

侧边栏按**治理工作顺序**组织；平台级配置（品牌 / 渠道 / 告警规则 / 密钥）不进侧边栏，收在右下角账号菜单里。

### 导航信息架构

```text
概览                                                ← 度量入口
模型资源                                            ← 能力供给
路由策略 · 流量管控                                  ← 调用编排与闸门
观测与成本                                          ← 用量 / 成本 / 指标
安全合规 · 变更与审计                                ← 风险拦截与证据
组织与账户                                          ← 租户 / RBAC / 账单
账号菜单 → 平台设置（品牌 · 通知渠道 · 告警规则 · 开放平台密钥）
```

**角色可见性**（摘要）：`platform_admin` 全量；运营角色侧重模型资源与观测；审计角色只读；业务观察员只读。权限点码表见 [架构方案](docs/架构方案.md)。

### 业务域与页面

| 域 | 前缀 | 页面 |
|---|---|---|
| 概览 | `/overview` | 运营总览 · 异常与告警 |
| 模型资源 | `/catalog` | 模型厂商 · 厂商凭证 · 模型目录 · 虚拟模型 |
| 路由策略 | `/routing` | 路由规则 · 重试降级与熔断 · 灰度发布 |
| 流量管控 | `/traffic` | 限流规则 · 算力额度 · 缓存策略 · 网关实例 |
| 观测与成本 | `/observability` | 调用明细 · 用量记录 · 成本记录 · 调用指标 |
| 安全合规 | `/security` | 护栏规则 · 内容审核 · 数据合规策略 · 风险报告 |
| 变更与审计 | `/audit` | 审计日志 · 变更申请 |
| 组织与账户 | `/org` | 组织 · 部门 · 成员 · 角色 · 权限点码表 · 套餐 · 订阅 · 发票 |
| 平台设置 | `/system` | 品牌与界面 · 通知渠道 · 告警规则 · 开放平台密钥 |
| 运营支持 | `/support` | 公告 · 工单 · 站内通知 |

### 域间关系

```mermaid
flowchart LR
  subgraph Supply["能力供给"]
    C[模型资源]
  end
  subgraph Orch["调用编排"]
    R[路由策略]
    T[流量管控]
  end
  subgraph Measure["度量与账本"]
    O[观测与成本]
    G[概览]
  end
  subgraph Govern["治理与证据"]
    S[安全合规]
    A[变更与审计]
    ORG[组织与账户]
  end

  C --> R --> T
  T --> O --> G
  T --> A
  R --> A
  ORG -.租户与权限.-> C
  ORG -.配额归属.-> T
  S -.拦截结果.-> O
  A -.审批放行.-> R
```

---

## <img src="./docs/images/icons/construction.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> 技术架构

### 后端分层

```text
api → service → repository → model
              ↑
           schemas
```

| 目录 | 职责 |
|------|------|
| `app/api` | 路由、参数解析、鉴权声明（`v1/` 业务路由、`public.py` 公开只读接口、`internal.py` 数据面接口） |
| `app/services` | 业务编排、事务边界、领域规则 |
| `app/repositories` | 数据访问、租户隔离 |
| `app/models` | ORM 实体（38 张表，统一软删） |
| `app/schemas` | Pydantic 输入输出契约 |
| `app/core` | 配置、日志、异常、响应、分页、安全、权限、加密、时间、统计（零内部依赖） |
| `app/db` | 基类与会话、种子数据 |
| `app/middleware` | 请求 ID、访问日志、审计留痕 |

**技术栈**：Python 3.12 · FastAPI · SQLAlchemy 2.0 (async) · Alembic · Pydantic v2 · uv · pytest · ruff
开发用 SQLite（`aiosqlite`），生产用 PostgreSQL（`asyncpg`），改 `DATABASE_URL` 即可，代码不含方言分支。

### 前端工程

**技术栈**：Vue 3.5 · Vite 6 · TypeScript 5.8 · Element Plus 2.14 · Pinia 3 · vue-router 4 · axios · ECharts 5

```
frontend/src/
├── api/        # axios 客户端（令牌存储、静默请求）+ 资源与公开接口封装
├── resources/  # ResourceDef 描述符：列、表单字段、权限点、专属动作
├── views/      # 38 个页面
├── components/ # CrudPage / ResourceTable / FormDialog / EmptyState / BrandMark…
├── layouts/    # DefaultLayout：玻璃顶栏 + 折叠侧边栏 + 账号菜单
├── stores/     # Pinia：auth / app（主题与折叠状态）
└── styles/     # 设计令牌与全局样式
```

**核心约定**：新增一个标准资源只写一份 `ResourceDef` 描述符，`CrudPage.vue` 负责渲染——与后端 `build_crud_router` 生成器一一对应。前端不重复后端规则：状态机、计价、限额、审批流转以后端返回为准。

### 统一响应与错误码

```json
{ "code": 0, "message": "ok", "data": {}, "request_id": "b7f3..." }
```

| 异常 | HTTP | code | | 异常 | HTTP | code |
|---|---|---|---|---|---|---|
| `ValidationError` | 422 | 10001 | | `UnauthorizedError` | 401 | 49001 |
| `BusinessError` | 400 | 10002 | | `PermissionDeniedError` | 403 | 49002 |
| `NotFoundError` | 404 | 10400 | | `ConflictError` | 409 | 10409 |

### 数据面契约

数据面（网关引擎）是独立服务，只读配置快照、只写用量，**不得直连业务数据库**。

| 接口 | 说明 |
|------|------|
| `GET /internal/gateway-config?version=` | 增量拉取配置快照（含上游密钥，仅内网可达） |
| `POST /internal/gateway-instances/{id}/heartbeat` | 实例心跳 |
| `POST /internal/usage` | 批量回传用量，幂等去重 |
| `POST /internal/content-reviews` | 批量回传内容审核结果，幂等去重 |
| `POST /internal/alert-evaluation` | 触发告警求值 |
| `POST /internal/subscription-check` | 订阅生命周期巡检 |

内部接口使用 `X-Gateway-Token` 头鉴权，不出现在对外 OpenAPI 文档中。

---

## <img src="./docs/images/icons/tools.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> 部署与校验

### 端口

| 服务 | 端口 |
|------|------|
| DaHub 后端 | **8000** |
| Vite 开发服务器 | **5173** |

### 环境变量

复制 `.env.example` 为 `.env` 后按需修改：

| 变量 | 说明 |
|------|------|
| `APP_ENV` | `development` / `production`；生产下演示账号接口返回 404 |
| `DATABASE_URL` | 开发 `sqlite+aiosqlite:///./data/dahun.db`，生产 `postgresql+asyncpg://…` |
| `SECRET_KEY` | 签发 JWT，生产必须换成 32 字节以上随机串 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` / `REFRESH_TOKEN_EXPIRE_DAYS` | 访问令牌 / 刷新令牌有效期 |
| `CORS_ORIGINS` | 允许的前端来源 |
| `SUPER_ADMIN_EMAIL` / `SUPER_ADMIN_PASSWORD` | 平台超管初始账号（生产必须改） |
| `INTERNAL_API_TOKEN` | 数据面访问 `/internal` 接口的凭据 |
| `CHANGE_APPROVAL_RESOURCES` | 受变更管控的资源类型，置空数组整体关闭管控 |

### 校验脚本

| 脚本 | 作用 |
|------|------|
| `scripts/verify_data_flow.py` | **全链路数据流校验**：按前端页面的调用顺序走一遍「登录 → 10 个业务域 → 跨模块链路」，170 项断言 |
| `scripts/check_frontend_contract.py` | **前后端字段契约校验**：把前端资源描述符的表单字段与后端 OpenAPI 的创建 / 更新请求体逐条比对（27 个资源），拦截「后端必填前端没有」与「前端字段后端不认」 |
| `scripts/seed_business_data.py` | **业务演示数据**：厂商 / 模型 / 路由 / 限流 / 调用明细 / 成本 / 告警等，幂等可重复执行 |

```bash
# 走前端代理验证真实链路
uv run python scripts/verify_data_flow.py http://127.0.0.1:5173/api/v1

# 静态契约校验，不需要起服务
uv run python scripts/check_frontend_contract.py
```

---

## <img src="./docs/images/icons/check-circle-fill.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> 验证与常见问题

```bash
uv run pytest -q                             # 59 个用例
uv run ruff check app tests
cd frontend && npx vitest run                # 52 个用例
cd frontend && npm run lint && npm run typecheck && npm run build
```

| 现象 | 处理 |
|------|------|
| 控制台页面空列表 | 先跑 `scripts/seed_business_data.py`；页面全部读库，没有内置假数据 |
| 登录后一直跳回登录页 | 令牌过期或 `SECRET_KEY` 变了；清掉 localStorage / sessionStorage 重登 |
| 提示「用户名或密码错误」 | 演示口令统一是 `Admin@123456`；`--reset` 会重写种子成员口令 |
| 改了路由规则提示被拦下 | 变更管控默认开启，走「变更与审计 → 变更申请」审批，或调整 `CHANGE_APPROVAL_RESOURCES` |
| 成本记录为空 | 成本由用量与模型单价算出；确认模型目录有单价、且有调用明细 |
| 登录页品牌没变 | 品牌来自 `平台设置 → 品牌与界面`，主色覆盖 `--brand`；接口失败会回落默认靛紫 |
| 演示账号卡片不见了 | 生产环境（`APP_ENV=production`）下 `/public/demo-accounts` 故意返回 404 |

---

## <img src="./docs/images/icons/book.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> 文档索引

| 文档 | 用途 |
|------|------|
| [`docs/架构方案.md`](docs/架构方案.md) | 业务域拆分、数据模型、权限体系、链路设计 |
| [`docs/前端方案.md`](docs/前端方案.md) | 前端工程结构、资源描述符约定、页面清单 |
| [`docs/前端视觉方案.md`](docs/前端视觉方案.md) | 设计令牌、布局骨架、组件改造与验收标准 |
| [`docs/种子数据与测试方案.md`](docs/种子数据与测试方案.md) | 种子数据口径、用例设计、校验脚本 |
| [`frontend/README.md`](frontend/README.md) | 前端工程说明 |

---

## <img src="./docs/images/icons/heart-fill.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> 贡献与社区

- **问题反馈**：[Issue Tracker](https://github.com/Lianjifu/QiZhiDaDaHubPlatform/issues)
- **功能建议**：[Discussions](https://github.com/Lianjifu/QiZhiDaDaHubPlatform/discussions)
- **代码贡献**：欢迎 PR；先读 [`docs/架构方案.md`](docs/架构方案.md) 与 [`docs/前端方案.md`](docs/前端方案.md)

### 开发约定

- 提交前：后端 `uv run pytest -q` + `uv run ruff check app tests`；前端 `npm run lint && npm run typecheck && npm run test && npm run build`
- 后端改动必须走分层：`api` 不写 try/except，事务边界在 `service`，repository 只 flush 不 commit
- 前端新增标准资源只写一份 `ResourceDef` 描述符，不在页面里重复写字段与权限
- 破坏性变更：在 [架构方案](docs/架构方案.md) 与本 README 同步更新口径

### 安全披露

发现安全漏洞请**不要**直接提公开 Issue；通过邮箱或私聊联系维护团队。

---

## <img src="./docs/images/icons/file.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> 许可证

本项目基于 **AGPL-3.0** 开源。详见 [`LICENSE`](LICENSE)。

商业授权 / OEM 集成 / 闭源分发：请通过 Issue 联系维护团队。

---

<p align="center">
  <sub>企智搭 · 管理中枢 · 由团队 <img src="./docs/images/icons/heart-fill.svg" width="16" height="16" align="absmiddle" style="margin-right:6px;vertical-align:middle" alt=""> 维护</sub><br/>
  <sub><a href="#top">⬆ 返回顶部</a></sub>
</p>
