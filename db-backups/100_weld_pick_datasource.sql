-- =============================================================================
-- §100  专用选口页 P1：把候选口池 / 焊工覆盖做成平台「数据源」
--
-- 背景（2026-10-12 用户拍板）：
--   P1 接口层不走「新建 FastAPI 模块」，改用平台自带的数据源执行接口：
--     GET /api/core/data-source/execute/{code}?param=...
--     POST /api/core/data-source/execute/{code}  body: {"params": {...}}
--   理由：core_data_source 的 sql_content 用 :param 真参数绑定、只允许
--   SELECT/WITH、上限 1000 行；配好即用，零后端代码、不重建镜像、
--   和 §095~§099 一样全部落在 db-backups 里可回滚。
--   （库里已有 weld_close_view / weld_joint_full 两条同款先例。）
--
-- 口径（全部实测过）：
--   * 候选范围：weld_joint 按 unit_no + line_no + welding_type（§097 定）
--   * 已焊接   ：weld_joint.process = 'WD'（实测全库仅 225 口；
--                weld_record_item 里 2000 行是**空占位行**——无焊口号/焊工/日期）
--   * 已委托   ：weld_record_item.inspection_mark 非空（§095：批号与标识同在委托时写，
--                故「批号非空 ⟺ 已委托」，不存在有批号没标识的中间态）
--   * 固定口   ：weld_joint.weld_no LIKE '%G'（实测命中 68 口，全部已焊接，未误伤）
--   * 在批次内 ：inspection_sample_item 挂在当前 batch_no 的单下（§099 委托后整张清空）
--   * 三层排序 ：welded_new(0) → commissioned(1) → unwelded(2)
--
-- ⚠ 三个坑（写这类 SQL 时必须遵守）：
--   1) 驱动是 asyncpg，**裸参数推不出类型**：`(:p_x IS NULL OR col = :p_x)` 会报
--      AmbiguousParameterError: could not determine data type of parameter $n。
--      → 所有参数统一在开头 `p` CTE 里 CAST(:p_x AS varchar)，全程只出现这一次。
--   2) 参数扫描器是朴素正则 `:(\w+)`（utils/sql_param_compile.py），
--      SQL 里**不能出现 `::` 强转**（`::jsonb` 会被当成参数名 jsonb）。
--      多值字段改用 string_to_array 拆，不用 jsonb 转换。
--   3) `_merge_params` 只认 params 里**声明过**的键，没声明的入参会被丢掉。
--      → 想接收的参数必须写进 params_def。
--
-- 备份/回滚：备份表 weld_manager.bak_ds_weld_pick_100；回滚见文件末尾。
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份现有同码数据源 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_ds_weld_pick_100 AS
SELECT * FROM public.core_data_source WHERE false;

INSERT INTO weld_manager.bak_ds_weld_pick_100
SELECT * FROM public.core_data_source
WHERE code IN ('weld_pick_candidates', 'weld_pick_coverage');

\echo '===== 1. 备份完成（改前若已有同码，行数 > 0）====='
SELECT count(*) AS 备份行数 FROM weld_manager.bak_ds_weld_pick_100;

-- ---------- 2. 写入两条数据源 ----------
DO $patch$
DECLARE
  v_sql_cand text;
  v_sql_cov  text;
  v_params_cand json;
  v_params_cov  json;
BEGIN

v_sql_cand := $sql$
WITH p AS (
  SELECT CAST(:p_unit_no AS varchar) AS unit_no,
         CAST(:p_line_no AS varchar) AS line_no,
         CAST(:p_welding_type AS varchar) AS welding_type,
         CAST(:p_inspection_method AS varchar) AS inspection_method,
         CAST(:p_batch_no AS varchar) AS batch_no,
         CAST(:p_weld_no AS varchar) AS weld_no,
         CAST(:p_welder_no AS varchar) AS welder_no,
         CAST(:p_keyword AS varchar) AS kw
),
agg AS (
  SELECT i.weld_joint_id,
         max(i.welder_no) AS welder_no,
         max(i.welder)    AS welder,
         max(i.welding_date) AS welding_date,
         max(NULLIF(i.inspection_mark, '')) AS inspection_mark,
         max(i.inspection_batch_rt) AS inspection_batch_rt,
         max(i.inspection_batch_pt) AS inspection_batch_pt
  FROM weld_manager.weld_record_item i
  WHERE i.weld_joint_id IS NOT NULL
  GROUP BY i.weld_joint_id
),
cur AS (
  SELECT DISTINCT it.weld_joint_id
  FROM weld_manager.inspection_sample_item it
  JOIN weld_manager.inspection_sample_batch b ON b.id = it.record_id
  CROSS JOIN p
  WHERE p.batch_no IS NOT NULL AND b.batch_no = p.batch_no
)
SELECT
  wj.id AS weld_joint_id,
  wj.unit_no,
  wj.line_no,
  wj.weld_no,
  wj.weld_joint_no,
  wj.welding_type,
  wj.welding_method,
  wj.spec,
  wj.material,
  wj.grade,
  wj.nominal_diameter,
  wj.page_no,
  wj.weld_seq,
  wj.process AS joint_process,
  regexp_replace(coalesce(a.welder_no, ''), '[\[\]"]', '', 'g') AS welder_no,
  a.welder,
  a.welding_date,
  CASE WHEN wj.weld_no LIKE '%G' THEN true ELSE false END AS is_fixed,
  CASE WHEN coalesce(wj.process, '') = 'WD' THEN true ELSE false END AS is_welded,
  CASE WHEN p.inspection_method = 'MT' THEN a.inspection_batch_pt ELSE a.inspection_batch_rt END AS current_path_batch,
  a.inspection_batch_rt,
  a.inspection_batch_pt,
  a.inspection_mark,
  CASE WHEN coalesce(a.inspection_mark, '') <> '' THEN true ELSE false END AS is_commissioned,
  CASE WHEN c.weld_joint_id IS NOT NULL THEN true ELSE false END AS in_current_batch,
  CASE WHEN coalesce(wj.process, '') <> 'WD' THEN 'unwelded'
       WHEN coalesce(a.inspection_mark, '') <> '' THEN 'commissioned'
       ELSE 'welded_new' END AS pick_state,
  CASE WHEN coalesce(wj.process, '') <> 'WD' THEN 2
       WHEN coalesce(a.inspection_mark, '') <> '' THEN 1
       ELSE 0 END AS pick_sort,
  CASE WHEN coalesce(wj.process, '') <> 'WD' THEN '未焊接'
       WHEN coalesce(a.inspection_mark, '') <> '' THEN '已委托，不可选'
       WHEN c.weld_joint_id IS NOT NULL THEN '已在本批次'
       ELSE '' END AS lock_reason,
  CASE WHEN coalesce(wj.process, '') = 'WD' AND coalesce(a.inspection_mark, '') = '' THEN true ELSE false END AS is_selectable
FROM weld_manager.weld_joint wj
CROSS JOIN p
LEFT JOIN agg a ON a.weld_joint_id = wj.id
LEFT JOIN cur c ON c.weld_joint_id = wj.id
WHERE wj.unit_no = p.unit_no
  AND wj.line_no = p.line_no
  AND (p.welding_type IS NULL OR wj.welding_type = p.welding_type)
  AND (p.weld_no IS NULL OR wj.weld_no ILIKE '%' || p.weld_no || '%')
  AND (p.welder_no IS NULL OR a.welder_no ILIKE '%' || p.welder_no || '%' OR a.welder ILIKE '%' || p.welder_no || '%')
  AND (p.kw IS NULL OR wj.weld_no ILIKE '%' || p.kw || '%' OR wj.weld_joint_no ILIKE '%' || p.kw || '%' OR a.welder ILIKE '%' || p.kw || '%')
ORDER BY pick_sort, wj.weld_seq NULLS LAST, wj.weld_no, wj.id
$sql$;

v_sql_cov := $sql$
WITH p AS (
  SELECT CAST(:p_unit_no AS varchar) AS unit_no,
         CAST(:p_line_no AS varchar) AS line_no,
         CAST(:p_welding_type AS varchar) AS welding_type,
         CAST(:p_batch_no AS varchar) AS batch_no,
         CAST(:p_mode AS varchar) AS mode
),
base AS (
  SELECT DISTINCT wj.id AS weld_joint_id,
         trim(both '"' from wn.value) AS welder_no,
         i.welder
  FROM weld_manager.weld_joint wj
  JOIN weld_manager.weld_record_item i ON i.weld_joint_id = wj.id
  CROSS JOIN p
  CROSS JOIN LATERAL unnest(
    string_to_array(trim(both '[]' from btrim(coalesce(i.welder_no, ''))), ',')
  ) AS wn(value)
  WHERE wj.unit_no = p.unit_no
    AND wj.line_no = p.line_no
    AND (p.welding_type IS NULL OR wj.welding_type = p.welding_type)
    AND trim(both '"' from wn.value) <> ''
),
mark AS (
  SELECT j.weld_joint_id, max(NULLIF(j.inspection_mark, '')) AS inspection_mark
  FROM weld_manager.weld_record_item j
  WHERE j.weld_joint_id IS NOT NULL
  GROUP BY j.weld_joint_id
),
cur AS (
  SELECT DISTINCT it.weld_joint_id
  FROM weld_manager.inspection_sample_item it
  JOIN weld_manager.inspection_sample_batch b ON b.id = it.record_id
  CROSS JOIN p
  WHERE p.batch_no IS NOT NULL AND b.batch_no = p.batch_no
)
SELECT t.welder_no,
       t.welder,
       t.total_cnt,
       t.picked_cnt,
       (t.picked_cnt > 0) AS covered,
       CASE WHEN t.total_cnt > 0 THEN round(1.0 * t.picked_cnt / t.total_cnt, 3) ELSE 0 END AS coverage_ratio
FROM (
  SELECT base.welder_no,
         max(base.welder) AS welder,
         count(*) AS total_cnt,
         count(*) FILTER (
           WHERE CASE WHEN coalesce(p.mode, 'cumulative') = 'batch'
                      THEN cur.weld_joint_id IS NOT NULL
                      ELSE coalesce(mark.inspection_mark, '') <> '' END
         ) AS picked_cnt
  FROM base
  CROSS JOIN p
  LEFT JOIN mark ON mark.weld_joint_id = base.weld_joint_id
  LEFT JOIN cur  ON cur.weld_joint_id  = base.weld_joint_id
  GROUP BY base.welder_no
) t
ORDER BY t.welder_no
$sql$;

v_params_cand := $p$[
  {"name":"p_unit_no","label":"单元号","type":"string","required":true},
  {"name":"p_line_no","label":"管线号","type":"string","required":true},
  {"name":"p_welding_type","label":"焊接方式","type":"string","required":false},
  {"name":"p_inspection_method","label":"检测方式（定批号路径）","type":"string","required":false},
  {"name":"p_batch_no","label":"当前批次号（标记已在本批次）","type":"string","required":false},
  {"name":"p_weld_no","label":"焊口号（模糊）","type":"string","required":false},
  {"name":"p_welder_no","label":"焊工号/姓名（模糊）","type":"string","required":false},
  {"name":"p_keyword","label":"关键字（模糊）","type":"string","required":false}
]$p$::json;

v_params_cov := $p$[
  {"name":"p_unit_no","label":"单元号","type":"string","required":true},
  {"name":"p_line_no","label":"管线号","type":"string","required":true},
  {"name":"p_welding_type","label":"焊接方式","type":"string","required":false},
  {"name":"p_batch_no","label":"当前批次号","type":"string","required":false},
  {"name":"p_mode","label":"口径（cumulative=累计 / batch=本批次）","type":"string","required":false,"default":"cumulative"}
]$p$::json;

  -- 候选口池
  IF EXISTS (SELECT 1 FROM public.core_data_source WHERE code = 'weld_pick_candidates') THEN
    UPDATE public.core_data_source
       SET name='抽口候选口池', source_type='sql', db_connection='default',
           description='专用选口页：候选焊口池（三层排序 + 置灰判定）。参数见 params。',
           sql_content=v_sql_cand, params=v_params_cand,
           result_type=NULL, cache_enabled=false, status=true,
           is_deleted=false, sys_update_datetime=now(), sys_modifier_id='local'
     WHERE code='weld_pick_candidates';
  ELSE
    INSERT INTO public.core_data_source
      (id, code, name, source_type, db_connection, description, sql_content, params,
       cache_enabled, status, is_deleted, sort, sys_create_datetime, sys_update_datetime, sys_creator_id)
    VALUES
      ('ds_weldpick_cand10001', 'weld_pick_candidates', '抽口候选口池', 'sql', 'default',
       '专用选口页：候选焊口池（三层排序 + 置灰判定）。参数见 params。',
       v_sql_cand, v_params_cand, false, true, false, 100, now(), now(), 'local');
  END IF;

  -- 焊工覆盖
  IF EXISTS (SELECT 1 FROM public.core_data_source WHERE code = 'weld_pick_coverage') THEN
    UPDATE public.core_data_source
       SET name='抽口焊工覆盖', source_type='sql', db_connection='default',
           description='专用选口页：按焊工统计该管线覆盖情况（累计/本批次两种口径）。',
           sql_content=v_sql_cov, params=v_params_cov,
           result_type=NULL, cache_enabled=false, status=true,
           is_deleted=false, sys_update_datetime=now(), sys_modifier_id='local'
     WHERE code='weld_pick_coverage';
  ELSE
    INSERT INTO public.core_data_source
      (id, code, name, source_type, db_connection, description, sql_content, params,
       cache_enabled, status, is_deleted, sort, sys_create_datetime, sys_update_datetime, sys_creator_id)
    VALUES
      ('ds_weldpick_cov100001', 'weld_pick_coverage', '抽口焊工覆盖', 'sql', 'default',
       '专用选口页：按焊工统计该管线覆盖情况（累计/本批次两种口径）。',
       v_sql_cov, v_params_cov, false, true, false, 101, now(), now(), 'local');
  END IF;

  RAISE NOTICE '§100 两条数据源已就位';
END
$patch$;

COMMIT;

\echo '===== 2. 就位情况 ====='
SELECT code, name, source_type, db_connection, status, json_array_length(params) AS 参数个数
FROM public.core_data_source WHERE code IN ('weld_pick_candidates','weld_pick_coverage');

\echo '===== 3. 自查：存进去的 SQL 含 p CTE 且无 :: 强转 ====='
SELECT code,
       (sql_content LIKE '%WITH p AS (%') AS 有参数CTE,
       (sql_content LIKE '%::%') AS 含双冒号强转
FROM public.core_data_source WHERE code IN ('weld_pick_candidates','weld_pick_coverage');

-- =============================================================================
-- 回滚：
--   DELETE FROM public.core_data_source WHERE code IN ('weld_pick_candidates','weld_pick_coverage');
--   -- 若改前已有同码行，再从备份恢复：
--   INSERT INTO public.core_data_source SELECT * FROM weld_manager.bak_ds_weld_pick_100;
-- =============================================================================
