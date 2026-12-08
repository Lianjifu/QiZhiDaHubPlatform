# 企智搭 · 管理中枢（DaHub）前端

控制台前端工程。完整设计见 [docs/前端方案.md](../docs/前端方案.md)。

## 快速开始

```bash
# 1. 安装依赖
npm install

# 2. 启动后端（另开一个终端，仓库根目录）
uv run uvicorn app.main:app --reload

# 3. 启动前端（Vite 已把 /api 代理到 http://127.0.0.1:8000）
npm run dev
```

打开 http://127.0.0.1:5173 ，默认账号 `admin` / `Admin@123456`。

## 常用命令

```bash
npm run dev         # 开发服务器（端口 5173，代理 /api 到后端）
npm run build       # 生产构建，产物在 dist/
npm run preview     # 预览生产构建
npm run typecheck   # vue-tsc 类型检查
npm run lint        # ESLint 检查
npm run test        # Vitest 单元与组件测试
```

## 目录结构

```
src/
├── api/         # 请求层：axios 实例、统一响应解包、错误归一、401 处理
├── components/  # 通用组件：CrudPage / FormDialog / ResourceTable / PageHeader / StatCard
├── resources/   # 资源配置描述符（页面的数据契约）
├── router/      # 菜单树与路由表（menu.ts 是唯一来源）
├── stores/      # Pinia：会话（令牌/成员/权限点）与界面状态
├── types/       # 统一响应体与分页类型
├── utils/       # 格式化、字典、权限判定
└── views/       # 10 个业务域的页面
```

## 两条核心约定

1. **新增一个标准资源只写一份描述符**：`src/resources/<域>.ts` 里定义 `ResourceDef`（列、表单字段、权限点、行内操作、额外弹窗），`CrudPage.vue` 负责渲染。这与后端 `build_crud_router` 生成器是一一对应的。
2. **前端不重复后端规则**：状态机、计价、限额、审批流转一律以后端返回为准；前端只做展示与交互，权限点仅用于收敛界面，后端始终是最终裁决者。
