-- =============================================================================
-- §112  修「预委托草稿」表：JOIN 批次表导致的行数翻倍 + 委托一生成就空
--
-- 背景（2026-10-12 用户拍板"要修"）：
--   page_meta.code='commission_page' 上第一张表的数据源 inspection_commission_pre
--   有两个毛病：
--     ① 行数翻倍：`JOIN inspection_sample_batch b ON b.batch_no = c.inspection_batch`
--        而 **一个批次号在批次表里有多行**（唯一键是 批次号+单元号+管线号，PA06 那批 8 行）
--        → 同一张委托单在列表里重复出现，明细数看着也对不上。
--        （§110 建明细表时就踩过这个坑，当时已记在脚本注释里。）
--     ② 恒空：硬过滤 `b.status = '预委托'`，而"确认委托"会把批次刷成「已委托」
--        → 16 张单全都看不到，页面看着像空的（用户最初反馈的"明细是空的"就是这么来的）。
--
-- 改法（最小改动，不动函数、不动前端）：
--   * 批次状态/焊接方式一律改用 EXISTS / 标量子查询，**不再平铺 JOIN 批次表** → 一行一张单
--   * 过滤条件从 `= 预委托` 放宽到 `IN (预委托, 已委托)` → 草稿和已生成的单都能核对
--   * batch_status 用 string_agg(DISTINCT ...) 聚合，避免多行覆盖
--   * 页面这张表的标题「预委托草稿」→「委托单（草稿 / 已生成）」，状态列名 →「批次状态」
--   * 菜单项「检测委托单抽检」→「委托单生成与核对」（这页现在是 生成+确认+核对 的作业台）
--
-- 备份/回滚：bak_ds_112 / bak_page_meta_112 / bak_menu_112；回滚见文件末尾。
-- =============================================================================
\set ON_ERROR_STOP on

-- psql 变量插值保护（否则 $sql$ 里的 :method_group 会被替成空串）
\set method_group ':method_group'
\set welding_type ':welding_type'

BEGIN;

-- ---------- 1. 备份 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_ds_112 AS
SELECT * FROM public.core_data_source WHERE false;
INSERT INTO weld_manager.bak_ds_112
SELECT * FROM public.core_data_source
WHERE code = 'inspection_commission_pre'
  AND NOT EXISTS (SELECT 1 FROM weld_manager.bak_ds_112);

CREATE TABLE IF NOT EXISTS weld_manager.bak_page_meta_112 (
  code varchar(100), page_config json,
  backup_datetime timestamp without time zone DEFAULT now()
);
INSERT INTO weld_manager.bak_page_meta_112 (code, page_config)
SELECT code, page_config FROM public.page_meta
WHERE code = 'commission_page'
  AND NOT EXISTS (SELECT 1 FROM weld_manager.bak_page_meta_112);

CREATE TABLE IF NOT EXISTS weld_manager.bak_menu_112 AS
SELECT * FROM public.core_menu WHERE false;
INSERT INTO weld_manager.bak_menu_112
SELECT * FROM public.core_menu
WHERE id = 'mn_commission_pg_093'
  AND NOT EXISTS (SELECT 1 FROM weld_manager.bak_menu_112);

\echo '===== 1. 改前：老写法到底重复了几行（同一张单出现几次） ====='
SELECT c.commission_no, count(*) AS 老写法的行数
FROM weld_manager.inspection_commission c
JOIN weld_manager.inspection_sample_batch b ON b.batch_no = c.inspection_batch
WHERE b.status = '预委托'
  AND ('' = '' OR (CASE WHEN c.inspection_method IN ('PA','UT','TOFD') THEN 'RT'
                        WHEN c.inspection_method = 'MT' THEN 'PT'
                        ELSE c.inspection_method END) = '')
GROUP BY c.commission_no ORDER BY 2 DESC LIMIT 5;

\echo '===== 2. 改前：老写法（预委托）总行数 vs 新写法（预委托+已委托）总行数 ====='
SELECT (SELECT count(*) FROM weld_manager.inspection_commission c
        JOIN weld_manager.inspection_sample_batch b ON b.batch_no = c.inspection_batch
        WHERE b.status = '预委托') AS 老_预委托行数;

-- ---------- 3. 改数据源 ----------
DO $patch$
DECLARE v_sql text;
BEGIN
  v_sql := $sql$
SELECT c.id, c.commission_no, c.unit_no, c.line_no, c.inspection_method, c.welding_method,
       c.inspection_batch, c.inspection_ratio, c.project_code, c.acceptance_level,
       c.commission_date,
       (SELECT count(*) FROM weld_manager.inspection_commission_item ci
         WHERE ci.inspection_commission_id = c.id) AS item_count,
       (SELECT string_agg(DISTINCT b.status, ' / ')
          FROM weld_manager.inspection_sample_batch b
         WHERE b.batch_no = c.inspection_batch AND b.status IS NOT NULL) AS batch_status
FROM weld_manager.inspection_commission c
WHERE EXISTS (SELECT 1 FROM weld_manager.inspection_sample_batch b
               WHERE b.batch_no = c.inspection_batch
                 AND b.status IN ('预委托', '已委托'))
  AND (:method_group = '' OR (CASE WHEN c.inspection_method IN ('PA','UT','TOFD') THEN 'RT'
                                   WHEN c.inspection_method = 'MT' THEN 'PT'
                                   ELSE c.inspection_method END) = :method_group)
  AND (:welding_type = '' OR EXISTS (SELECT 1 FROM weld_manager.inspection_sample_batch b
                                      WHERE b.batch_no = c.inspection_batch
                                        AND b.welding_type = :welding_type))
ORDER BY c.commission_no
$sql$;

  UPDATE public.core_data_source
     SET description = '检测委托单页：列出已进入委托流程（批次状态 预委托/已委托）的委托单，含明细数。'
                       '⚠ 批次表按 batch_no 是多行，状态/焊接方式必须用 EXISTS+聚合子查询，绝不平铺 JOIN（否则同一张单重复出现）。',
         sql_content = v_sql, status = true, is_deleted = false,
         sys_update_datetime = now(), sys_modifier_id = 'local'
   WHERE code = 'inspection_commission_pre';

  IF NOT FOUND THEN
    RAISE EXCEPTION '§112 找不到数据源 inspection_commission_pre';
  END IF;
  RAISE NOTICE '§112 数据源 inspection_commission_pre 已修（EXISTS 防翻倍 + 放宽到 已委托）';
END
$patch$;

-- ---------- 4. 页面这张表的标题 / 状态列名 ----------
DO $patch$
DECLARE v_idx int;
BEGIN
  SELECT (t.ord - 1) INTO v_idx
  FROM public.page_meta p,
       LATERAL jsonb_array_elements(p.page_config::jsonb->'widgets') WITH ORDINALITY AS t(w, ord)
  WHERE p.code = 'commission_page' AND t.w->>'i' = 'tbl-comm';

  IF v_idx IS NULL THEN
    RAISE EXCEPTION '§112 找不到 tbl-comm 组件';
  END IF;

  UPDATE public.page_meta
     SET page_config = jsonb_set(
           jsonb_set(
             jsonb_set(page_config::jsonb,
                       ARRAY['widgets', v_idx::text, 'props', 'title'],
                       '"委托单（草稿 / 已生成）"', true),
             ARRAY['widgets', v_idx::text, 'props', 'columns'],
             (SELECT jsonb_agg(
                       CASE WHEN col->>'prop' = 'batch_status'
                            THEN jsonb_set(col, '{label}', '"批次状态"')
                            WHEN col->>'prop' = 'item_count'
                            THEN jsonb_set(col, '{label}', '"焊口数"')
                            ELSE col END)
                FROM jsonb_array_elements(page_config::jsonb->'widgets'->v_idx->'props'->'columns') AS col),
             true),
           ARRAY['widgets', v_idx::text, 'h'], '20'::jsonb, true)::json,
         sys_update_datetime = now(), sys_modifier_id = 'local'
   WHERE code = 'commission_page';

  RAISE NOTICE '§112 表标题改为「委托单（草稿 / 已生成）」，列名 状态→批次状态、明细数→焊口数';
END
$patch$;

-- ---------- 5. 菜单改名 ----------
DO $patch$
DECLARE v_cnt int;
BEGIN
  UPDATE public.core_menu
     SET name = '委托单生成与核对', title = '委托单生成与核对',
         sys_update_datetime = now(), sys_modifier_id = 'local'
   WHERE id = 'mn_commission_pg_093';
  GET DIAGNOSTICS v_cnt = ROW_COUNT;
  IF v_cnt = 0 THEN
    RAISE EXCEPTION '§112 找不到菜单 mn_commission_pg_093（commission_page 那项）';
  END IF;
  RAISE NOTICE '§112 菜单名 →「委托单生成与核对」';
END
$patch$;

COMMIT;

\echo '===== 3. 改后：新数据源行数（应 = 委托单数，不再翻倍） ====='
SELECT (SELECT count(*) FROM weld_manager.inspection_commission c
        WHERE EXISTS (SELECT 1 FROM weld_manager.inspection_sample_batch b
                       WHERE b.batch_no = c.inspection_batch AND b.status IN ('预委托','已委托'))) AS 新写法的行数,
       (SELECT count(*) FROM weld_manager.inspection_commission) AS 委托单总数;

\echo '===== 4. 改后：列表内容（一行一张单，批次状态是聚合值） ====='
SELECT c.commission_no, c.inspection_method, c.inspection_batch,
       (SELECT string_agg(DISTINCT b.status, ' / ') FROM weld_manager.inspection_sample_batch b
         WHERE b.batch_no = c.inspection_batch AND b.status IS NOT NULL) AS batch_status,
       (SELECT count(*) FROM weld_manager.inspection_commission_item ci
         WHERE ci.inspection_commission_id = c.id) AS item_count
FROM weld_manager.inspection_commission c
WHERE EXISTS (SELECT 1 FROM weld_manager.inspection_sample_batch b
               WHERE b.batch_no = c.inspection_batch AND b.status IN ('预委托','已委托'))
ORDER BY c.commission_no LIMIT 8;

\echo '===== 5. 自查：落库 SQL 参数保留 + 组件标题 + 菜单名 ====='
SELECT (sql_content LIKE '%:method_group%') AS 含method_group,
       (sql_content LIKE '%:welding_type%') AS 含welding_type,
       (sql_content LIKE '%JOIN weld_manager.inspection_sample_batch%') AS 还在平铺JOIN
FROM public.core_data_source WHERE code = 'inspection_commission_pre';
SELECT t.w->>'i' AS 组件, t.w->'props'->>'title' AS 标题
FROM public.page_meta p, LATERAL jsonb_array_elements(p.page_config::jsonb->'widgets') AS t(w)
WHERE p.code = 'commission_page' ORDER BY (t.w->>'y')::int;
SELECT id, name, path FROM public.core_menu WHERE id IN ('mn_commission_pg_093','mn_commission_seq111');

-- =============================================================================
-- 回滚：
--   UPDATE public.core_data_source SET sql_content = (SELECT sql_content FROM
--     weld_manager.bak_ds_112 ORDER BY sys_create_datetime LIMIT 1)
--    WHERE code = 'inspection_commission_pre';
--   UPDATE public.page_meta p SET page_config = b.page_config, sys_update_datetime = now()
--     FROM weld_manager.bak_page_meta_112 b
--    WHERE p.code = 'commission_page' AND b.code = 'commission_page';
--   UPDATE public.core_menu SET name = '检测委托单抽检', title = '检测委托单抽检'
--    WHERE id = 'mn_commission_pg_093';
-- =============================================================================
