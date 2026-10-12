-- =============================================================================
-- §097  抽口选口修正：过滤只留焊接方式 + 视图补 item_inspection_mark + 回滚 §096
--
-- 口径（用户 2026-10-12 最终确认，替代 §096 的路径组思路）：
--   * 抽口面板【按焊接方式(welding_type)过滤】焊口 —— 不按检测方式、不按检测组。
--   * 排序：无检验批号在前、有检验批号在后。
--   * 置灰不可选：看【检测标识】(inspection_mark) 非空 = 已委托。
--   * 路径组整套作废：批次不加路径组字段、不派生、batch_no 保持 SP-日期 不变。
--
-- 根因回顾：@096 的 path_group 过滤 + 原有的 inspection_method eq 过滤，都是
--   「按检测方式挑口」，一旦批次检测方式(PA/MT/TOFD…)在焊口侧对不上就 0 行。
--   焊接方式才是抽口的分类键。
--
-- 本脚本做三件事（纯库对象 + 配置，不动前端）：
--   ① 视图 v_weld_joint_pick：去掉 path_group，新增 item_inspection_mark
--      （明细检测标识聚合，空串归一为 NULL）——给「置灰」用。
--   ② 批次单 inspection_sample_batch：从 §096 前备份恢复 form_config
--      （同时撤回 §096 的 path_group 字段/钩子派生/第4条过滤）。
--   ③ 再把选口过滤改成只留 unit_no / line_no / welding_type 三条。
--
-- 注意：视图要【删列】，CREATE OR REPLACE VIEW 不允许，必须 DROP + CREATE。
--
-- 备份：
--   weld_manager.bak_v_weld_joint_pick_097   （§096 后的视图定义，回滚用）
--   weld_manager.bak_form_sample_batch_097   （§096 后的 form_config，回滚用）
-- 回滚：
--   DROP VIEW weld_manager.v_weld_joint_pick;
--   <执行 bak_v_weld_joint_pick_097.create_sql>
--   UPDATE public.form_meta SET form_config=(SELECT form_config
--     FROM weld_manager.bak_form_sample_batch_097) WHERE code='inspection_sample_batch';
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份当前（§096 后）状态 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_v_weld_joint_pick_097 AS
SELECT 'CREATE OR REPLACE VIEW weld_manager.v_weld_joint_pick AS ' || definition AS create_sql,
       now() AS backed_up_at
FROM pg_views WHERE schemaname='weld_manager' AND viewname='v_weld_joint_pick';

CREATE TABLE IF NOT EXISTS weld_manager.bak_form_sample_batch_097 AS
SELECT code, form_config, now() AS backed_up_at
FROM public.form_meta WHERE code='inspection_sample_batch';

\echo '===== 1. 备份完成 ====='
SELECT (SELECT count(*) FROM weld_manager.bak_v_weld_joint_pick_097) AS 视图备份,
       (SELECT count(*) FROM weld_manager.bak_form_sample_batch_097) AS 表单备份;

-- ---------- 2. 视图：删 path_group，加 item_inspection_mark ----------
DROP VIEW IF EXISTS "weld_manager"."v_weld_joint_pick";

CREATE VIEW "weld_manager"."v_weld_joint_pick" AS
SELECT wj.*,
       b.inspection_batch_rt,
       b.inspection_batch_pt,
       CASE WHEN wj.inspection_method IN ('PA','UT','TOFD') THEN b.inspection_batch_rt
            WHEN wj.inspection_method = 'MT'                 THEN b.inspection_batch_pt
            ELSE b.inspection_batch_rt
       END AS current_path_batch,
       b.item_inspection_mark
FROM weld_manager.weld_joint wj
LEFT JOIN LATERAL (
  SELECT max(i.inspection_batch_rt) AS inspection_batch_rt,
         max(i.inspection_batch_pt) AS inspection_batch_pt,
         max(NULLIF(i.inspection_mark, '')) AS item_inspection_mark   -- 空串归一为 NULL
  FROM weld_manager.weld_record_item i
  WHERE i.weld_joint_id = wj.id          -- 同口多行聚合，天然一行一道口
) b ON true;

COMMENT ON VIEW "weld_manager"."v_weld_joint_pick"
  IS '抽口选口候选池：以 weld_joint 为一行一道口，聚合明细的检验批号与检测标识；只读，仅作选择器数据源，禁止当可编辑表单用';
COMMENT ON COLUMN "weld_manager"."v_weld_joint_pick"."item_inspection_mark"
  IS '该口焊接记录明细的检测标识聚合（空串归一为 NULL）。非空=已委托 → 抽口列表置灰不可选';
COMMENT ON COLUMN "weld_manager"."v_weld_joint_pick"."inspection_batch_rt"
  IS 'RT路径检验批号（明细聚合）：空=本路径未抽过；用于「无批号优先」排序';
COMMENT ON COLUMN "weld_manager"."v_weld_joint_pick"."inspection_batch_pt"
  IS 'PT路径检验批号（明细聚合）：空=本路径未抽过；用于「无批号优先」排序';

-- ---------- 3. 批次单：恢复 §096 前配置 + 过滤只留焊接方式 ----------
DO $patch$
DECLARE
  v_cfg jsonb;
  v_txt text;
  v_old text;
  v_new text;
BEGIN
  SELECT form_config INTO v_cfg FROM weld_manager.bak_form_sample_batch_096;
  IF v_cfg IS NULL THEN RAISE EXCEPTION '§097 找不到 §096 前备份 bak_form_sample_batch_096'; END IF;

  v_txt := v_cfg::text;

  v_old := $f$"formFilters": [{"filterType": "eq", "fixedValue": "WD", "sourceField": "unit_no", "targetField": "unit_no", "valueSource": "field"}, {"filterType": "eq", "sourceField": "line_no", "targetField": "line_no", "valueSource": "field"}, {"filterType": "eq", "sourceField": "welding_type", "targetField": "welding_type", "valueSource": "field"}, {"filterType": "eq", "sourceField": "inspection_method", "targetField": "inspection_method", "valueSource": "field"}, {"filterType": "null", "sourceField": "", "targetField": "current_path_batch", "valueSource": "fixed"}]$f$;
  v_new := $f$"formFilters": [{"filterType": "eq", "fixedValue": "WD", "sourceField": "unit_no", "targetField": "unit_no", "valueSource": "field"}, {"filterType": "eq", "sourceField": "line_no", "targetField": "line_no", "valueSource": "field"}, {"filterType": "eq", "sourceField": "welding_type", "targetField": "welding_type", "valueSource": "field"}]$f$;

  IF position(v_old in v_txt) = 0 THEN
    RAISE EXCEPTION '§097 formFilters 原段没匹配上，先看 §096 前备份的现值再改（事务已回滚）';
  END IF;
  v_txt := replace(v_txt, v_old, v_new);

  IF position('"sourceField": "inspection_method"' in v_txt) > 0 THEN
    RAISE EXCEPTION '§097 替换后仍残留 inspection_method 过滤，未替换干净';
  END IF;
  IF position('"targetField": "current_path_batch"' in v_txt) > 0 THEN
    RAISE EXCEPTION '§097 替换后仍残留 current_path_batch 过滤，未替换干净';
  END IF;

  EXECUTE format('UPDATE public.form_meta
                  SET form_config = %s::json, sys_update_datetime = now()
                  WHERE code = %L',
                 quote_literal(v_txt), 'inspection_sample_batch');
  RAISE NOTICE '§097 批次单已恢复基线并改为「只按焊接方式过滤」';
END
$patch$;

COMMIT;

-- ---------- 4. 核验 ----------
\echo '===== A. 视图列（应无 path_group，有 item_inspection_mark）====='
SELECT string_agg(column_name, ', ') AS 列
FROM information_schema.columns
WHERE table_schema='weld_manager' AND table_name='v_weld_joint_pick';

\echo '===== B. 视图 item_inspection_mark 非空口数（=已委托口数）====='
SELECT count(*) AS 总口数,
       count(item_inspection_mark) AS 已委托口数
FROM weld_manager.v_weld_joint_pick;

\echo '===== C. 批次单选口过滤（应只剩 3 条：unit_no/line_no/welding_type）====='
SELECT jsonb_pretty(v -> 'formFilters') AS filters
FROM public.form_meta f, LATERAL jsonb_path_query(f.form_config::jsonb, '$.**.formSelectorConfig') v
WHERE f.code='inspection_sample_batch';

\echo '===== D. 批次单 items / 钩子（应无 path_group，§096 已撤回）====='
SELECT string_agg(j ->> 'field', ', ') AS items字段
FROM public.form_meta f, jsonb_array_elements(f.form_config::jsonb -> 'items') j
WHERE f.code='inspection_sample_batch';
SELECT (lh -> 'actionConfig' ->> 'script') LIKE '%path_group%' AS 钩子仍含path_group
FROM public.form_meta f, jsonb_array_elements(f.form_config::jsonb -> 'lifecycleHooks') lh
WHERE f.code='inspection_sample_batch' AND lh ->> 'event' = 'beforeLoad';

\echo '===== E. 模拟选口池：只按焊接方式，7011/10 管线 BW 应全部出（不再按方法过滤）====='
SELECT welding_type, count(*) AS 可选口数,
       count(*) FILTER (WHERE item_inspection_mark IS NULL) AS 其中可选_未委托,
       count(*) FILTER (WHERE item_inspection_mark IS NOT NULL) AS 其中已委托_应灰
FROM weld_manager.v_weld_joint_pick
WHERE unit_no='7011/10' AND line_no='7011-4"-P-10102-B31AB1-S4'
GROUP BY 1 ORDER BY 1;