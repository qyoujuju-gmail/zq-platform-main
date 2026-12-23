# zq-platform（芷青低代码平台）说明书

> 基于对两个代码版本通读后的汇总：`E:\ZQ`（产品版 **v2.1.0**，当前开发主线）与 `E:\zq-platform-main`（第三方交付基线 + 本地补丁版，承载古雷石化焊接业务）。
> 两个版本同源同架构，差异主要在功能完备度与交付形态，见 §9 对照表。

---

## 1. 平台定位

企业级低代码开发平台，**二次开发语言为 Python**。核心思路：**模型驱动**——表单/页面/报表均以元数据（数据库行）定义，平台运行时据此自动建物理表、自动生成 CRUD API、前端按元数据渲染，无需为每个业务表编写模型代码。

## 2. 技术栈（模板填空）

| 项 | 答案 | 证据 |
|---|---|---|
| **前端** | **Vue 3 + TypeScript + Vite 7 + Vben Admin 5（monorepo，pnpm + Turbo）+ Element Plus + Pinia**，fork 自 vue-vben-admin | `web/package.json`、`web/pnpm-workspace.yaml`、`web/apps/web-ele/package.json` |
| **后端框架** | **FastAPI 0.121（全异步，Python 3.12+）+ uvicorn**，pydantic 2 / pydantic-settings 做配置与校验 | `backend-fastapi/requirements.txt`、`main.py` |
| **ORM** | **SQLAlchemy 2.0 异步**（create_async_engine + AsyncSession）+ Alembic 迁移 | `app/database.py`、`app/base_model.py` |
| **数据库** | **PostgreSQL（默认/生产）**；设计层面多方言适配：**MySQL、SQL Server、达梦 DM8、Oracle**（`DB_TYPE` 切换驱动与 URL，含方言适配层） | `app/config.py`、`app/db_dialect.py` |
| **缓存** | Redis 5（token 黑名单、验证码、权限缓存、系统配置预热） | `app/config.py`、`utils/redis.py` |
| **搜索/向量** | Elasticsearch 8（全文）+ Qdrant（向量，RAG 用） | `main.py` 启动 `ensure_indices()` |
| **定时任务** | APScheduler 4.0（任务存库，启动时 `load_jobs_from_db()`） | `scheduler/` |
| **文件存储** | 四种可配后端：local / MinIO / 阿里云 OSS / Azure | `core/file_manager/storage_backends.py` |

## 3. 低代码核心机制

**链路：设计器拖表单 → 元数据入库（FormMeta）→ 自动 DDL 建物理表 → 动态路由提供泛型 CRUD → 前端按元数据渲染。**

### 3.1 三层元数据（`online_dev/`）

| 元数据 | 存储 | 说明 |
|---|---|---|
| 表单 `FormMeta` | `form_meta` 表（JSON 大字段 `form_config` / `list_config` / `views_config`） | 主表 + 子表（`FormSubTable`）；`db_config` 字段可指向**外部数据源**，表单可建在第三方库上 |
| 页面 `PageMeta` | `page_meta` 表 | 仪表盘式页面（widget 布局、数据源绑定、筛选参数） |
| 报表 | 报表设计器（Univer 在线表格） | 数据集取数 + 渲染 |

关键事实：**业务表没有 model.py，是纯运行时物理表**。AI 建表、工作流节点、导入自动建表与表单设计器共用同一建表服务（`online_dev/form_manager/table_create_service.py` → `core/database_manager/ddl_builder.build_create_table_ddl`）。

### 3.2 动态运行时

- **动态 CRUD**：`online_dev/form_data_manager/api.py` 挂载 `prefix="/form-data"`，按 **form_code** 分发一套泛型端点（list / create / update / delete / 游标分页 / 树形懒加载 / 唯一性校验 / 导入导出 / SSE 进度导出 / 字段权限）。底层 `dynamic_sql_builder` 拼 SQL、`db_adapter` 做方言适配、`dependencies.py` 注入表单/字段/数据三级权限。
- **资源注册中心** `app/resource_registry.py`：`resource_type → {service, model, 字段元数据}`，供数据权限、字段权限按资源类型绑定。已发布表单在启动时自动注册（`main.py` → `register_published_forms()`）；Service 子类定义 `RESOURCE_TYPE` 类变量即自动入册。
- **泛型 BaseService** `app/base_service.py`：`Generic[T, CreateSchema, UpdateSchema]`，内置分页 CRUD、Excel 导入导出、数据范围（行权限）、字段脱敏（phone/email/id_card/name）。

### 3.3 前端元数据渲染

- `form-render`：递归 `PreviewItem` 渲染 `form_config` JSON（显隐条件走 JS 表达式、按钮动作链 url/script/dataSource/workflow/generateDocument）。
- `page-render`：`DashboardRenderer` 渲染 `page_config` JSON。
- 菜单是**数据库驱动**的：登录后由后端 `GET /api/core/menu/user_route_tree` 下发，前端路由守卫动态生成可访问路由。

## 4. 插件机制与扩展点

无显式 hook/event 总线，扩展以「**注册表 + 目录约定**」实现：

| 扩展点 | 位置 | 用法 |
|---|---|---|
| **资源注册表** | `app/resource_registry.py` | Service 定义 `RESOURCE_TYPE` 即入册，获得数据/字段权限能力 |
| **AI 工作流节点注册中心** | `ai_platform/nodes/registry.py` | 装饰器 `@NodeRegistry.register` 按 `node_type` 注册节点类；内置 30~50+ 节点（llm / knowledge_retrieval / text_to_sql / code_node / form_create_node / word_generate_node…），新节点放 `ai_platform/nodes/builtin/` |
| **MCP 服务暴露** | `ai_platform/mcp/server.py` | 平台能力对外暴露为 MCP 工具（`mount_mcp_app(app)`），另有 MCP client/agent |
| **通知渠道抽象** | `app/email.py / sms.py / dingtalk.py / feishu.py / wecom.py / wechat.py` | 统一封装，对应 `core/dingtalk_sync | wecom_sync | feishu_sync` 组织/待办同步 |
| **多方言 DDL 构建器** | `core/database_manager/ddl_builder.py` | 表单/AI/导入建表统一入口，按方言映射类型 |
| **编码生成器** | `core/code_generator/` | 业务单号规则引擎（常量/日期/流水号/预留号段分段引擎）——**注意：是"单号生成器"，不是 CRUD 代码生成器** |

## 5. 已有模块规范

### 5.1 后端业务模块（约定优于配置）

标准四/五件套 + 聚合路由，示例见 `backend-fastapi/zq_demo/`：

```
my_module/
├── model.py      # ORM 模型，继承 app/base_model.py 的 BaseModel
│                 #   （21位 NanoId 字符串主键、sort、is_deleted 软删、
│                 #    sys_create_datetime / sys_update_datetime、创建人/部门逻辑外键）
├── schema.py     # pydantic 入参/出参
├── service.py    # 业务逻辑，继承 BaseService（自动获得 CRUD/导入导出/数据权限/字段脱敏）
├── api.py        # 路由，导出 router
└── router.py     # 聚合本子模块内各 api 的 router
```

**注册方式（手动，无自动扫描）**：在 `main.py` 中 import 模块的 `router.py` 并 `app.include_router(..., prefix="/api/<模块名>")`。

**顶层包划分**（`main.py` 挂载点）：

| 前缀 | 包 | 内容 |
|---|---|---|
| `/api/core` | `core/` | 40+ 系统模块（auth/user/role/menu/dept/permission/file_manager/application/data_source/database_manager/scheduler/monitor/oauth…），`core/router.py` 聚合 |
| `/api/online_dev` | `online_dev/` | 表单/页面/报表设计器 + 表单数据运行时 + 合同签署 |
| `/api/ai` | `ai_platform/` | LLM 提供商/模型、AI 工作流、Agent、知识库 RAG、语音、全局 AI 助手 |
| `/api/smart-table` | `zq_smart_table/` | 智能表格（多维表格 + 公式引擎 + wiki） |
| `/api` | `scheduler/` | 定时任务 |
| `/api/zq_demo` | `zq_demo/` | 业务二开示例 |
| `/ws/*` | `core/websocket` | WebSocket（独立认证，白名单放行） |

### 5.2 前端模块规范（`web/apps/web-ele/src/`）

| 目录 | 约定 |
|---|---|
| `api/` | 按后端域分目录：`core/`（30+ 资源文件）、`online-dev/`、`ai-platform.ts`、`smart-table.ts`；统一走 `api/request.ts` 封装的 RequestClient（token 注入、401 刷新重试） |
| `views/` | 页面组件，按域分目录（`_core` 系统管理 / `online-dev` / `ai-platform` / `zq-smart-table` / `dashboard`…）；路由 component 按 views 路径 key 映射 |
| `router/routes/` | `modules/*.ts` 用 `import.meta.glob` **目录即注册**，新增路由文件即生效；权限路由由后端菜单驱动生成 |
| `store/` | Pinia（auth / app-context / workflow-editor / zq-smart-table） |
| `components/` | 自研组件（zq-drawer、zq-table、form-design、dashboard-design…） |

### 5.3 路由约定汇总

- 后端：`/api/{域}/{模块}/{资源}`；Nginx 将前端 `/basic-api` 反代到后端（前端 `VITE_GLOB_API_URL=/basic-api`）。
- 前端：表单页固定 `/form-render/{form_code}`、页面固定 `/page-render/{code}`；多应用走 `/app/:appCode/...`（运行态）与 `/app-dev/:appCode/...`（开发态）。
- 菜单（`core_menu` 表）字段即路由 meta：`component / icon / order / hideInMenu / keepAlive / iframeSrc / type(catalog|menu|online_form|online_page|agent…)`，表单发布时自动生成菜单。

## 6. 认证与 RBAC

- **JWT 双 token**（python-jose，HS256）：Access 7 天 / Refresh 30 天；refresh token 存 Redis，支持黑名单、单设备登录踢下线；密码 bcrypt(12)；登录有图形/短信验证码、RSA-OAEP 传输加密、登录日志。
- **全局中间件** `AuthPermissionMiddleware`：按 **API 路径 + method** 动态匹配 `core_permission` 表鉴权（有记录则校验角色，无记录默认放行）；多层白名单（精确/正则/OAuth 回调/WS）。
- **RBAC 三级权限**：

| 级别 | 机制 | 位置 |
|---|---|---|
| 功能/API 权限 | 权限绑定 `api_path + http_method`，角色多对多 | `core/permission`、`core/role` |
| 字段权限（列级） | read/write/hidden/masked 四态 + 脱敏规则，Redis 缓存 | `core/resource_scope/field_permission` |
| 数据权限（行级） | data_scope 0~4（本人/本部门/本部门及下级/自定义/全部），BaseService 层自动注入过滤 | `core/resource_scope/scope_permission`、`app/data_scope_utils.py` |

- **第三方登录**：9 种 OAuth2（Gitee/GitHub/QQ/Google/微信/钉钉/飞书/企微/Microsoft）；外部系统接入用 `core/api_token`（`zqpat_` 前缀令牌）。
- **多应用隔离**：`Application` 是顶层容器（`core/application/`），FormMeta/菜单/权限均带 `application_id` 逻辑隔离（**非数据库级租户**；库级隔离靠外部数据源实现）。

## 7. 特色功能清单

- **可视化设计器三件套**：表单设计器（拖拽 + AI 建表 + 撤销重做 + 12 种视图：列表/看板/甘特/日历…）、页面/仪表盘设计器、报表设计器（Univer）。
- **AI 平台**：Provider/Model 管理、AI 工作流编排（Vue Flow 画布，30~50+ 节点）、Agent（对话流/工作流两种模式）、知识库 RAG（Qdrant 向量 + ES 全文）、语音、MCP 暴露平台能力。
- **智能表格**（类 Notion/Airtable）：元模型 + 关联字段（参考 NocoDB LTAR）+ 公式引擎 + 视图过滤/分组/排序 + 异步导出。
- **文件管理**：4 种存储后端、分块上传（MD5 秒传）、回收站、版本、协作 ACL、分享链接、OnlyOffice 在线编辑、全文索引。
- **运维体系**：服务器/Redis/数据库三重监控、在线 SQL、系统配置中心（运行期改库 + Redis 预热）、UI 偏好。
- **通知矩阵**：站内信/公告/IM（WebSocket）+ 邮件/短信/钉钉/飞书/企微/微信公众号。
- **任务调度**：APScheduler，Cron 任务存库、任务日志、工作流定时触发。
- **合同签署**：在线文档模板 + 移动端免登签署。

## 8. 配置与部署

- 配置集中在 `app/config.py` 的 `Settings`（pydantic-settings，200+ 项），按 `ENV` 加载 `env/{dev|uat|prod}.env`；数据库型配置可运行期覆盖（`app/config_manager.py`，启动预热进 Redis）。
- 部署形态：
  - `docker-compose.yml`：全栈开发栈（PG16 + Redis7 + Qdrant + ES + backend + web）。
  - `docker-compose.all-in-one.yml`：**单容器一体机**（Nginx + FastAPI + PG + Redis + MinIO + Qdrant + ES，supervisord 编排，单卷 `/data`），升级自动 `alembic upgrade head`。
  - `docker-compose.dameng.example.yml`：达梦主库示例（`INSTALL_DAMENG=1`）。
  - Windows 本机用 `docker-compose.windows.yml`（E:\zq-platform-main 变体）。
- 初始化：`entrypoint.sh` 执行迁移 + 仅当 `core_user` 为空时导入 `db_init.json` 种子（超管 `superadmin`）。

## 9. 两个版本差异对照

| 维度 | `E:\ZQ`（v2.1.0 产品版） | `E:\zq-platform-main`（交付基线 + 本地补丁） |
|---|---|---|
| 定位 | 当前开发主线，功能最全 | 第三方分批交付的基线，叠加本地 §001-§101 补丁 |
| 低代码核心 | 相同（FormMeta/动态建表/动态 CRUD/注册表） | 相同 |
| 报表设计器、合同签署 | 有 | 无（或早期形态） |
| AI 节点数量 | 50+ | 30+ |
| 数据库 | PG + MySQL + SQLServer + **达梦** | PG + MySQL + SQLServer（+Oracle handler） |
| Alembic 迁移 | 40+ 版本脚本 | 仅 2 个（注意：`entrypoint.sh` 在迁移为空时会 autogenerate，生产风险） |
| 承载业务 | 平台本体 | 古雷石化焊接管理（`weld_manager` schema，约 100 张动态表）+ 补丁体系 |
| 文档 | `RELEASE.md`、发版手册、`docs/` 开发日志 | 架构审查（12 项风险 R1-R12）、工作流引擎方案+审查+实施计划 v0.2/v0.3、部署与数据迁移手册、本地修改记录（10385 行） |
| 工作流引擎 | — | **后端尚未实现**（仅 AI Flow；业务审批流设计/评审/计划三份文档齐备） |

> ⚠️ 注意：两个仓库根目录的 `README.zh-CN.md` 仍描述旧的 Django 后端，**已过时**；以 `backend-fastapi/README.md` 和源码为准。

## 10. 二次开发快速入口

| 要做什么 | 怎么做 |
|---|---|
| 新增后端业务模块 | 仿照 `zq_demo/` 建四件套 + `router.py` → `main.py` 手动 `include_router(prefix="/api/xxx")` |
| 新增 API/页面（不写代码优先） | 表单设计器建表单并发布 → 自动生成菜单/路由/CRUD；复杂逻辑在 `form_config` 挂自定义块脚本 |
| 新增前端页面 | `views/` 建组件 + `router/routes/modules/*.ts` 加路由 + `api/` 加请求封装 |
| 新增 AI 工作流节点 | `@NodeRegistry.register` 注册节点类到 `ai_platform/nodes/builtin/` |
| 新增定时任务 | `scheduler/` 任务 + 后台 Cron 配置 |
| 表单挂外部数据库 | `core/database_connection` 配连接 → 表单 `db_config` 选连接名 |

## 11. 已知风险与注意事项（源自架构审查）

1. **R1 通用查询 SQL 注入（高危）**、`R2` 前端 `new Function` 无沙箱、`R3` 默认密钥硬编码——投产前需整改。
2. 业务审批**工作流引擎后端未实现**（设计文档已就绪，见交付版三份文档）。
3. 动态业务表 **dumpdata/后台备份扫不到**，必须 pg_dump 整库；迁移禁止 `docker-compose down -v`。
4. 交付版为「对方发版 + 本地补丁」模式，升级前必须按 `对方文件本地补丁清单.md` 逐项复核叠补丁文件（最易丢：`form_data_manager/service.py`、`form-selector.vue`、`QuickLinks.vue`）。
5. 交付版无 `tenant_id`，多租户仅为应用/部门级隔离；移动端 uniapp 源码不在仓内（仅构建产物）。
