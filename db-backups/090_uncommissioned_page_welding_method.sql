-- =============================================================================
-- §090  未委托明细页补「焊接方法」列（§089 的收尾）
--
-- 现象：§089 已把 welding_method 加到视图和明细表，但页面还是看不到。
-- 原因：页面是【页面设计器】的部件，列清单在 page_meta.page_config 里另写一份，
--       不会因为视图多了列就自动出现。
--
-- 链路（三层都查过了）：
--   ① 数据层 weld_manager.v_uncommissioned_items  ✅ §089 已加 welding_method
--   ② 取数层 public.core_data_source(code=v_uncommissioned_items)
--      sql_content = "SELECT * FROM v_uncommissioned_items WHERE (:method_group='' OR ...)"
--      → SELECT *，新列自动返回，【不需要改】
--   ③ 展示层 public.page_meta(code=uncommissioned_items_page)
--      page_config.widgets[i=tbl-items].props.columns = 8 列，没有焊接方法  ← 本步
--
-- 改动：只往 columns 末尾追加一列（当前 welding_type 是最后一个，追加后正好紧邻）。
--   用 jsonb_set 打在动态算出的下标上，不写死；重放幂等。
--
-- 备好：weld_manager.bak_page_meta_090（原 page_config）
-- 回滚：
--   UPDATE public.page_meta p SET page_config = b.page_config
--   FROM weld_manager.bak_page_meta_090 b WHERE p.code = b.code;
--
-- ★ 副作用（与 §087 同类，已知无损）：page_config 是 json 列，本步过了一遍 jsonb，
--   原始空格/换行会被规范化掉，解析出来的内容不变（末尾有语义等价比对）。
--   平台自己保存页面时也是重新序列化，该副作用无害。
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_page_meta_090 AS
SELECT id, code, name, page_config
FROM public.page_meta WHERE code = 'uncommissioned_items_page';

-- ---------- 2. 追加列 ----------
DO $p$
DECLARE
  v_idx  int;
  v_len  int;
  v_cols jsonb;
BEGIN
  SELECT (w.ord - 1)::int INTO v_idx
  FROM public.page_meta p,
       jsonb_array_elements(p.page_config::jsonb -> 'widgets') WITH ORDINALITY AS w(wt, ord)
  WHERE p.code = 'uncommissioned_items_page'
    AND w.wt ->> 'i' = 'tbl-items';

  IF v_idx IS NULL THEN
    RAISE EXCEPTION '§090 在 widgets 里找不到 i=tbl-items 的表格部件，先看页面结构再改';
  END IF;

  SELECT p.page_config::jsonb -> 'widgets' -> v_idx -> 'props' -> 'columns'
    INTO v_cols
  FROM public.page_meta p WHERE p.code = 'uncommissioned_items_page';

  IF v_cols IS NULL THEN
    RAISE EXCEPTION '§090 表格部件（widgets 下标 %）没有 props.columns', v_idx;
  END IF;

  IF EXISTS (SELECT 1 FROM jsonb_array_elements(v_cols) c WHERE c ->> 'prop' = 'welding_method') THEN
    RAISE NOTICE '§090 页面列里已有 welding_method，跳过'; RETURN;
  END IF;

  v_len := jsonb_array_length(v_cols);
  RAISE NOTICE '§090 tbl-items 在 widgets[%]，现有 % 列，追加到下标 %', v_idx, v_len, v_len;

  UPDATE public.page_meta
  SET page_config = jsonb_set(
        page_config::jsonb,
        ARRAY['widgets', v_idx::text, 'props', 'columns', v_len::text],
        '{"prop":"welding_method","align":"center","label":"焊接方法","width":110}'::jsonb
      )::json,
      sys_update_datetime = now()
  WHERE code = 'uncommissioned_items_page';
END
$p$;

COMMIT;

-- ---------- 3. 核验 ----------
\echo '===== 页面列清单（焊接方法应在最后）====='
SELECT t.ord - 1 AS 下标, c ->> 'prop' AS 字段, c ->> 'label' AS 表头, c ->> 'width' AS 宽
FROM public.page_meta p,
     jsonb_array_elements(p.page_config::jsonb -> 'widgets') WITH ORDINALITY AS w(wt, ord),
     LATERAL (SELECT (w.ord - 1)::int AS idx) k,
     jsonb_array_elements(p.page_config::jsonb -> 'widgets' -> k.idx -> 'props' -> 'columns')
       WITH ORDINALITY AS t(c, ord)
WHERE p.code = 'uncommissioned_items_page'
  AND w.wt ->> 'i' = 'tbl-items'
ORDER BY 1;

\echo '===== 除 widgets 外是否完全没动（应为 t）+ 部件数没变 ====='
SELECT (b.page_config::jsonb - 'widgets') = (p.page_config::jsonb - 'widgets') AS 除部件外全等,
       jsonb_array_length(b.page_config::jsonb -> 'widgets') AS 备份部件数,
       jsonb_array_length(p.page_config::jsonb -> 'widgets') AS 现部件数
FROM weld_manager.bak_page_meta_090 b, public.page_meta p
WHERE p.code = 'uncommissioned_items_page';

\echo '===== 表格部件除 columns 外是否没动（应为 t）====='
SELECT (b.tc - 'props') = (p.tc - 'props') AS 部件骨架未变,
       ((b.tc -> 'props') - 'columns') = ((p.tc -> 'props') - 'columns') AS 除列清单外未变
FROM (SELECT wt AS tc FROM weld_manager.bak_page_meta_090 b2,
             jsonb_array_elements(b2.page_config::jsonb -> 'widgets') wt
      WHERE wt ->> 'i' = 'tbl-items') b,
     (SELECT wt AS tc FROM public.page_meta p2,
             jsonb_array_elements(p2.page_config::jsonb -> 'widgets') wt
      WHERE p2.code = 'uncommissioned_items_page' AND wt ->> 'i' = 'tbl-items') p;

\echo '===== 取数层确实是 SELECT *（新列会自动返回，无需改）====='
SELECT code, (sql_content LIKE '%SELECT *%') AS 是星号取数
FROM public.core_data_source WHERE code = 'v_uncommissioned_items';
