-- =============================================================================
-- §089  抽口明细补「焊接方法」列（缺陷修复）
--
-- 缺陷（用户指出）：
--   生成委托时【不同的焊接方法要分开】—— core_system_config.commission_group_fields
--   = 'welding_method'，fn_generate_commissions 正是按焊接方法拆单。
--   但「抽出来的数据」inspection_sample_item 18 列里只有 welding_type（焊接方式
--   BW/SW/FW），【没有 welding_method】，所以抽口明细上看不出这道口是 GTAW 还是
--   GTAW+SMAW，委托也没法从抽口结果里追溯拆单依据。
--
-- 实测取值（weld_joint.welding_method）：
--   BW: GTAW 19571 | GTAW+SMAW 11045 | SMAW 1 | 空 2
--   SW: GTAW 20284 | SMAW 2024 | GTAW+SMAW 29 | MAW 1 | 空 1
--   FW: GTAW+SMAW 2363 | GTAW 199 | GTAW+SNAM 3
--   （注：GTAW+SNAM 3 条、MAW 1 条 疑为录入笔误，本次不动）
--
-- 三件事，同一条数据链：
--   ① DDL：inspection_sample_item 加 welding_method
--   ② 回填：从 weld_joint 补齐存量 46 行
--   ③ 表单：抽口明细子表加「焊接方法」列，带 valueLink 自动从候选池带值
--   ④ 视图：v_uncommissioned_items 末尾追加 welding_method（它就是"抽出来的数据"，
--      未委托明细页据此展示拆单依据）
--
-- 关于 ③ 的联动机制（与现有 3 个字段完全一致）：
--   子表字段 props 里写 enableValueLink + valueSourceField=焊口编号字段 +
--   valueDisplayField=候选池里的列名。现有：process→process、weld_joint_id→id、
--   weld_no→weld_no。候选池 v_weld_joint_pick 通过 wj.* 已自带 welding_method。
--
-- 列定义路径（实测定位，不是猜的）：
--   form_config.items[11] = sub-table 字段 inspection_sample_item
--   form_config.items[11].children = 13 个列定义；children[11] = 工序(process)
--   追加位置用 jsonb_array_length 动态算，避免写死下标。
--   注：用 jsonb_path_query 的 $.** 查这个结构会因 lax 模式把数组元素重复一遍，
--       看起来像"两份副本"，实际只有一份 —— 别被它骗（§087 的注释已更正）。
--
-- 备份：weld_manager.bak_form_meta_089（inspection_sample_batch 原 form_config）
--       weld_manager.bak_v_uncommissioned_items_089（原视图定义）
-- 回滚：
--   UPDATE public.form_meta SET form_config = (SELECT form_config FROM
--     weld_manager.bak_form_meta_089) WHERE code = 'inspection_sample_batch';
--   DO $r$ DECLARE d text; BEGIN
--     SELECT definition INTO d FROM weld_manager.bak_v_uncommissioned_items_089;
--     EXECUTE 'DROP VIEW IF EXISTS weld_manager.v_uncommissioned_items CASCADE';
--     EXECUTE d; END $r$;
--   ALTER TABLE weld_manager.inspection_sample_item DROP COLUMN welding_method;
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 0. 备份 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_form_meta_089 AS
SELECT sys_create_datetime, code, form_config
FROM public.form_meta WHERE code = 'inspection_sample_batch';

CREATE TABLE IF NOT EXISTS weld_manager.bak_v_uncommissioned_items_089 AS
SELECT 'CREATE OR REPLACE VIEW weld_manager.v_uncommissioned_items AS ' ||
       pg_get_viewdef('weld_manager.v_uncommissioned_items'::regclass, true) AS definition;

-- ---------- 1. DDL：加列 ----------
ALTER TABLE "weld_manager"."inspection_sample_item"
  ADD COLUMN IF NOT EXISTS "welding_method" varchar(50);
COMMENT ON COLUMN "weld_manager"."inspection_sample_item"."welding_method"
  IS '焊接方法（GTAW / SMAW / GTAW+SMAW 等）：生成委托按该列拆单（见 core_system_config.commission_group_fields=welding_method）；抽口保存时由所选焊口自动带出';

-- ---------- 2. 回填存量 ----------
UPDATE weld_manager.inspection_sample_item i
SET welding_method = wj.welding_method
FROM weld_manager.weld_joint wj
WHERE wj.id = i.weld_joint_id
  AND i.welding_method IS DISTINCT FROM wj.welding_method;

-- ---------- 3. 表单：抽口明细子表加「焊接方法」列 ----------
--   下标不写死：先按 field='inspection_sample_item' 反查 items 的下标，再取它的
--   children 数组长度作为追加位。（写死 11 会踩坑：WITH ORDINALITY 的序号是 1-based，
--   jsonb -> 是 0-based，差一位就静默 UPDATE 0。）
DO $f$
DECLARE
  v_idx  int;
  v_len  int;
  v_path text[];
BEGIN
  SELECT (i.ord - 1) INTO v_idx
  FROM public.form_meta f,
       jsonb_array_elements(f.form_config::jsonb -> 'items') WITH ORDINALITY AS i(it, ord)
  WHERE f.code = 'inspection_sample_batch'
    AND i.it ->> 'field' = 'inspection_sample_item';

  IF v_idx IS NULL THEN
    RAISE EXCEPTION '§089 在 form_config.items 里找不到 field=inspection_sample_item 的子表字段，先看结构再改';
  END IF;

  SELECT jsonb_array_length(f.form_config::jsonb -> 'items' -> v_idx -> 'children')
    INTO v_len
  FROM public.form_meta f WHERE f.code = 'inspection_sample_batch';

  IF v_len IS NULL THEN
    RAISE EXCEPTION '§089 子表字段（items 下标 %）没有 children 列数组', v_idx;
  END IF;

  IF EXISTS (
       SELECT 1 FROM public.form_meta f,
            jsonb_array_elements(f.form_config::jsonb -> 'items' -> v_idx -> 'children') c
       WHERE f.code = 'inspection_sample_batch' AND c ->> 'field' = 'welding_method') THEN
    RAISE NOTICE '§089 子表已有 welding_method 列，跳过'; RETURN;
  END IF;

  v_path := ARRAY['items', v_idx::text, 'children', v_len::text];
  RAISE NOTICE '§089 子表在 items[%]，children 有 % 列，追加到下标 %', v_idx, v_len, v_len;

  UPDATE public.form_meta
  SET form_config = jsonb_set(
      form_config::jsonb,
      v_path,
      $col$
      {"id": "9f2a1c7b4e6d4a8f9c3b5e7d1a2f4c60",
       "type": "input",
       "field": "welding_method",
       "label": "焊接方法",
       "props": {"width": "100%", "disabled": false, "required": false,
                 "maxlength": 50, "placeholder": "选择焊口后自动带出", "showWordLimit": true,
                 "enableValueLink": true,
                 "valueSourceField": "weld_joint_no",
                 "valueDisplayField": "welding_method"},
       "regList": [{"message": "最多输入 50 个字符", "pattern": "^.{0,50}$"}],
       "isSystemField": false}
      $col$::jsonb
    )::json,
    sys_update_datetime = now()
  WHERE code = 'inspection_sample_batch';
END
$f$;

-- ---------- 3b. 表格侧字段字典（tableConfigs）同步补列 ----------
--   form_config 里列信息有【两处】：
--     items[10].children  → 子表字段定义（表单侧，管控件与联动）  ← 3. 已改
--     tableConfigs[i].fields → 该表的数据库字段字典（管列识别）  ← 本步
--   两处都要有，缺一处子表就绑不上这一列。3b 按 alias 反查，不写死下标。
DO $t$
DECLARE
  v_idx int;
  v_len int;
BEGIN
  SELECT (t.ord - 1)::int INTO v_idx
  FROM public.form_meta f,
       jsonb_array_elements(f.form_config::jsonb -> 'tableConfigs') WITH ORDINALITY AS t(tc, ord)
  WHERE f.code = 'inspection_sample_batch'
    AND t.tc ->> 'alias' = 'inspection_sample_item';

  IF v_idx IS NULL THEN
    RAISE NOTICE '§089 tableConfigs 里无 alias=inspection_sample_item 条目，跳过';
    RETURN;
  END IF;

  IF EXISTS (
       SELECT 1 FROM public.form_meta f,
            jsonb_array_elements(f.form_config::jsonb -> 'tableConfigs' -> v_idx -> 'fields') x
       WHERE f.code = 'inspection_sample_batch' AND x ->> 'name' = 'welding_method') THEN
    RAISE NOTICE '§089 tableConfigs 已有 welding_method 字段，跳过'; RETURN;
  END IF;

  SELECT jsonb_array_length(f.form_config::jsonb -> 'tableConfigs' -> v_idx -> 'fields')
    INTO v_len FROM public.form_meta f WHERE f.code = 'inspection_sample_batch';

  UPDATE public.form_meta
  SET form_config = jsonb_set(
        form_config::jsonb,
        ARRAY['tableConfigs', v_idx::text, 'fields', v_len::text],
        '{"name":"welding_method","type":"varchar","scale":null,"comment":"焊接方法","nullable":true,"maxLength":50,"precision":null,"uniqueCheck":false,"isPrimaryKey":false}'::jsonb
      )::json,
      sys_update_datetime = now()
  WHERE code = 'inspection_sample_batch';

  RAISE NOTICE '§089 tableConfigs[%] 追加 welding_method（第 % 个字段）', v_idx, v_len + 1;
END
$t$;

-- ---------- 4. 视图：未委托明细末尾追加 welding_method ----------
CREATE OR REPLACE VIEW weld_manager.v_uncommissioned_items AS
SELECT b.id AS batch_id,
       b.batch_no,
       b.unit_no,
       b.line_no,
       b.inspection_method,
       b.welding_type,
       b.inspection_ratio,
       i.weld_joint_no,
       i.weld_no,
       i.weld_joint_id,
       CASE WHEN b.inspection_method = ANY (ARRAY['PA'::text, 'UT'::text, 'TOFD'::text]) THEN 'RT'::character varying
            WHEN b.inspection_method = 'MT'::text THEN 'PT'::character varying
            ELSE b.inspection_method END AS method_group,
       wj.weld_seq,
       i.welding_method                       -- §089 新增，追加在末尾
FROM weld_manager.inspection_sample_item i
JOIN weld_manager.inspection_sample_batch b
  ON b.batch_no = i.batch_no AND b.unit_no = i.unit_no AND b.line_no = i.line_no
 AND b.inspection_method = i.inspection_method AND b.welding_type = i.welding_type
LEFT JOIN weld_manager.weld_joint wj ON wj.id = i.weld_joint_id
WHERE (b.status IS NULL OR b.status = ''::text) AND b.inspection_method IS NOT NULL;

COMMENT ON VIEW weld_manager.v_uncommissioned_items
  IS '未委托的抽口明细（批次 status 为空）：抽口结果里还没成单的行，末列 welding_method 供生成委托按焊接方法拆单追溯';

COMMIT;

-- ---------- 5. 核验 ----------
\echo '===== 列已加、注释在位 ====='
SELECT column_name, data_type, col_description('weld_manager.inspection_sample_item'::regclass,
         (SELECT ordinal_position FROM information_schema.columns
          WHERE table_schema='weld_manager' AND table_name='inspection_sample_item'
            AND column_name='welding_method')) AS comment_head
FROM information_schema.columns
WHERE table_schema='weld_manager' AND table_name='inspection_sample_item'
  AND column_name='welding_method';

\echo '===== 回填结果（46 行里有多少带上了焊接方法）====='
SELECT count(*) AS 明细总数,
       count(welding_method) AS 有焊接方法,
       count(*) FILTER (WHERE welding_method IS NULL) AS 仍为空
FROM weld_manager.inspection_sample_item;

\echo '===== 焊接方法取值分布（明细表）====='
SELECT welding_method, count(*) FROM weld_manager.inspection_sample_item
GROUP BY 1 ORDER BY 2 DESC, 1;

\echo '===== items 顶层字段（用来看子表落在哪个下标）====='
SELECT i.ord - 1 AS 下标, i.it ->> 'field' AS 字段, i.it ->> 'type' AS 类型
FROM public.form_meta f,
     jsonb_array_elements(f.form_config::jsonb -> 'items') WITH ORDINALITY AS i(it, ord)
WHERE f.code = 'inspection_sample_batch'
ORDER BY 1;

\echo '===== 子表列顺序（新增的应在最后，紧跟焊接方式）====='
SELECT t.ord - 1 AS 下标, x ->> 'field' AS 字段, x ->> 'label' AS 标签,
       x -> 'props' ->> 'valueDisplayField' AS 联动取值列
FROM public.form_meta f,
     LATERAL (SELECT (i.ord - 1)::int AS idx
              FROM jsonb_array_elements(f.form_config::jsonb -> 'items') WITH ORDINALITY AS i(it, ord)
              WHERE i.it ->> 'field' = 'inspection_sample_item') k,
     jsonb_array_elements(f.form_config::jsonb -> 'items' -> k.idx -> 'children')
       WITH ORDINALITY AS t(x, ord)
WHERE f.code = 'inspection_sample_batch'
ORDER BY 1;

\echo '===== 视图末尾列 ====='
SELECT column_name FROM information_schema.columns
WHERE table_schema='weld_manager' AND table_name='v_uncommissioned_items'
ORDER BY ordinal_position;

\echo '===== 视图可查、内容正确 ====='
SELECT weld_joint_no, welding_type, welding_method, method_group
FROM weld_manager.v_uncommissioned_items LIMIT 12;
