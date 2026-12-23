# 对象清单与迁移策略（WeldManager / 结构日报 / 材料管理）

生成时间：2026-12-21 23:56:52　数据库：`zq_platform`

## 1. 数据库 schema / 表

### steel（6 张保留，9 张剔除）
| 表 | 处理 |
|---|---|
| `steel.assembly` | 仅表结构/触发器，数据用 41 脚本重建 |
| `steel.assembly_item` | 仅表结构/触发器，数据用 41 脚本重建 |
| `steel.component` | 保留数据 |
| `steel.component_part` | 保留数据 |
| `steel.record` | 保留数据 |
| `steel.record_item` | 保留数据 |

剔除（不迁移）：`_imp_component_clean`、`bak_component_20261215`、`bak_component_del_20261214`、`bak_component_part_20261215`、`bak_component_part_del_20261214`、`bak_form_meta_sc_20261214`、`bak_form_meta_sc_20261215`、`bak_form_meta_sr_20261215`、`bak_form_meta_sr_20261215_v2`

- 函数（5 个，保留）：`steel.fn_assembly_sync`、`steel.fn_refresh_component_quota`、`steel.trg_component_quota`、`steel.trg_record_item_quota`、`steel.trg_record_quota`
- 触发器（6 个，保留）：`trg_steel_record_assembly`（record INSERT/UPDATE/DELETE）、`trg_steel_record_item_assembly`（record_item INSERT/UPDATE/DELETE）、`trg_component_quota`（component BEFORE INSERT/UPDATE）、`trg_record_quota_upd`（record AFTER UPDATE）、`trg_record_quota_del`（record AFTER DELETE）、`trg_record_item_quota`（record_item AFTER INSERT/UPDATE/DELETE）
- 新增列：`steel.record.source_assembly_no`；唯一部分索引 `uq_steel_record_hoist_assembly`；`steel.assembly` / `steel.assembly_item` 表及其索引（结构保留、业务数据不迁移）

### material_manager（3 张表，2026-12-20 新增）
| 表 | 行数 | 来源 / 处理 |
|---|---:|---|
| `material_manager.pipe_material_base` | 2,494 | `材料表原表.xlsx / 材料基础表`，保留数据 |
| `material_manager.pipe_material_item` | 53,582 | `材料表原表.xlsx / 材料库原表`，保留数据 |
| `material_manager.structure_material_item` | 3,143 | `S01构件明细.xlsx / S01构件数据库`，保留数据 |

- 3 个主键 + `uq_pipe_material_base_code(material_code)` UNIQUE；14 个业务索引（含于上述 18 个索引，另有 3 个主键索引 + 1 个唯一索引）。
- 无视图 / 函数 / 触发器；2026-12-21 已建 3 个 `form_meta` 表单与默认列表视图、3 个子菜单 + 2 个 catalog 菜单；未建 `page_meta` / `core_data_source` / 工作流。
- DDL 存档 `docs/patches/20261220_material_manager_schema.sql`；字段映射/源数据异常见 `docs/材料管理_管道与结构材料表.md`。

### weld_manager（32 张表 + 7 视图保留）
- 保留表：`acceptance_level_rule`, `commission_archive`, `commission_item_archive`, `commission_no_release`, `feature_switch`, `inspection_commission`, `inspection_commission_item`, `inspection_internal_rework`, `inspection_report`, `inspection_sample_batch`, `inspection_sample_item`, `material_category`, `material_group`, `painting_code`, `person_entry`, `person_info`, `pipe`, `pipe_class`, `pipe_info`, `pipe_material`, `pipe_param`, `pipe_rating`, `pressure_test_package`, `pressure_test_package_line`, `weld_joint`, `weld_param`, `weld_record`, `weld_record_item`, `welder`, `welder_qualification_item`, `welder_welding_qualification`, `welding_consumable`
- 剔除表（71 张）：全部 `bak_*` 备份表 + `test3`（如：`bak_ai_workflow_20261011`、`bak_commission_level_before_20261009`、`bak_core_menu_093`、`bak_dashboard_before_20261009`、`bak_dashboard_before_ut_20261009`、`bak_data_source_20261128_221126`、`bak_data_source_dash_20261127`、`bak_ds_094` …）
- 保留视图（7 个）：`v_uncommissioned_items`, `v_weld_inspection_dashboard`, `v_weld_inspection_summary`, `v_weld_inspection_top10`, `v_weld_joint_method_group`, `v_weld_unit_list`, `v_weld_joint_pick`
  - 依赖说明：`v_weld_inspection_dashboard` → `v_weld_joint_method_group`；`v_weld_inspection_summary` / `v_weld_inspection_top10` / `v_weld_unit_list` → `v_weld_inspection_dashboard`
- 剔除视图（6 个，未被任何保留对象引用）：`v_inspection_closure`、`v_inspection_merged`、`v_internal_rework_stats`、`v_weld_joint_full`、`v_weld_record_detail`、`v_welder_welding_qualification`
- 函数（24 个）全部随 schema 导出；包含 `fn_generate_commissions`、`fn_weld_qual_check`、`fn_weld_qual_check_by_no`、`fn_refresh_welder_qualification`、`fn_sync_person_from_user`、`trg_*` 等。
- `weld_manager` 表上触发器 12 个随 schema 导出；另有 1 个跨 schema 触发器 `public.core_user.trg_core_user_sync_person` → `weld_manager.fn_sync_person_from_user()`，在 `sql/12_core_user_sync_trigger.sql` 中创建（需先有平台基础表 `core_user`）。作用：平台用户新增/改姓名/手机号/职位/删除标记时同步 `person_info`；删除平台用户只把人员 `is_valid` 置 false，不删人员记录。

## 2. 数据源（core_data_source，保留 22 / 剔除 13）

### 保留（必需）
| code | 被谁使用 | 归属 |
|---|---|---|
| `commission_items_detail` | 页面 commission_page（委托单生成） | 全局 |
| `inspection_commission_pre` | 页面 commission_page | app |
| `person_pipefitter` | 表单 weld_record_entry | app |
| `pipe_nominal_diameter` | 表单 weld_joint_pick / weld_process_data | app |
| `steel_assembly_items_by_no` | steel_record 导入按钮脚本 | app |
| `steel_assembly_list` | 页面 steel_assembly_ledger | app |
| `steel_assembly_pending` | steel_record 来源组拼件下拉 | app |
| `steel_component_quota` | steel_record beforeSubmit 余量校验脚本 | 全局 |
| `steel_leader_last_crew` | steel_record 组员自动带入脚本 | app |
| `steel_person_crew_available` | steel_record 组员下拉 | app |
| `steel_person_leader_available` | steel_record 班组长下拉 | app |
| `steel_workload_leader_options` | steel_workload_dashboard 班组长筛选 | app |
| `steel_workload_pivot` | 页面 steel_workload_dashboard 透视表 | app |
| `steel_workload_process_options` | steel_workload_dashboard 工序筛选 | app |
| `steel_workload_summary` | 页面 steel_workload_dashboard 统计卡 | app |
| `v_uncommissioned_items` | 页面 uncommissioned_items_page | app |
| `v_weld_inspection_dashboard` | 页面 weld_inspection_dashboard | app |
| `v_weld_inspection_summary` | 页面 weld_inspection_dashboard | app |
| `v_weld_inspection_top10` | 页面 weld_inspection_dashboard | app |
| `v_weld_unit_list` | 焊接抽检看板筛选项 | app |
| `weld_qual_check` | weld_record_entry beforeSubmit 焊工资质校验脚本 | app |
| `welder_pipe_welding` | 表单 weld_record_entry | app |

### 剔除（未引用/旧版本）
`inspection_merged`、`internal_rework_stats`、`pipe_param_spec`、`steel_workload_day_list`、`steel_workload_leader_process`、`test`、`weld_app_config`、`weld_close_view`、`weld_joint_full`、`weld_joint_full_2`、`weld_pick_candidates`、`weld_pick_coverage`、`weld_record_detail`

## 3. 平台元数据（application_id=`EBajY5BkFSbO4bmNMgEIm`）

### 表单（保留 27，剔除 3）
- `acceptance_level_rule`
- `app_config`
- `coating_code`
- `commission_seq`
- `inspection_commission`
- `inspection_commission_item`
- `inspection_sample_batch`
- `inspection_sample_item`
- `material_category`
- `material_group`
- `person_info`
- `pipe_info`
- `pipe_level_id`
- `pipe_material`
- `pipe_material_base`（2026-12-21 新增，material_manager）
- `pipe_material_item`（2026-12-21 新增，material_manager）
- `pipe_param`
- `pipe_rating`
- `steel_component`
- `steel_record`
- `structure_material_item`（2026-12-21 新增，material_manager）
- `weld_joint_pick`
- `weld_process_data`
- `weld_record_entry`
- `weld_record_item`
- `welder`
- `welding_consumable`

剔除：`pipe`, `test2`, `test3`（`test2`/`pipe` 草稿，`test3` 测试）

### 页面（保留 6，剔除 1）
- `commission_page`
- `steel_assembly_ledger`
- `steel_workload_dashboard`
- `uncommissioned_items_page`
- `weld_inspection_dashboard`
- `weld_manager`

剔除：`weld_record`（草稿页面）。对应数据源 `weld_record_detail` 与视图 `v_weld_record_detail` 也一并剔除。

### 菜单（保留 37，剔除 1：测试3）
- 基础表格：`/form-render/base_form`（TlVt5HW41nWS8weKjNZr0）
- 工艺焊接管理：`/page-render/weld_manager`（puIrhRJa6oeWfcBKwxMYe）
- 焊接面板：`/page-render/weld_panel`（J-WBgibgmbaG8jR2Fg1f7）
- 结构：`//`（viopHhMBBSa8lCVZ4CzLW）
- 管线信息表：`/form-render/pipe_info/v/fe341a54-34a0-4b45-84a1-861aa6917bf0`（WBMWuUn_Gm-4k3mgLrVx5）
- 材质体系：`/form-render/material_group`（ls4_Conyp-cioX0sexYEL）
- 材质表：`/form-render/pipe_material`（Tp8F50bh8Ti3j5VvQPOPm）
- 检测判定规则：`/form-render/acceptance_level_rule`（gM-IYhmaLeQ3o-yYuPsNP）
- 石化等级表：`/form-render/pipe_rating`（ogTT_Iag9wsYusT21eNqy）
- 管子参数表：`/form-render/pipe_param`（jKSIkviMlIAfQbRSJuhY1）
- 防腐代码：`/form-render/coating_code`（LuPMliaonAjuF2GAZ_5Cu）
- 默认列表：`/form-render/pipe_level_id/v/__legacy_default_list_view__`（WF0FiS7Ne5cgEFYE08q40）
- 材质代号表：`/form-render/material_category`（_ohYUnZvZmSmT_yCrTzCS）
- 焊材表：`/form-render/welding_consumable`（MiFJdDZfJI4nymQAZx-4Z）
- 人员信息表：`/form-render/person_info`（V_qrhy-85O0y8Lm3Ou2R3）
- 委托单明细：`/form-render/inspection_commission_item`（x8B6moUnUBe5qsYjbX2RS）
- 工艺焊接数据库：`/form-render/weld_process_data`（6ilvPJTYfejVSEfZfGwVy）
- 应用配置：`/form-render/app_config`（d94b66eff028466db7c65）
- 抽口明细：`/form-render/inspection_sample_item`（h1P8VF0Rw7D4WqRhKboQ9）
- 抽检批次表：`/form-render/inspection_sample_batch`（8JWa6BkejlpHaCnpGOdvY）
- 未委托抽口明细：`/page-render/uncommissioned_items_page`（e84c5c5d8ff846bf96567）
- 检测委托单：`/form-render/inspection_commission`（_i_T8pxx-pBKekrqQnWqM）
- 焊工表：`/form-render/welder`（alwvkSLPmIwzDyBPPWcko）
- 焊接抽检看板：`/page-render/weld_inspection_dashboard`（bNQbqI-nCesWMwulD_VQv）
- 焊接记录：`/form-render/weld_record_item`（0rLAx6Rh3ELO9A9ubiG1I）
- 焊接记录录入：`/form-render/weld_record_entry`（pU1IS7g7yqMxlCTZ1Xdf5）
- 委托单生成与核对：`/page-render/commission_page`（mn_commission_pg_093）
- 委托单流水号：`/form-render/commission_seq`（mn_commission_seq111）
- 构件数据库：`/form-render/steel_component/v/__legacy_default_list_view__`（mFGSMTGPC43XmUrHTOfv5）
- 结构日报：`/form-render/steel_record/v/__legacy_default_list_view__`（lfRxChqBYaNJf2UFV-FQk）
- 班组长工作量统计：`/page-render/steel_workload_dashboard`（kXL1zGnprS34bSvXfltV1）
- 临时组拼件台账：`/page-render/steel_assembly_ledger`（kOaJQFXWZPpcPy--21hQC）
- 管道材料管理：`/material-pipe`（hdiQvmf9Huq0r5kXXzs27，catalog）
- 管道材料基础表：`/form-render/pipe_material_base/v/__legacy_default_list_view__`（p2HT3SmqiQMWV9xn63rP9）
- 管道材料库明细：`/form-render/pipe_material_item/v/__legacy_default_list_view__`（dDrTAISmfbUeVqhxTAh7i）
- 结构材料管理：`/material-structure`（YPt8EPpivqsuxJk0Adjz_，catalog）
- 结构材料明细：`/form-render/structure_material_item/v/__legacy_default_list_view__`（HN8c_bixmMZDXrNdV8QuT）

> 已知异常：菜单「焊接面板」(/page-render/weld_panel) 在 `page_meta` 中无对应页面；本包原样保留，建议目标库删除或补页面。

### 字典（全部 13 个，global）
`NDC_mark`、`Process`、`acceptance_level`、`defect_mark`、`frame_code`、`inspection_method`、`process_step`、`project_code`、`unit_no`、`weld_mark`、`weld_method`、`weld_type`、`welding_position`

### 工作流（ai_workflow，保留 3 / 剔除 3）
- `inspection_confirm_commission`（抽检确认委托，id=`wf_confirm_commission`）
- `inspection_generate_commission`（抽检生成委托，id=`f2af1efd589f41e483180`）
- `weld_record_sync`（焊接记录更新数据库，id=`3FRbbQk24SkAAObOJWNig`）

剔除：`a222`、`test`、`weld_record_sync_process`（未被任何保留表单/页面引用；注意 `workflow_definition` 表为空，实际工作流数据在 `ai_workflow` 表）

### 其他平台数据
- 应用：`core_application` 1 行（WeldManager）
- `core_system_config`：`config_group='weld'` 3 行（其他 AI/钉钉平台配置未导出）
- `code_sequence`：15 行（`steel_record` 按日期的日报单号序列 + `inspection_commission` 委托单流水）
- `form_sub_table`：当前 7 个有效表单对应的 active 行（7 行）
- 未导出：`core_user`、`core_dept`、`core_role`、`core_user_role`、`core_role_menu`（无应用菜单映射）、`core_file_manager`（无上传控件依赖）、AI/钉钉/调度/打印报告模板等平台级数据

## 4. 关键依赖（迁移后别漏）

1. **用户 ID 依赖与用户→人员同步**：`steel.record.leader` / `crew_members` 为 `core_user.id`；`steel_person_*_available`、`steel_leader_last_crew`、`steel_workload_*` 通过 `core_user` 按 id/手机号关联 `person_info`。目标库若重建用户，需保持 ID 或做数据重映射。`core_user` 的触发器 `trg_core_user_sync_person` 由 `sql/12_core_user_sync_trigger.sql` 创建：用户新增/改姓名/手机号/职位/删除标记会同步 `person_info`（`title→work_type`、`mobile→phone`、`name→name`，缺记录且职位非空自动新增，删除只置 `is_valid=false`）；`person_info` 数据包已含 2026-12-20 回填的 19 条有职位缺人员记录的用户（共 101 条）。
2. **组拼件**：`steel.assembly`/`assembly_item` 由触发器自动生成，迁移时只带结构/触发器；导入日报数据后执行 `41_steel_regenerate_assembly.sql`。
3. **编码流水号**：`code_sequence` 已包含；不导入会导致新日报/委托单号从 1 开始或冲突。
4. **定时/手工操作**：平台无调度任务（`core_scheduler_job` 为空）；工作流手动触发与表单/页面脚本完成。
5. **图片/文件**：无表单上传控件依赖；如平台文件管理有历史文件，需单独迁移 `/data/storage`、`/data/minio` 或对象存储。

## 5. 剔除项一览（汇总）

- database: steel 9 张临时/备份表；weld_manager 71 张备份/测试表；weld_manager 6 个未用视图
- data sources: 13 个未引用/旧版数据源
- forms: `test2`、`test3`、`pipe`；pages: `weld_record`；menus: 测试3
- workflows: `a222`、`test`、`weld_record_sync_process`
- public 备份表（`bak_*`、`form_meta_bak_*`、`painting_code_bak_*`）不在导出范围
- 临时数据：组拼件数据不迁移（自动重建）
