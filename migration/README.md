# ZQ Platform 应用迁移包（焊接管理 / 结构日报 / 材料管理）

- 生成时间：2026-12-21 23:56:52
- 应用：焊接管理 `WeldManager`（`EBajY5BkFSbO4bmNMgEIm`）
- 数据库：`zq_platform`，业务 schema：`steel`、`weld_manager`、`material_manager`
- 本包由当前运行库实时导出，**只包含应用必需的对象**；备份表、测试表、未使用的视图/数据源/表单/工作流已剔除。

> 注意：本包只包含 **数据库对象 + 业务数据 + 平台元数据**。前端的定制改造（如 `PivotTable.vue` 汇总透视表组件、`page-script-executor` 修复等）在当前 `E:\ZQ` 源码和镜像里，**不在 SQL 包里**。NAS 部署时请使用当前由 `E:\ZQ` 构建的 `zq-platform:latest` 镜像（或把 `web` 构建产物同步过去），否则页面会缺组件。

## 目录结构

| 路径 | 说明 |
|---|---|
| `sql/10_steel_schema.sql` | `steel` schema 结构（表/索引/函数/触发器，排除备份表） |
| `sql/11_weld_manager_schema.sql` | `weld_manager` schema 结构（表/视图/函数/触发器，排除备份表/未用视图/测试表） |
| `sql/12_core_user_sync_trigger.sql` | 平台用户表 `public.core_user` → `weld_manager.person_info` 同步函数与触发器（需先有平台基础表 `core_user`） |
| `sql/13_material_manager_schema.sql` | `material_manager` schema 结构（管道材料基础表/管道材料库明细/结构材料明细，3 表+索引+注释；无视图/函数/触发器） |
| `sql/20_steel_data.sql` | `steel` 业务数据（不含 `assembly`/`assembly_item` 派生数据） |
| `sql/21_weld_manager_data.sql` | `weld_manager` 业务数据（32 张表） |
| `sql/22_material_manager_data.sql` | `material_manager` 业务数据（3 张表，59,219 行） |
| `sql/30_platform_metadata.sql` | 平台元数据 INSERT：应用、表单、页面、菜单、数据源、字典、工作流、系统配置、流水号等 |
| `sql/41_steel_regenerate_assembly.sql` | 导入数据后重建临时组拼件（调用触发器） |
| `sql/42_verify_after_restore.sql` | 恢复后快速校验 SQL |
| `metadata/*.json` | 导出的元数据快照（可读、可复核，也可供 API 导入用） |
| `01_inventory.md` | 详细对象清单与保留/剔除说明 |
| `manifest.json` | 文件清单、大小、SHA256、保留/剔除列表 |

> 详细对象/逻辑说明（表、函数、触发器、视图、数据源、工作流）见 [数据库设计说明](../docs/数据库设计说明.md)。

## 部署前提

1. **平台版本一致**：NAS 上先部署同一套平台镜像（当前镜像由 `E:\ZQ` 的 `docker-compose.d.yml` 构建，`APP_VERSION≈2.1.0`），让平台完成基础库初始化（`core_user` 等表存在）。
2. **数据库**：PostgreSQL，库名 `zq_platform`（或按目标环境改连接），建议使用 `postgres` 超级用户执行恢复（`20/21` 数据导入含 `DISABLE TRIGGER`，需要超级用户权限）。
3. **先备份目标库**：`pg_dump` 或快照，避免误覆盖。
4. 目标库应为**干净平台库**（没有同名 WeldManager 应用数据）；`30_platform_metadata.sql` 全部使用 `ON CONFLICT DO NOTHING`，如果目标库已有同 code 的全局字典/应用，可能跳过部分行，导入后请按 `42_verify_after_restore.sql` 校验。

## 恢复步骤（推荐顺序）

以下命令在 NAS 上执行；若数据库在容器内，可用 `docker exec zq-platform sh -c 'PGPASSWORD="$DB_PASSWORD" psql -h 127.0.0.1 -U postgres -d zq_platform ...'`。`psql` 路径/连接参数按实际调整。

```bash
# 0) 停应用（或维护窗口），备份目标库
export PGPASSWORD=<db_password>
psql -h <db_host> -U postgres -d zq_platform -v ON_ERROR_STOP=1 -f sql/10_steel_schema.sql
psql -h <db_host> -U postgres -d zq_platform -v ON_ERROR_STOP=1 -f sql/11_weld_manager_schema.sql
psql -h <db_host> -U postgres -d zq_platform -v ON_ERROR_STOP=1 -f sql/12_core_user_sync_trigger.sql
psql -h <db_host> -U postgres -d zq_platform -v ON_ERROR_STOP=1 -f sql/13_material_manager_schema.sql

# 1) 业务数据（若 NAS 是全新开始、不需要历史数据，可跳过这两步和 41 步）
psql -h <db_host> -U postgres -d zq_platform -v ON_ERROR_STOP=1 -f sql/20_steel_data.sql
psql -h <db_host> -U postgres -d zq_platform -v ON_ERROR_STOP=1 -f sql/21_weld_manager_data.sql
psql -h <db_host> -U postgres -d zq_platform -v ON_ERROR_STOP=1 -f sql/22_material_manager_data.sql

# 2) 平台元数据（应用/表单/页面/菜单/数据源/字典/工作流/配置/流水号）
psql -h <db_host> -U postgres -d zq_platform -v ON_ERROR_STOP=1 -f sql/30_platform_metadata.sql

# 3) 重建临时组拼件（仅当导入了 20 数据时）
psql -h <db_host> -U postgres -d zq_platform -v ON_ERROR_STOP=1 -f sql/41_steel_regenerate_assembly.sql

# 4) 校验
psql -h <db_host> -U postgres -d zq_platform -f sql/42_verify_after_restore.sql
```

然后重启应用/清缓存，访问平台并确认：

- 菜单 **结构**：构件数据库 / 结构日报 / 班组长工作量统计 / 临时组拼件台账
- 菜单 **工艺焊接管理** / **基础表格**：原有焊接、抽检、委托单等页面
- 菜单 **管道材料管理**：管道材料基础表 / 管道材料库明细；菜单 **结构材料管理**：结构材料明细。三张表各有已发布表单 + 默认列表视图，3 个新表单/5 个新菜单随 `30_platform_metadata.sql` 导出；详见 [材料管理_管道与结构材料表](../docs/材料管理_管道与结构材料表.md)
- 结构日报表单：选班组长自动带出组员、导入组拼件构件、来源组拼件下拉、组件余量校验
- 数据源（22 个）与工作流（3 个）可正常执行

## 平台镜像 / 文件与用户数据（本包之外）

- **前端/后端代码**：用当前 `zq-platform:latest`（`docker save` 后 `docker load` 到 NAS）或在 NAS 上从 `E:\ZQ` 重新构建。前端定制未包含在 SQL 中。
- **文件存储**：当前 `FILE_STORAGE_TYPE=minio`，如平台文件管理里有附件，需同步 `D:\zq-platform\data\storage` 与 `minio`（若 NAS 用对象存储则重新配置）。本应用表单没有上传/图片控件，业务数据主要依赖数据库。
- **密钥/环境**：`D:\zq-platform\data\secrets.env`（`JWT_SECRET_KEY` 等）、`docker-compose.d.yml` 中的 DB/MinIO/Redis 密码按 NAS 环境重设。
- **用户、部门、角色**（平台级数据，未包含）：
  - ⚠️ 结构日报的 `leader`、`crew_members` 现在存的是 **`core_user.id`**；工作量报表、可选人员数据源都按 `core_user` 关联姓名/手机号。
  - 若目标库是全新用户库，历史 `steel.record` 里的班组长/组员会变成无法显示姓名/无法关联；需要：① 迁移同 ID 的用户/部门/角色数据（或者整库迁移），或 ② 重新建立用户后重写/重录历史人员字段。
  - **平台用户→人员信息同步触发器**：`12_core_user_sync_trigger.sql` 在 `public.core_user` 上创建 `trg_core_user_sync_person`（函数 `weld_manager.fn_sync_person_from_user`）：用户新增/改姓名/手机号/职位(`title`) 会同步 `person_info`（`name/phone/work_type=title`，缺记录且职位非空时自动新增）；用户删除（软删 `is_deleted=true` 或硬删）**不删除人员**，只置 `is_valid=false`；恢复用户则重新启用。
  - `21_weld_manager_data.sql` 已包含 2026-12-20 回填后的 101 条 `person_info`（其中 19 条为平台用户有职位但原缺人员记录的用户补录）。已存在且 `title≠work_type` 的 23 条历史不一致未强行覆盖。
  - 如需我把用户/组织/角色数据也导出为可选的 SQL 文件，请告诉我。
- **工作流、数据源、表单、页面、菜单、字典** 都已在 `30_platform_metadata.sql` 里，无需在界面重配。
- **字典为全局字典**（13 个）：如果目标平台初始化时已存在同 code 字典，`ON CONFLICT DO NOTHING` 会跳过新行；请检查 `core_dict`/`core_dict_item` 是否齐全。

## 本包剔除的临时/测试对象（当前库仍存在，但不会迁移）

| 类别 | 剔除内容 |
|---|---|
| `steel` 备份/导入临时表（9） | `_imp_component_clean`、`bak_component_*`、`bak_component_part_*`、`bak_form_meta_sc_*`、`bak_form_meta_sr_*` |
| `weld_manager` 备份/测试表（71） | 全部 `bak_*` 备份表 + `test3` |
| 未使用视图（6） | `v_inspection_closure`、`v_inspection_merged`、`v_internal_rework_stats`、`v_weld_joint_full`、`v_weld_record_detail`、`v_welder_welding_qualification` |
| 未引用数据源（13） | `inspection_merged`、`internal_rework_stats`、`pipe_param_spec`、`steel_workload_day_list`、`steel_workload_leader_process`、`test`、`weld_app_config`、`weld_close_view`、`weld_joint_full`、`weld_joint_full_2`、`weld_pick_candidates`、`weld_pick_coverage`、`weld_record_detail` |
| 表单（3） | `test2`（草稿）、`test3`（测试已发布 + 其菜单/表）、`pipe`（草稿） |
| 页面（1） | `weld_record`（草稿） |
| 菜单（1） | 测试3 菜单 `iecjetnEAaragR9k-yFav` |
| 工作流（3） | `a222`（222）、`test`（test）、`weld_record_sync_process`（旧同步流程） |
| `public` 备份表 | `public.bak_*`、`form_meta_bak_*`、`painting_code_bak_20261125_idfix` 等均不在导出范围 |

另外：`public` 下 AI/钉钉/微信同步/调度任务/打印报告模板等平台级或空表数据不在本包内。

## 数据导入的特别说明

- `steel.assembly` / `steel.assembly_item`：**保留表结构与触发器，但不导出数据**（属于可从组拼日报重建的派生数据）。导入 `20_steel_data.sql` 后执行 `41_steel_regenerate_assembly.sql`，会按每条组拼日报重新生成（当前验证：4 条组拼日报 → 4 个组拼件 → 30 条明细）。
- 数据导入使用 `pg_dump --disable-triggers`（脚本内自带 DISABLE/ENABLE TRIGGER），保证大批量数据导入不被触发器重复处理；导入完成后触发器恢复。
- 流水号表 `code_sequence` 已包含（`steel_record` 日报单号 + `inspection_commission` 委托单号），避免新单号与历史重复。

## 已知遗留/异常（供清理参考）

- 菜单「焊接面板」(`/page-render/weld_panel`) 在 `page_meta` 中**不存在对应页面**（当前库就是这样），本包原样保留了该菜单；建议在目标库删除该菜单或补页面。
- 当前库还有 `public` 下的备份表与大量 `weld_manager.bak_*` 表，本包未包含；可迁移完成后在当前库手工清理，不在部署流程内。
- 表单 `weld_record_entry` 的 `afterSubmitSuccess` 钩子引用工作流 `3FRbbQk24SkAAObOJWNig`（焊接记录同步）已随包导出；`steel_record` 的组员自动带入脚本、导入组拼件按钮、组件余量 beforeSubmit 校验也在 `form_meta.json`/`30_platform_metadata.sql` 中。

## 本次生成时的验证结果

- 结构/数据包曾恢复到**临时测试库**验证：`steel` 6 表、`weld_manager` 32 表 + 7 视图、29 个函数、40 条触发器事件（含 `public.core_user` 同步触发器）全部创建成功。本次 2026-12-21 23:18 快照当前库关键行数：`steel.record` 68、`steel.record_item` 500、`steel.component` 6404、`steel.component_part` 30598、`weld_manager.weld_joint` 48505、`weld_manager.weld_record` 24、`weld_record_item` 56、`person_info` 101、`steel.assembly` 4、`steel.assembly_item` 34。
- `41` 重建脚本此前在测试库执行成功；当前快照的组拼件为 4 条组拼日报 → 4 个组拼件、34 条明细。
- `30_platform_metadata.sql` 已在当前库事务中回滚演练（ON_ERROR_STOP=1，无错误），未产生实际改动。
- 2026-12-20 22:36 追加 `material_manager`：`13_material_manager_schema.sql` + `22_material_manager_data.sql` 已在临时库 `zq_material_verify_tmp` 按 `ON_ERROR_STOP=1` 还原并核对 3 表行数 2,494 / 53,582 / 3,143 一致（随后删除临时库）。
- 2026-12-21 23:56 重新导出元数据：`form_meta` 27 个已发布（新增 material_manager 3 个）、`core_menu` 37 个（新增 2 个 catalog + 3 个 online_form 菜单）、`form_sub_table` 7、`page_meta` 6、`core_data_source` 22；`30_platform_metadata.sql` 已在当前库事务内回滚验证通过。
- 更详细的对象清单见 [01_inventory.md](./01_inventory.md)。
