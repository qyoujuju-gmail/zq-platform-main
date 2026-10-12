-- =============================================================================
-- §094  ③ 预委托草稿页对齐模拟页（开发方案/生成委托_模拟交互.html 第 ③ 屏）
--
-- 需求（用户）：页面与模拟页「差别太大」，先对齐 ③ 预委托草稿这一屏。
--
-- 模拟页 ③ 的样子（第 427-453 行）：
--   标题「预委托草稿（N 张待确认）」 + 按钮[返回看板][确认委托]
--   列：委托单号·单元号·管线号·检测方式·焊接方式·抽检批次·明细数·检测比例·状态·操作
--   「状态」格渲染成 <span class="pill w">预委托</span>（每行都一样，就是批次状态）
--
-- 库里现状（commission_page）：
--   标题「预委托委托单」；按钮块只有[预生成委托][确认委托]；列 10 个：
--   委托单号·单元号·管线号·检测方式·焊接方式·抽检批次·明细数·抽检比例·委托日期·操作
--
-- ★ 关键一处，模拟页自己写了警告（第 1525 行）：「不能拿委托头的 status 当预委托标记」。
--   实测确认它是对的：inspection_commission.status 现在 15 张【全是「进行中」】，
--   预委托批次的委托头也是「进行中」——它由触发器 fn_sync_commission_status 按
--   weld_record 明细算，跟「预生成」这件事无关。
--   所以「状态」列绑【批次状态】b.status（本页 WHERE 已限定 = 预委托），
--   并把数据源里那个永远显示「进行中」的 c.status 去掉，免得两列 status 打架。
--
-- 本脚本做三件事（都是库内配置，不动前端代码）：
--   ① 数据源 inspection_commission_pre：删 c.status、加 b.status AS batch_status
--   ② 表格列：删「委托日期」列、「抽检比例」改名「检测比例」、在操作列前插「状态」列
--   ③ 表格标题改「预委托草稿」；按钮块追加[返回看板]（跳看板并带回当前筛选）
--
-- 三处做不到、如实说明（模拟页有、本平台没有的能力）：
--   * 标题里的动态张数「（N 张待确认）」：DataTable 标题是纯文本
--     （DataTable.vue:261 `{{ widget.props.title }}`），不支持占位符，只能写死标题。
--   * 「预委托」胶囊样式：列只认 prop/label/width/align，没有 tag/formatter（核过），
--     状态列是纯文本。
--   * 「明细数」格里的「(建议 N)」「含 N 口改批次」角标：需要逐行算差值，表格部件没有该能力。
--   这三条要真做，得改前端部件（涉及重建 web 镜像），不在本次范围。
--
-- 按钮「返回看板」的写法（读 QuickLinks.vue:82-137 得出）：
--   非 workflow 的菜单项会走 navigateTo(menu)：用 menu.path + menu.query，
--   query 是「输出参数名 → 取值键」映射，取值优先 route.query、兜底全局筛选参数；
--   path 不带 /app 前缀，navigateTo 会自动补（子应用模式）。
--
-- 备份：weld_manager.bak_ds_094（数据源）、weld_manager.bak_page_meta_094（页面）
-- 回滚：
--   UPDATE public.core_data_source d SET sql_content = b.sql_content
--     FROM weld_manager.bak_ds_094 b WHERE d.code = b.code;
--   UPDATE public.page_meta p SET page_config = b.page_config
--     FROM weld_manager.bak_page_meta_094 b WHERE p.code = b.code;
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_ds_094 AS
SELECT code, name, sql_content FROM public.core_data_source WHERE code = 'inspection_commission_pre';

CREATE TABLE IF NOT EXISTS weld_manager.bak_page_meta_094 AS
SELECT id, code, page_config FROM public.page_meta WHERE code = 'commission_page';

-- ---------- 2. 数据源：换掉委托头 status，换成批次状态 ----------
DO $ds$
DECLARE
  v_sql text;
BEGIN
  SELECT sql_content INTO v_sql FROM public.core_data_source WHERE code = 'inspection_commission_pre';
  IF v_sql IS NULL THEN RAISE EXCEPTION '§094 找不到数据源 inspection_commission_pre'; END IF;

  IF v_sql LIKE '%batch_status%' THEN
    RAISE NOTICE '§094 数据源已有 batch_status，跳过'; RETURN;
  END IF;
  IF v_sql NOT LIKE '%, c.status,%' THEN
    RAISE EXCEPTION '§094 数据源里的 c.status 不在预期位置，先看定义再改';
  END IF;

  v_sql := replace(v_sql, ', c.status,', ',');
  IF v_sql NOT LIKE '%AS item_count%' THEN
    RAISE EXCEPTION '§094 数据源里找不到 AS item_count，先看定义再改';
  END IF;
  v_sql := replace(v_sql, 'AS item_count', 'AS item_count, b.status AS batch_status');

  UPDATE public.core_data_source
  SET sql_content = v_sql, sys_update_datetime = now()
  WHERE code = 'inspection_commission_pre';

  RAISE NOTICE '§094 数据源已改：去 c.status、加 b.status AS batch_status';
END
$ds$;

-- ---------- 3. 页面：列 / 标题 / 按钮 ----------
DO $pg$
DECLARE
  v_tbl   int;      -- 表格部件下标
  v_ops   int;      -- 按钮部件下标
  v_cols  jsonb;
  v_ops_idx int;    -- 「操作」列在 columns 里的序号（1-based）
  v_head  jsonb;
  v_tail  jsonb;
  v_menus jsonb;
BEGIN
  SELECT (w.ord - 1)::int INTO v_tbl
  FROM public.page_meta p, jsonb_array_elements(p.page_config::jsonb -> 'widgets') WITH ORDINALITY w(wt, ord)
  WHERE p.code = 'commission_page' AND w.wt ->> 'i' = 'tbl-comm';
  IF v_tbl IS NULL THEN RAISE EXCEPTION '§094 找不到表格部件 tbl-comm'; END IF;

  SELECT (w.ord - 1)::int INTO v_ops
  FROM public.page_meta p, jsonb_array_elements(p.page_config::jsonb -> 'widgets') WITH ORDINALITY w(wt, ord)
  WHERE p.code = 'commission_page' AND w.wt ->> 'i' = 'btn-ops';
  IF v_ops IS NULL THEN RAISE EXCEPTION '§094 找不到按钮部件 btn-ops'; END IF;

  -- 3a. 列：删「委托日期」、改名「检测比例」、插「状态」
  SELECT p.page_config::jsonb -> 'widgets' -> v_tbl -> 'props' -> 'columns' INTO v_cols
  FROM public.page_meta p WHERE p.code = 'commission_page';

  -- 先剔除 委托日期 / 已是 batch_status 的（幂等），并把 抽检比例 改名 检测比例
  SELECT COALESCE(jsonb_agg(
           CASE WHEN x ->> 'prop' = 'inspection_ratio'
                THEN jsonb_set(x, '{label}', '"检测比例"')
                ELSE x END ORDER BY o), '[]'::jsonb) INTO v_cols
  FROM jsonb_array_elements(v_cols) WITH ORDINALITY t(x, o)
  WHERE (x ->> 'prop') NOT IN ('commission_date', 'batch_status');

  IF NOT EXISTS (SELECT 1 FROM jsonb_array_elements(v_cols) x WHERE x ->> 'prop' = 'inspection_ratio') THEN
    RAISE EXCEPTION '§094 剔除后没有 inspection_ratio 列，先看表格列定义';
  END IF;

  -- 插到「操作」列之前（找不到操作列就直接追加到末尾）
  SELECT min(o) INTO v_ops_idx
  FROM jsonb_array_elements(v_cols) WITH ORDINALITY t(x, o)
  WHERE x ->> 'prop' = 'ops';

  IF v_ops_idx IS NULL THEN
    v_cols := v_cols || jsonb_build_array(
      '{"prop":"batch_status","label":"状态","align":"center","width":80}'::jsonb);
    RAISE NOTICE '§094 没有操作列，「状态」追加到末尾';
  ELSE
    SELECT COALESCE(jsonb_agg(x ORDER BY o), '[]'::jsonb) INTO v_head
    FROM jsonb_array_elements(v_cols) WITH ORDINALITY t(x, o) WHERE o < v_ops_idx;
    SELECT COALESCE(jsonb_agg(x ORDER BY o), '[]'::jsonb) INTO v_tail
    FROM jsonb_array_elements(v_cols) WITH ORDINALITY t(x, o) WHERE o >= v_ops_idx;
    v_cols := v_head
              || jsonb_build_array('{"prop":"batch_status","label":"状态","align":"center","width":80}'::jsonb)
              || v_tail;
    RAISE NOTICE '§094 「状态」列插在操作列（第 % 列）之前', v_ops_idx;
  END IF;

  UPDATE public.page_meta
  SET page_config = jsonb_set(jsonb_set(
        page_config::jsonb,
        ARRAY['widgets', v_tbl::text, 'props', 'columns'], v_cols),
        ARRAY['widgets', v_tbl::text, 'props', 'title'], '"预委托草稿"'),
      sys_update_datetime = now()
  WHERE code = 'commission_page';

  -- 3b. 按钮块：追加「返回看板」（非 workflow → 直接跳转）
  SELECT p.page_config::jsonb -> 'widgets' -> v_ops -> 'props' -> 'menus' INTO v_menus
  FROM public.page_meta p WHERE p.code = 'commission_page';

  IF EXISTS (SELECT 1 FROM jsonb_array_elements(v_menus) m WHERE m ->> 'title' = '返回看板') THEN
    RAISE NOTICE '§094 按钮块已有「返回看板」，跳过';
  ELSE
    v_menus := v_menus || jsonb_build_array(
      '{"title":"返回看板","path":"/page-render/weld_inspection_dashboard",
        "query":{"filter_method_group":"filter_method_group","filter_welding_type":"filter_welding_type"}}'::jsonb);

    UPDATE public.page_meta
    SET page_config = jsonb_set(jsonb_set(
          page_config::jsonb,
          ARRAY['widgets', v_ops::text, 'props', 'menus'], v_menus),
          ARRAY['widgets', v_ops::text, 'props', 'columns'], to_jsonb(jsonb_array_length(v_menus))),
        sys_update_datetime = now()
    WHERE code = 'commission_page';
    RAISE NOTICE '§094 按钮块追加「返回看板」，按钮数 %、列数同步为 %',
      jsonb_array_length(v_menus), jsonb_array_length(v_menus);
  END IF;
END
$pg$;

COMMIT;

-- ---------- 4. 核验 ----------
\echo '===== 数据源（应有 batch_status、无裸的 c.status）====='
SELECT code,
       (sql_content LIKE '%batch_status%')          AS 有批次状态,
       (sql_content ~ 'c\.status')                  AS 仍取委托头状态
FROM public.core_data_source WHERE code = 'inspection_commission_pre';
SELECT sql_content FROM public.core_data_source WHERE code = 'inspection_commission_pre';

\echo '===== 页面列清单（顺序应与模拟页 ③ 一致）====='
SELECT t.ord - 1 AS 序号, x ->> 'prop' AS 字段, x ->> 'label' AS 表头, x ->> 'width' AS 宽
FROM public.page_meta p,
     LATERAL (SELECT (w.ord - 1)::int AS idx
              FROM jsonb_array_elements(p.page_config::jsonb -> 'widgets') WITH ORDINALITY w(wt, ord)
              WHERE w.wt ->> 'i' = 'tbl-comm') k,
     jsonb_array_elements(p.page_config::jsonb -> 'widgets' -> k.idx -> 'props' -> 'columns')
       WITH ORDINALITY t(x, ord)
WHERE p.code = 'commission_page' ORDER BY 1;

\echo '===== 表格标题 + 按钮块 ====='
SELECT w.wt ->> 'i' AS 部件, w.wt -> 'props' ->> 'title' AS 标题,
       w.wt -> 'props' ->> 'columns' AS 列数,
       (SELECT string_agg(m ->> 'title' || COALESCE('→' || (m ->> 'path'), ''), ' | ')
        FROM jsonb_array_elements(w.wt -> 'props' -> 'menus') m) AS 按钮
FROM public.page_meta p, jsonb_array_elements(p.page_config::jsonb -> 'widgets') w(wt)
WHERE p.code = 'commission_page' AND w.wt ->> 'i' IN ('tbl-comm', 'btn-ops');

\echo '===== 数据源实跑（把参数写死，看列与状态值）====='
SELECT c.commission_no, c.inspection_method, c.welding_method, c.inspection_batch,
       b.status AS batch_status, c.inspection_ratio,
       (SELECT count(*) FROM weld_manager.inspection_commission_item ci
        WHERE ci.inspection_commission_id = c.id) AS item_count
FROM weld_manager.inspection_commission c
JOIN weld_manager.inspection_sample_batch b ON b.batch_no = c.inspection_batch
WHERE b.status = '预委托' AND false;   -- 参数写死为「不过滤」，当前应为空集
\echo '-- 当前预委托批次数（预生成后才有行）--'
SELECT status, count(*) FROM weld_manager.inspection_sample_batch GROUP BY 1 ORDER BY 1;

\echo '===== 除表格/按钮两个部件外，页面其余部分未动（应为 t）====='
SELECT (b.page_config::jsonb - 'widgets') = (p.page_config::jsonb - 'widgets') AS 页面骨架未变,
       jsonb_array_length(b.page_config::jsonb -> 'widgets') AS 备份部件数,
       jsonb_array_length(p.page_config::jsonb -> 'widgets') AS 现部件数,
       (SELECT count(*) FROM jsonb_array_elements(p.page_config::jsonb -> 'widgets') w
        WHERE w ->> 'i' NOT IN ('tbl-comm', 'btn-ops')) AS 其它部件数
FROM weld_manager.bak_page_meta_094 b, public.page_meta p
WHERE p.code = 'commission_page';
