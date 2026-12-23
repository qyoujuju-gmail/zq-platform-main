# 报表设计器后端（report_manager）

配套前端是 `report-manager` 那套 Univer 设计器。本模块按它的接口契约补齐后端，
风格与 `online_dev/page_manager` 保持同构（同样的 Service / API / 数据权限 / 发布菜单做法）。

## 目录结构

```
backend-fastapi/online_dev/report_manager/
├── model.py            # ORM 映射 report_template / report_version / report_dataset
├── schema.py           # 入参 Schema（别名兼容 camelCase 与 snake_case）+ 出参模型
├── service.py          # 元数据 CRUD、版本状态机、发布到菜单、导入导出
├── render_service.py   # 数据集取数、版本定位、Excel 导出
├── api.py              # 27 个路由，挂在 /api/online_dev/report
└── __init__.py
```

注册位置：`online_dev/router.py`，挂载后在 `/api/online_dev/report/*`。

## 数据模型

三层，表由既有迁移 `c3d4e5f6g7h8_add_report_tables.py` 创建，本次**没有改表结构**：

```
report_template  报表元数据 + 设置（allow_export / allow_print / allow_watermark / watermark_config）
  └── report_version  设计版本（state 0 设计中 / 1 启用中 / 2 已归档）
        │             设计产物：snapshot + cells + query_list + sort_list
        │                       + column_list + fence_list + convert_config
        └── report_dataset  数据集（绑定数据源 + 字段映射 + 转换配置）
```

### 版本状态机

| 动作 | 效果 |
|---|---|
| `POST /report/save` `type=0` | 就地写当前设计版本，返回同一个 `version_id` |
| `POST /report/save` `type=1` | 当前版本转「启用中」，原启用版本归档，**另建一个新设计版本**，返回新 `version_id` |
| `POST /report/{id}/publish` | 发布到菜单（`/report-render/{code}`），同时做上面 `type=1` 的版本切换 |
| `POST /report/{id}/unpublish` | 启用版本退回设计态，物理删除菜单 |
| `DELETE /report/version/{id}` | 拒绝删除 `state=1` 的版本 |

## 命名约定（重要，别"统一"掉）

这个前端混用了两套命名，是既有事实：

| 场景 | 命名 | 例子 |
|---|---|---|
| 读接口 | snake_case | `GET /report/{id}` → `allow_export`、`has_release_menu` |
| 写设计数据 | camelCase | `POST /report/save` → `versionId`、`queryList`、`dataSetList` |
| 元信息/设置/发布/导入 | snake_case | `application_id`、`watermark_config`、`menu_name` |

入参 Schema 用 `alias` + `populate_by_name=True`，两种写法都能接。

## 已实现

- 列表 / 分类 / 按编码查 / 详情 / 新建 / 更新 / 删除 / 批量删除
- 版本列表（`id`/`version`/`state`/时间戳）、版本详情、复制版本、删除版本
- 保存设计（含 `type=0/1` 两种语义）、`dataSetList` 整表替换
- 发布到菜单 / 取消发布 / 查询已发布菜单（`{published, menu}`）
- 报表复制（连同设计版本与数据集）、配置导出 / 导入预检查 / 导入
- 数据集取数：按 `data_source_id` 走 `DataSourceService.execute_by_id`，
  按 `field_mapping` 改列名，支持前缀 `params` 过滤
- 运行时预览 / 设计态预览（返回契约要求的 `snapshot/cells/chartData/fullName/
  allowExport/allowPrint/allowWatermark/watermarkConfig/watermark/warnings`）
- Excel 导出（`openpyxl`，每个数据集一个 sheet）

## 未实现（里程碑 2）

1. **单元格扩展引擎**：分组 / 汇总 / 表达式（`=A1+sum(sales.amount)`）/
   左父格上父格 / 分栏 / 补空行。当前预览只是把 `snapshot`+`cells` 原样回传，
   另附各数据集原始行数据，并在 `warnings` 里明确标注。
2. **Excel/PDF 版式导出**：现在导的是"取数结果"，不是设计器里排好的版式。
3. **素材上传**：`POST /report/data/upload/file`、`POST /report/data/downImg`
   返回 501，需接文件中心存储。

## 部署

改的是后端源码，需要重建镜像才持久：

```bash
docker compose -f docker-compose.all-in-one.yml up -d --build zq
```

数据在命名卷 `zq-platform-aio-data` 的 `/data/postgres`（`PGDATA`），重建容器不丢数据。

不想重建时的临时验证方式（**容器重启保留、容器重建丢失**）：

```bash
docker cp backend-fastapi/online_dev/report_manager zq-platform:/app/online_dev/
docker exec zq-platform supervisorctl restart backend
```

## 联调提示

- 发布到菜单生成的菜单记录：`type=online_report`、`component=online-dev/report-render/index`、
  `path=/report-render/{code}`，与 `core/application/import_export.py` 里已有的
  `("report", "/report-render/")` 前缀映射一致。
- 导出接口返回 blob，前端下载文件名是硬编码的，不解析 `Content-Disposition`；
  服务端仍然带上该头，方便用 curl 直接取。
- `convert_config` 允许数组或 `{list:[...]}` 两种形态；`cells` 是对象不是数组，
  这两点按前端取值方式固定，改动会导致设计器读到空数据。
