-- =============================================================================
-- §091  收尾：删掉废弃列 weld_joint.inspection_batch（检验批改挂明细两列）
--
-- 口径（用户 2026-10-11 决定）：检验批不再挂焊口，改挂焊接记录明细
--   weld_record_item.inspection_batch_rt / inspection_batch_pt（§088 已把写入改道，
--   §087 已把抽口候选池改读这两列）。本脚本删掉旧列，把残余引用一并清干净。
--
-- ★ 删列前把所有引用面扫过了（含容易漏的两处）：
--   * pg_proc.prosrc              —— 0 个函数再写旧列（§088 已改完）
--   * 视图                        —— v_weld_joint_full（显式列）、v_weld_joint_pick
--                                    （wj.* 隐式展开），二者【无人依赖】
--   * form_meta 表单配置          —— weld_process_data / weld_joint_pick 各 3 处
--   * ★ ai_workflow 里的 SQL 字符串 —— SQL 存在表里，不在 prosrc，必须单独扫
--                                     → 唯一命中是确认工作流的【描述文案】，非 SQL
--   * ★ core_scheduler_job        —— 0 命中
--   * core_data_source / page_meta / core_system_config
--                                 —— 命中项都是【委托单自己表的 inspection_batch】
--                                    （同名不同表），一律不动
--
-- ★ 3 参 fn_generate_commissions 重载【保留】：它不是死代码 ——
--   线上工作流 inspection_generate_commission（抽检生成委托，未委托页那个按钮）
--   就是 3 参调用。删了会直接打挂「预生成委托」。
--
-- 顺序关键：必须先 DROP 两个视图 → 再 DROP COLUMN → 再 CREATE 视图。
--   反过来的话，wj.* 展开仍含旧列，新建的视图还会依赖它，删列会失败。
--
-- 备份：
--   weld_manager.bak_weld_joint_091       整表（含旧列的 34 个值）
--   weld_manager.bak_wj_col_091           旧列的类型 / 非空 / 注释
--   weld_manager.bak_view_def_091         两个视图的定义 + 视图注释 + ACL
--   weld_manager.bak_view_col_091         两个视图的列注释
--   weld_manager.bak_form_meta_091        两个表单的原 form_config / list_config
-- 回滚（按序）：
--   1) 恢复列：ALTER TABLE "weld_manager"."weld_joint" ADD COLUMN "inspection_batch" <类型见 bak_wj_col_091>;
--      UPDATE weld_manager.weld_joint wj SET inspection_batch = b.inspection_batch
--        FROM weld_manager.bak_weld_joint_091 b WHERE b.id = wj.id;
--   2) 重建视图：DROP VIEW + 用 bak_view_def_091.definition 重建（该定义含旧列，
--      所以必须在第 1 步之后执行），再用 bak_view_col_091 补列注释
--   3) 恢复表单：UPDATE public.form_meta p SET form_config = b.form_config, list_config = b.list_config
--        FROM weld_manager.bak_form_meta_091 b WHERE p.code = b.code;
--   4) 明细侧的 inspection_batch_rt / inspection_batch_pt 不受本脚本影响，无需回滚
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 0. 前置断言：确认没有函数还在写旧列 ----------
DO $chk$
DECLARE n int;
BEGIN
  SELECT count(*) INTO n
  FROM pg_proc p JOIN pg_namespace ns ON ns.oid = p.pronamespace
  WHERE ns.nspname = 'weld_manager'
    AND p.prosrc ~ 'UPDATE\s+weld_manager\.weld_joint[^;]*SET[^;]*inspection_batch(?!_)';
  IF n > 0 THEN
    RAISE EXCEPTION '§091 还有 % 个函数在写 weld_joint.inspection_batch，先改完再删列', n;
  END IF;
  RAISE NOTICE '§091 前置检查通过：无函数再写旧列';
END
$chk$;

-- ---------- 1. 备份 ----------
CREATE TABLE weld_manager.bak_weld_joint_091            AS SELECT * FROM weld_manager.weld_joint;
CREATE TABLE weld_manager.bak_wj_col_091               AS
  SELECT a.attname, format_type(a.atttypid, a.atttypmod) AS coltype,
         a.attnotnull, col_description(a.attrelid, a.attnum) AS col_comment
  FROM pg_attribute a
  WHERE a.attrelid = 'weld_manager.weld_joint'::regclass AND a.attname = 'inspection_batch' AND NOT a.attisdropped;
CREATE TABLE weld_manager.bak_view_def_091             AS
  SELECT c.relname AS view_name,
         'CREATE VIEW weld_manager.' || quote_ident(c.relname) || ' AS ' || pg_get_viewdef(c.oid, true) AS definition,
         obj_description(c.oid) AS view_comment,
         c.relacl::text AS acl
  FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
  WHERE n.nspname = 'weld_manager' AND c.relname IN ('v_weld_joint_full', 'v_weld_joint_pick');
CREATE TABLE weld_manager.bak_view_col_091             AS
  SELECT c.relname AS view_name, a.attnum, a.attname, col_description(c.oid, a.attnum) AS col_comment
  FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
  JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum > 0 AND NOT a.attisdropped
  WHERE n.nspname = 'weld_manager' AND c.relname IN ('v_weld_joint_full', 'v_weld_joint_pick');
CREATE TABLE weld_manager.bak_form_meta_091            AS
  SELECT code, form_config, list_config FROM public.form_meta
  WHERE code IN ('weld_process_data', 'weld_joint_pick');

\echo '===== 旧列元信息（回滚时按这个恢复）====='
SELECT attname, coltype, attnotnull, col_comment FROM weld_manager.bak_wj_col_091;
\echo '===== 视图 ACL（null = 默认，无需恢复授权）====='
SELECT view_name, acl FROM weld_manager.bak_view_def_091;

-- ---------- 2. 回填：34 道历史口按路径写明细列 ----------
UPDATE weld_manager.weld_record_item wi
SET inspection_batch_rt = CASE WHEN mg.g = 'RT' THEN c.inspection_batch ELSE wi.inspection_batch_rt END,
    inspection_batch_pt = CASE WHEN mg.g = 'PT' THEN c.inspection_batch ELSE wi.inspection_batch_pt END,
    sys_update_datetime  = now()
FROM weld_manager.inspection_commission c
JOIN weld_manager.inspection_commission_item ci ON ci.inspection_commission_id = c.id
CROSS JOIN LATERAL (SELECT CASE WHEN c.inspection_method IN ('PA','UT','TOFD') THEN 'RT'
                                WHEN c.inspection_method = 'MT'               THEN 'PT'
                                ELSE c.inspection_method END AS g) mg
WHERE c.inspection_batch IS NOT NULL
  AND wi.weld_joint_id = ci.weld_joint_id
  AND (CASE WHEN mg.g = 'RT' THEN wi.inspection_batch_rt IS DISTINCT FROM c.inspection_batch
            ELSE                    wi.inspection_batch_pt IS DISTINCT FROM c.inspection_batch END);

-- ---------- 3. 删视图 → 删列 → 重建视图 ----------
DROP VIEW weld_manager.v_weld_joint_full;
DROP VIEW weld_manager.v_weld_joint_pick;

ALTER TABLE "weld_manager"."weld_joint" DROP COLUMN "inspection_batch";

-- 3a. v_weld_joint_full：逐列列出（去掉 wj.inspection_batch 一行），中文别名原样保留
CREATE VIEW "weld_manager"."v_weld_joint_full" AS
SELECT wj.id,
       wj.sys_create_datetime,
       wj.sys_update_datetime,
       wj.sys_creator_id,
       wj.sys_modifier_id,
       wj.sys_dept_id,
       wj.sort,
       wj.unit_no,
       wj.line_no,
       wj.page_no,
       wj.weld_joint_no,
       wj.weld_no,
       wj.welding_type,
       wj.welding_method,
       wj.pipe_grade,
       wj.weld_mark,
       wj.inspection_mark,
       wj.remark,
       wj.nominal_diameter,
       wj.grade,
       wj.material,
       wj.secondary_material AS "副材质",
       wj.test_pkg_no,
       wj.process,
       pp.inch_diameter AS "寸径",
       pp.outer_diameter AS "外径",
       pp.wall_thickness AS "壁厚",
       COALESCE(wj.spec, pp.spec) AS "规格",
       wj.weld_seq
FROM weld_manager.weld_joint wj
LEFT JOIN weld_manager.pipe_param pp
  ON wj.nominal_diameter = pp.nominal_diameter AND wj.grade::text = pp.grade::text;

-- 3b. v_weld_joint_pick：wj.* 重建后自动不含旧列
CREATE VIEW "weld_manager"."v_weld_joint_pick" AS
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
  WHERE i.weld_joint_id = wj.id
) b ON true;

-- 3c. 恢复视图与列注释（DROP 会连注释一起丢掉）
DO $cm$
DECLARE r record;
BEGIN
  FOR r IN SELECT view_name, view_comment FROM weld_manager.bak_view_def_091 WHERE view_comment IS NOT NULL LOOP
    EXECUTE format('COMMENT ON VIEW weld_manager.%I IS %L', r.view_name, r.view_comment);
  END LOOP;
  -- 只贴还存在的列：旧列 inspection_batch 已删，它的注释（'检测批'）不该也贴不回去
  FOR r IN SELECT view_name, attname, col_comment FROM weld_manager.bak_view_col_091 WHERE col_comment IS NOT NULL LOOP
    IF EXISTS (SELECT 1 FROM pg_attribute a
               WHERE a.attrelid = format('weld_manager.%I', r.view_name)::regclass
                 AND a.attname = r.attname AND a.attnum > 0 AND NOT a.attisdropped) THEN
      EXECUTE format('COMMENT ON COLUMN weld_manager.%I.%I IS %L', r.view_name, r.attname, r.col_comment);
    ELSE
      RAISE NOTICE '§091 视图 %.% 已不存在（旧列），跳过其注释', r.view_name, r.attname;
    END IF;
  END LOOP;
  RAISE NOTICE '§091 视图/列注释已恢复';
END
$cm$;

-- ---------- 4. 清理两个表单里对旧列的三处引用 ----------
--   form_config.items            → 那个「检验批」输入框
--   form_config.tableConfigs[].fields → 字段字典里那条
--   list_config.columns          → 列表里那列「检验批」
DO $m$
DECLARE
  r record;
  v_items jsonb;
  v_tc    jsonb;
  v_cols  jsonb;
BEGIN
  FOR r IN SELECT code, form_config::jsonb AS fc, list_config::jsonb AS lc
           FROM public.form_meta WHERE code IN ('weld_process_data', 'weld_joint_pick') LOOP

    -- items
    SELECT COALESCE(jsonb_agg(x ORDER BY o), '[]'::jsonb) INTO v_items
    FROM jsonb_array_elements(r.fc -> 'items') WITH ORDINALITY t(x, o)
    WHERE x ->> 'field' IS DISTINCT FROM 'inspection_batch';

    -- tableConfigs[].fields
    SELECT COALESCE(jsonb_agg(
             (SELECT jsonb_set(tc, '{fields}', COALESCE(
                (SELECT jsonb_agg(y ORDER BY o2) FROM jsonb_array_elements(tc -> 'fields') WITH ORDINALITY u(y, o2)
                 WHERE y ->> 'name' IS DISTINCT FROM 'inspection_batch'), '[]'::jsonb))
             ) ORDER BY o), '[]'::jsonb) INTO v_tc
    FROM jsonb_array_elements(r.fc -> 'tableConfigs') WITH ORDINALITY s(tc, o);

    -- list_config.columns（先确认是数组，不是就报错停住）
    IF jsonb_typeof(r.lc -> 'columns') <> 'array' THEN
      RAISE EXCEPTION '§091 % 的 list_config.columns 不是数组，先看结构', r.code;
    END IF;
    SELECT COALESCE(jsonb_agg(x ORDER BY o), '[]'::jsonb) INTO v_cols
    FROM jsonb_array_elements(r.lc -> 'columns') WITH ORDINALITY t(x, o)
    WHERE x ->> 'field' IS DISTINCT FROM 'inspection_batch';

    UPDATE public.form_meta
    SET form_config = jsonb_set(jsonb_set(r.fc, '{items}', v_items), '{tableConfigs}', v_tc)::json,
        list_config = jsonb_set(r.lc, '{columns}', v_cols)::json,
        sys_update_datetime = now()
    WHERE code = r.code;

    RAISE NOTICE '§091 % 清理完成：items % 个、tableConfigs % 组、列表列 % 个',
      r.code, jsonb_array_length(v_items), jsonb_array_length(v_tc), jsonb_array_length(v_cols);
  END LOOP;
END
$m$;

-- ---------- 5. 更正确认工作流里已过期的描述文案（纯文案，不动 SQL） ----------
DO $d$
DECLARE n int;
BEGIN
  SELECT count(*) INTO n FROM information_schema.columns
  WHERE table_schema='public' AND table_name='ai_workflow' AND column_name='description';
  IF n = 0 THEN RAISE NOTICE '§091 ai_workflow 无 description 列，跳过文案更正'; RETURN; END IF;

  UPDATE public.ai_workflow
  SET description = replace(description,
        '回写 weld_joint.inspection_batch',
        '回写 weld_record_item.inspection_batch_rt / inspection_batch_pt')
  WHERE description LIKE '%回写 weld_joint.inspection_batch%';
  RAISE NOTICE '§091 工作流描述更正 % 行', (SELECT count(*) FROM public.ai_workflow
    WHERE description LIKE '%inspection_batch_rt / inspection_batch_pt%');
END
$d$;

COMMIT;

-- ---------- 6. 核验 ----------
\echo '===== 列已删除 ====='
SELECT count(*) AS 旧列还在吗 FROM information_schema.columns
WHERE table_schema='weld_manager' AND table_name='weld_joint' AND column_name='inspection_batch';

\echo '===== 回填结果：按批次看明细两列 ====='
SELECT inspection_batch_rt, inspection_batch_pt, count(*) AS 明细行数,
       count(DISTINCT weld_joint_id) AS 焊口数
FROM weld_manager.weld_record_item
WHERE inspection_batch_rt IS NOT NULL OR inspection_batch_pt IS NOT NULL
GROUP BY 1,2 ORDER BY 1,2;

\echo '===== 同口多行的口是否同值（应 0 行不一致）====='
SELECT count(*) AS 同口不同值的焊口数 FROM (
  SELECT weld_joint_id FROM weld_manager.weld_record_item
  GROUP BY weld_joint_id
  HAVING count(DISTINCT COALESCE(inspection_batch_rt,'~')) > 1
      OR count(DISTINCT COALESCE(inspection_batch_pt,'~')) > 1
) z;

\echo '===== 两个视图列数（full 应由 30 → 29）====='
SELECT c.relname AS 视图, count(*) AS 列数
FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
JOIN pg_attribute a ON a.attrelid=c.oid AND a.attnum>0 AND NOT a.attisdropped
WHERE n.nspname='weld_manager' AND c.relname IN ('v_weld_joint_full','v_weld_joint_pick')
GROUP BY 1 ORDER BY 1;

\echo '===== 视图可用 + 抽口候选池两列正常 ====='
SELECT count(*) AS 候选口数, count(current_path_batch) AS 本路径已抽过
FROM weld_manager.v_weld_joint_pick;
SELECT count(*) AS full视图行数 FROM weld_manager.v_weld_joint_full;

\echo '===== 两个表单已无旧列引用（应全 f）====='
SELECT code,
       (form_config::text ~ 'inspection_batch') AS 表单配置,
       (list_config::text ~ 'inspection_batch') AS 列表配置
FROM public.form_meta WHERE code IN ('weld_process_data','weld_joint_pick');

\echo '===== 全库残余裸用旧列（委托单自己的列会命中，属正常）====='
SELECT 'form_meta' AS 来源, code AS 名称 FROM public.form_meta WHERE form_config::text ~ 'inspection_batch(?!_)' OR list_config::text ~ 'inspection_batch(?!_)'
UNION ALL SELECT 'page_meta', code FROM public.page_meta WHERE page_config::text ~ 'inspection_batch(?!_)'
UNION ALL SELECT 'core_data_source', code FROM public.core_data_source WHERE COALESCE(sql_content,'') ~ 'inspection_batch(?!_)'
UNION ALL SELECT '视图', c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
  WHERE c.relkind IN ('v','m') AND pg_get_viewdef(c.oid) ~ 'inspection_batch(?!_)'
ORDER BY 1,2;

\echo '===== 3 参重载仍在（预生成委托在用）====='
SELECT p.oid::regprocedure AS 函数 FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
WHERE n.nspname='weld_manager' AND p.proname='fn_generate_commissions' ORDER BY p.pronargs;
