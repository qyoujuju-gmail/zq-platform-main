-- =============================================================================
-- §087  抽口候选池：给 weld_joint 包一层视图 + 建只读表单 + 改抽口选择器
--       已执行 2026-10-11。本文件为可重放存档。
--
-- 背景（为什么必须包一层视图，而不是直接用 weld_joint 裸表）：
--   抽口选择器（表单 inspection_sample_batch 字段 weld_joint_no）走
--   GET /api/online_dev/form-data/{formCode}/list，后端按 form_meta.main_table 取数。
--   原配置 formCode = weld_process_data，main_table = weld_joint（裸表）。
--   查证 weld_joint 30 列里【没有任何焊工/人员列】，也拿不到明细上的两条路径检验批列
--   （inspection_batch_rt / inspection_batch_pt 在 weld_record_item 上）。
--   故用「以 weld_joint 打头、一行一道口、聚合明细两列」的视图补上。
--
-- 为什么新建表单而不是改 weld_process_data：
--   weld_process_data 主表 weld_joint 是【可写】的，它自身是录入表单（带焊口编号/
--   管线号/页码/排序等输入框），且被 weld_record_entry（焊接记录录入）共用做选口器。
--   视图不可写，主表一换必崩。故保留 weld_process_data 原样，新建只读表单。
--
-- ★ 纪律：weld_joint_pick 只能当【选择器数据源】，禁止在前端开放成可编辑表单。
--
-- 口径（路径分组）：
--   RT 组 = RT / PA / UT / TOFD ；PT 组 = PT / MT
--   current_path_batch 按【焊口自己的 inspection_method】派生，不传参 ——
--   实测同一管线上不同焊口的检测方式可以不同（7011-10"-P-09101 上 C3 是 PT、4 是 RT），
--   不能按管线一刀切。选择器第 4 条过滤(inspection_method eq)已限定在当前检测方式，
--   第 5 条只需把 targetField 由 inspection_batch 换成 current_path_batch。
--
-- ── 结构要点（改这个表单时的坑）────────────────────────────────────────────
--   * 抽口字段 weld_joint_no 不在 form_config.items 顶层！items 只有 12 个批次级字段，
--     它嵌在 sub-table 类型字段 inspection_sample_item 内部的列定义里，
--     且在 form_config 中出现【两份】（表单侧 + 表格侧），两份的文本空格还不一致。
--   * 因此不能用 jsonb_set 打在 '{items}' 顶层 —— 会原地重建数组，静默不生效。
--     本脚本改用「锚定键名的文本正则替换」，字节级 diff，'g' 覆盖全部副本。
--
-- ── 已知副作用（已核实无损）────────────────────────────────────────────────
--   本脚本执行前，一次错误的 jsonb_set 尝试把整列 form_config 过了一遍 jsonb，
--   原始空格丢失、对象键序被规范化：19928 字符 → 17228 字符（-2700）。
--   核实方式（备份 vs 现值）：
--     ① 把备份按本脚本同样的 2 处正则替换正常化后与现值做 jsonb 相等比较 → true
--     ② 顶层 16 个键逐一比对 → 除 items 外全部相等；items 两侧长度同为 9464，
--        12 个字段的 type:field 结构完全一致
--   结论：解析出的内容除那 2 处（共 3 个值）外完全相同，无数据丢失。
--   平台每次保存表单本就会重新序列化，该副作用无害。
--
-- 备份：weld_manager.bak_weld_joint_pick_20261011（inspection_sample_batch 原 form_config）
-- 回滚：
--   UPDATE public.form_meta SET form_config = (
--     SELECT form_config FROM weld_manager.bak_weld_joint_pick_20261011)
--    WHERE code = 'inspection_sample_batch';
--   DELETE FROM public.form_meta WHERE code = 'weld_joint_pick';
--   DROP VIEW IF EXISTS weld_manager.v_weld_joint_pick;
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份被改的表单配置（IF NOT EXISTS：重放时不覆盖原始备份） ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_weld_joint_pick_20261011 AS
SELECT sys_create_datetime, code, form_config
FROM public.form_meta WHERE code = 'inspection_sample_batch';

-- ---------- 2. 候选池视图：一行一道口 ----------
CREATE OR REPLACE VIEW "weld_manager"."v_weld_joint_pick" AS
SELECT wj.*,
       b.inspection_batch_rt,
       b.inspection_batch_pt,
       CASE WHEN wj.inspection_method IN ('PA','UT','TOFD') THEN b.inspection_batch_rt
            WHEN wj.inspection_method = 'MT'                 THEN b.inspection_batch_pt
            ELSE b.inspection_batch_rt
       END AS current_path_batch
FROM weld_manager.weld_joint wj
LEFT JOIN LATERAL (
  SELECT max(i.inspection_batch_rt) AS inspection_batch_rt,
         max(i.inspection_batch_pt) AS inspection_batch_pt
  FROM weld_manager.weld_record_item i
  WHERE i.weld_joint_id = wj.id          -- 同口多行聚合，天然一行一道口
) b ON true;

COMMENT ON VIEW "weld_manager"."v_weld_joint_pick"
  IS '抽口选口候选池：以 weld_joint 为一行一道口，聚合焊接记录明细上的两条路径检验批列；只读，仅作选择器数据源，禁止当可编辑表单用';
COMMENT ON COLUMN "weld_manager"."v_weld_joint_pick"."inspection_batch_rt"
  IS 'RT路径检验批号（由明细行聚合，同口同值）：空=本路径未抽过';
COMMENT ON COLUMN "weld_manager"."v_weld_joint_pick"."inspection_batch_pt"
  IS 'PT路径检验批号（由明细行聚合，同口同值）：空=本路径未抽过';
COMMENT ON COLUMN "weld_manager"."v_weld_joint_pick"."current_path_batch"
  IS '本路径检验批号：按本口 inspection_method 派生的路径（RT/PA/UT/TOFD→RT；MT→PT）取对应列，空=本路径未抽过。抽口过滤用这一列';

-- ---------- 3. 新建只读表单：克隆 weld_process_data，只换主表与身份信息 ----------
INSERT INTO public.form_meta
  (id, application_id, name, code, form_type, description, status, version,
   db_config, main_table, main_table_schema, main_table_database,
   show_in_mobile, globally_visible, icon, icon_bg_color,
   form_config, list_config, sort, is_deleted,
   sys_create_datetime, sys_update_datetime, sys_creator_id, sys_dept_id)
SELECT 'WeldJointPick00000001', application_id,
       '抽口候选口池（只读）', 'weld_joint_pick', form_type,
       'v_weld_joint_pick 视图的只读表单，仅供「抽口」选择器取数，请勿在前端开放录入（视图不可写）',
       status, version,
       db_config, 'v_weld_joint_pick', main_table_schema, main_table_database,
       false, globally_visible, icon, icon_bg_color,
       form_config, list_config, sort, false,
       now(), now(), sys_creator_id, sys_dept_id
FROM public.form_meta WHERE code = 'weld_process_data'
ON CONFLICT (code) DO NOTHING;          -- 重放安全

-- ---------- 4. 抽口选择器：换表单 + 第 5 条过滤改吃 current_path_batch ----------
--   锚定键名做文本替换，'g' 覆盖两份副本（含空格不一致的那份）。
--   重放时正则不再匹配（值已改），天然幂等。
UPDATE public.form_meta
SET form_config = regexp_replace(
      regexp_replace(
        form_config::text,
        '"formCode"(\s*):(\s*)"weld_process_data"',
        '"formCode"\1:\2"weld_joint_pick"', 'g'),
      '"targetField"(\s*):(\s*)"inspection_batch"',
      '"targetField"\1:\2"current_path_batch"', 'g')::json,
    sys_update_datetime = now()
WHERE code = 'inspection_sample_batch'
  AND form_config::text ~ '"weld_process_data"|"inspection_batch"';

COMMIT;

-- ---------- 5. 核验 ----------
\echo '===== 新表单 ====='
SELECT code, name, main_table, main_table_schema, status
FROM public.form_meta WHERE code IN ('weld_process_data', 'weld_joint_pick');

\echo '===== 选择器：两份副本的 formCode 与第5条过滤 ====='
SELECT v -> 'formCode' AS form_code, v -> 'formFilters' -> 4 AS filter_5,
       v -> 'formFilters' -> 3 -> 'targetField' AS filter_4_target
FROM public.form_meta f, LATERAL jsonb_path_query(f.form_config::jsonb, '$.**.formSelectorConfig') v
WHERE f.code = 'inspection_sample_batch';

\echo '===== 视图规模 / 路径分支 ====='
SELECT count(*) AS rows FROM weld_manager.v_weld_joint_pick;
SELECT inspection_method, count(*) AS joints, count(current_path_batch) AS has_batch
FROM weld_manager.v_weld_joint_pick GROUP BY 1 ORDER BY 1;
