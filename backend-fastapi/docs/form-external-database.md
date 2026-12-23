# 在线表单与数据库连接

## 架构

- **平台库**（连接 code=`default`）：`FormMeta`、权限、字典、`core_user` / 省市区等元数据表；运行时经 `PlatformSessionAdapter`（FastAPI `AsyncSession`）查询。
- **业务库**（`FormMeta.db_config`，含 `default` 与自定义连接 code）：表单主表/子表 CRUD、导入导出；运行时**统一**经 `ManagerConnectionAdapter` → `AsyncDatabaseManagerService` → 各方言 Handler 执行。

业务逻辑统一由 `FormDataService` + `DynamicSQLBuilder` 处理；执行层分为两条职责线：

- **业务表** → `ManagerConnectionAdapter`（所有 `db_config`，含 default）
- **平台元数据**（用户/部门/字典等）→ `PlatformSessionAdapter`（固定 default Session）

设计期（选表、DDL、`validate_form_tables`）早已统一走 `AsyncDatabaseManagerService`，与运行期业务执行路径一致。

## 业务 SQL 执行矩阵

| 模块 | default | 第三方连接 | 平台 Session 用途 |
|------|---------|------------|-------------------|
| 表单 CRUD / 导入导出 | `ManagerConnectionAdapter` → manager | 同左 | 仅 `FormMeta`、`core_*` 元数据 |
| 数据源 SQL | `sql_runtime.execute_named_sql` → manager | 同左 | 解析连接配置 |
| 流程 DbQuery/DbSql 等 | `AsyncDatabaseManagerService` / `execute_named_sql` | 同左 | 解析连接、工作流元数据 |
| Text-to-SQL / 建表节点 | manager | manager | 无业务 SQL |

共享运行时：[`core/database_manager/sql_runtime.py`](../core/database_manager/sql_runtime.py)（`execute_named_sql`、`normalize_sql_target`）。

**流程节点**：`DbTarget.is_external` 仅表示连接 code 是否为 `default`，用于写操作 warning（`default_connection_write`），**不再**表示执行通道分叉。节点内通过 `prepare_db_target` 补全连接解析后的 `db_type` / 默认 schema，查询类 `execute_sql` 传入 `database` / `schema_name`（与 `sql_runtime` 一致）。

**事务**：业务 SQL 经 Handler 独立连接执行，不参与平台 `AsyncSession` 请求级事务（与表单 runtime 一致）。

## 近期改动（统一 database_manager）

| 项 | 说明 |
|----|------|
| 业务执行统一 | default 与自定义连接均经 `ManagerConnectionAdapter` / `sql_runtime`，不再使用 Session 直接执行业务 SQL |
| 数据源 / 流程 default | 与表单 runtime 对齐，全部走 `AsyncDatabaseManagerService` |
| PostgreSQL 多库 | 所有 PG 连接执行/事务时按 `main_table_database` 或子表 `table_database` 切换连接库（`_table_exec_database`） |
| 子表跨库 | 子表 CRUD/查询传入子表 `table_database`，不再一律使用主表库名 |
| 表单选择器筛选 | 列表按显示名筛选时，`relation_type=form_data` 会查关联表单业务表并转为 ID |
| 导入提交粒度 | **全部连接**：每批数据独立 Handler 事务，成功批次已提交、失败批次不影响已成功批次 |
| 库名校验 | `validate_form_tables` 返回 `database_warnings`（MySQL 跨库、PG 未配默认库等） |

## 回归检查清单

| 用例 | 说明 |
|------|------|
| CRUD 主+子 | default 与外部库新增/编辑/删除含子表 |
| PG 多 database | 连接无 default_database 时依赖表单 `main_table_database` |
| 用户/部门/省市区 | 列表展示与筛选（始终查平台库 `core_*`） |
| 关联他表 | 同连接与跨连接 formData；按名称列表筛选 |
| 导入 | 覆盖 / 仅新增 / upsert；default + 外部连接分批提交 |
| 导入自动建表 | tableConfigs → 目标方言 DDL；支持 PG/MySQL/SQL Server/Oracle/达梦 跨库 |
| 发布 | `validate_form_tables`（含 `database_warnings`） |

## 限制

- **跨库导入自动建表**：使用 `form_config.tableConfigs` + `build_create_table_ddl` 按**目标连接**方言生成 DDL；`table_ddl` 仅作参考，不参与建表。旧导出包若 `tableConfigs` 字段不完整，自动建表会拒绝（`TABLE_SCHEMA_INCOMPLETE`）。
- **业务表主键**：运行时从 `form_config.tableConfigs[].fields[].isPrimaryKey` 解析单列主键（缺省 `id`），并支持 `pkStrategy`：`auto_uuid` / `db_default` / `form_field`。平台一键建表仍强制 `id`；接入外部已有表可绑定任意单列主键。`db_default` 当前支持 PostgreSQL / MySQL / SQL Server 取回生成值；Oracle / 达梦请改用 `form_field` 或 `auto_uuid`。
- 游标分页：SQL Server / Oracle 使用等值前缀 + OR 链；PostgreSQL / MySQL 使用行值比较。
- **SQL Server 中文**：字符串列须为 `NVARCHAR` / `NCHAR` / `NVARCHAR(MAX)`，勿用 `VARCHAR`/`CHAR`/`TEXT`，否则中文会变成 `?`。新建表已默认映射为 N* 类型；已有表需 `ALTER COLUMN` 迁移。
- **Oracle**：连接使用 service name（`default_database` / 连接配置），不按 PostgreSQL 方式切换 database；schema 一般为当前用户。
- **MySQL**：表名通过 `` `database`.`table` `` 限定；连接默认库与 `main_table_database` 不一致时需账号具备跨库权限。
- **平台关联表**：用户/部门/字典/省市区等仅查平台库；业务表请勿配置为 `core_user` 等平台表名。
- **单请求多 PG database**：主表与子表若在不同 PostgreSQL database，无法在同一 Handler 事务中原子提交，应保证主/子表在同一库或接受非原子语义。
