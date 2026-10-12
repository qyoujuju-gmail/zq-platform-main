-- =============================================================================
-- §105  专用选口页 P3-a（库侧第一步）：焊工覆盖口径落「应用配置」+ 加一条读配置的数据源
--
-- 背景（2026-10-12 用户拍板）：
--   P3 需要「焊工覆盖口径」开关（累计 / 本批次）。用户已有自己的「应用配置」页面
--   （form-render 表单 code = app_config，主表就是 public.core_system_config，
--   config_group = 'weld'）—— 所以口径这一行插进去，用户在自己页面就能改，
--   **不走平台 _core 系统设置页，不改任何平台前端文件**。
--
-- 本脚本做两件事：
--   1) core_system_config 插一行：weld / welder_coverage_scope / cumulative
--      （取值 cumulative=累计（默认）／batch=本批次；说明写进 description）
--   2) 数据源 weld_app_config：给前端一条「读应用配置」的通用口
--      （选口弹窗打开时读一次，拿 p_mode 传给 §100 的 weld_pick_coverage）
--
-- 口径（沿用 §100 的三条铁律，写这类 SQL 必须遵守）：
--   * 参数统一在开头 p CTE 里 CAST(:p_x AS varchar) —— 这条数据源**无参数**，直接 SELECT
--   * SQL 里不能出现 `::` 强转（参数扫描器是朴素正则）
--   * 只允许 SELECT / WITH，结果上限 1000 行
--
-- 影响面：只新增 1 行配置 + 1 条数据源；不动 weld_manager 任何业务表、不动视图。
--   welder_coverage_scope 读不到时前端回落 'cumulative'（§100 的 p_mode 默认值同款）。
--
-- 备份/回滚：weld_manager.bak_sys_config_105 / bak_ds_app_config_105；回滚见文件末尾。
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_sys_config_105 AS
SELECT * FROM public.core_system_config WHERE false;

INSERT INTO weld_manager.bak_sys_config_105
SELECT * FROM public.core_system_config WHERE config_group = 'weld';

CREATE TABLE IF NOT EXISTS weld_manager.bak_ds_app_config_105 AS
SELECT * FROM public.core_data_source WHERE false;

INSERT INTO weld_manager.bak_ds_app_config_105
SELECT * FROM public.core_data_source WHERE code = 'weld_app_config';

\echo '===== 1. 备份完成（改前 weld 组配置行 / 同码数据源）====='
SELECT (SELECT count(*) FROM weld_manager.bak_sys_config_105) AS 备份配置行数,
       (SELECT count(*) FROM weld_manager.bak_ds_app_config_105) AS 备份数据源行数;

\echo '===== 2. 改前：weld 组现有配置 ====='
SELECT config_key, config_value, description, status
FROM public.core_system_config
WHERE config_group = 'weld' AND NOT is_deleted
ORDER BY sort, config_key;

-- ---------- 3. 落配置行（幂等） ----------
DO $patch$
BEGIN
  IF EXISTS (SELECT 1 FROM public.core_system_config
              WHERE config_group = 'weld' AND config_key = 'welder_coverage_scope') THEN
    UPDATE public.core_system_config
       SET description = '焊工覆盖口径：cumulative=累计（默认，一个焊工号曾经被抽检过即算覆盖）／batch=本批次（必须在本张批次单里抽到）',
           status = true,
           is_deleted = false,
           sys_update_datetime = now(),
           sys_modifier_id = 'local'
     WHERE config_group = 'weld' AND config_key = 'welder_coverage_scope';
    RAISE NOTICE '§105 welder_coverage_scope 已存在：只刷说明/状态，**不覆盖用户已改的值**';
  ELSE
    INSERT INTO public.core_system_config
      (id, config_group, config_key, config_value, description,
       is_secret, status, sort, is_deleted,
       sys_create_datetime, sys_update_datetime, sys_creator_id)
    VALUES
      ('cfg_weldcover105001', 'weld', 'welder_coverage_scope', 'cumulative',
       '焊工覆盖口径：cumulative=累计（默认，一个焊工号曾经被抽检过即算覆盖）／batch=本批次（必须在本张批次单里抽到）',
       false, true, 10, false, now(), now(), 'local');
    RAISE NOTICE '§105 welder_coverage_scope 已插入（默认 cumulative）';
  END IF;
END
$patch$;

-- ---------- 4. 读配置的数据源（无参数） ----------
DO $patch$
DECLARE
  v_sql text;
BEGIN
  v_sql := $sql$
SELECT config_key,
       config_value,
       description
FROM public.core_system_config
WHERE config_group = 'weld'
  AND status = true
  AND is_deleted = false
ORDER BY sort, config_key
$sql$;

  IF EXISTS (SELECT 1 FROM public.core_data_source WHERE code = 'weld_app_config') THEN
    UPDATE public.core_data_source
       SET name = '抽口应用配置',
           source_type = 'sql',
           db_connection = 'default',
           description = '专用选口页：读应用配置（core_system_config 的 weld 组）。选口弹窗用它拿 welder_coverage_scope。',
           sql_content = v_sql,
           params = '[]'::json,
           result_type = NULL,
           cache_enabled = false,
           status = true,
           is_deleted = false,
           sys_update_datetime = now(),
           sys_modifier_id = 'local'
     WHERE code = 'weld_app_config';
  ELSE
    INSERT INTO public.core_data_source
      (id, code, name, source_type, db_connection, description, sql_content, params,
       cache_enabled, status, is_deleted, sort, sys_create_datetime, sys_update_datetime, sys_creator_id)
    VALUES
      ('ds_weldappcfg10500001', 'weld_app_config', '抽口应用配置', 'sql', 'default',
       '专用选口页：读应用配置（core_system_config 的 weld 组）。选口弹窗用它拿 welder_coverage_scope。',
       v_sql, '[]'::json, false, true, false, 102, now(), now(), 'local');
  END IF;

  RAISE NOTICE '§105 数据源 weld_app_config 已就位';
END
$patch$;

COMMIT;

\echo '===== 5. 改后：weld 组配置（应有 welder_coverage_scope = cumulative）====='
SELECT config_key, config_value, description, status
FROM public.core_system_config
WHERE config_group = 'weld' AND NOT is_deleted
ORDER BY sort, config_key;

\echo '===== 6. 数据源自查（应为 1 行、params 为空数组、无 :: 强转）====='
SELECT code, name, source_type, status,
       json_array_length(params) AS 参数个数,
       (sql_content LIKE '%::%')  AS 含双冒号强转
FROM public.core_data_source WHERE code = 'weld_app_config';

\echo '===== 7. 模拟执行：这条数据源实际会返回什么（前端拿到的就是它）====='
SELECT config_key, config_value
FROM public.core_system_config
WHERE config_group = 'weld' AND status = true AND is_deleted = false
ORDER BY sort, config_key;

-- =============================================================================
-- 回滚：
--   -- 配置行：删掉本脚本新增的那行（若用户已在页面上改过值，先备份再删）
--   DELETE FROM public.core_system_config
--    WHERE config_group = 'weld' AND config_key = 'welder_coverage_scope'
--      AND id = 'cfg_weldcover105001';
--   -- 数据源：
--   DELETE FROM public.core_data_source WHERE code = 'weld_app_config';
--   -- 若改前已有同码/同行，从备份恢复：
--   INSERT INTO public.core_data_source SELECT * FROM weld_manager.bak_ds_app_config_105;
-- =============================================================================
