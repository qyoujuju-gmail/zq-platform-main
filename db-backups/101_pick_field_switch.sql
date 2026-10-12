-- =============================================================================
-- §101  专用选口页 P2：把批次表子表的「焊口编号」列换成 weld-joint-picker
--
-- 背景（2026-10-12）：
--   P2 前端组件 `web/apps/web-ele/src/components/zq-form/weld-joint-picker/`
--   已建好并接进 PreviewItem。本脚本把表单 `inspection_sample_batch` 子表
--   `inspection_sample_item` 里的选口控件从老的 form-selector（指向待退役的
--   `weld_joint_pick` 表单）换成新组件。
--
-- 现状（实测）：
--   子表第 10 列 field=weld_joint_no label=焊口编号
--     type        = form-selector
--     formCode    = weld_joint_pick          ← 待退役的表单
--     valueField  = weld_joint_no
--     props.expandMultipleToRows = true      ← 一行一口，已经是这么存的
--   真库 `weld_manager.inspection_sample_item` 确认是「一行一口」：
--     weld_joint_no 是普通字符串（不是 JSON 数组），weld_joint_id 单值 UUID
--
-- 为什么改了 3 处：
--   1) type           form-selector → weld-joint-picker
--   2) formSelectorConfig
--      只留 valueField / labelField，去掉 formCode（指向待退役表单）与
--      formFilters（老组件专属；新组件直接从主表 rootModel 取上下文）。
--      ⚠ `formSelectorConfig.valueField` 必须保留 —— 平台的
--        PreviewItem.expandSelectedItemsToRows() 就是读这个键来决定
--        「多选展开成多行」时拿哪个字段去重/赋值，不改平台文件就只能留着。
--   3) 值关联列 valueDisplayField 校正
--      老组件查的是物理表 weld_joint，新组件查的是数据源 weld_pick_candidates，
--      两者字段名不同，不改就会「选完不带值」：
--        weld_joint_id 列： valueDisplayField  id      → weld_joint_id
--        process   列：    valueDisplayField  process → joint_process
--      （weld_no / welding_method 两列同名字段，不用动）
--
-- 顺带清掉新组件不认的老组件配置（不会再生效，留着只会误导）：
--   multiple / cardFields / cardTitleField / displayMode / gridColumns /
--   emptySelectable / selectableField / selectableValues / appearanceScheme /
--   enableValueLink / dialogTitle / dialogWidth
--   —— 新组件的可选性判定全在数据源口径里（is_selectable / lock_reason），
--      不再靠控件白名单（老的 selectableField=process + ["WD"] 正是 §096 空池的坑）。
--
-- 显示标识口径（用户 2026-10-12 定）：未焊接口没有焊口号，卡片上改用焊口编号，
--   规则写在组件内 `weld_no || weld_joint_no`，随组件一起走。
--
-- 备份/回滚：备份表 weld_manager.bak_form_sample_batch_101；回滚见文件末尾。
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_form_sample_batch_101 (
  code              varchar(100),
  form_config       json,
  backup_datetime   timestamp without time zone DEFAULT now()
);

INSERT INTO weld_manager.bak_form_sample_batch_101 (code, form_config)
SELECT code, form_config FROM public.form_meta WHERE code = 'inspection_sample_batch';

\echo '===== 1. 备份完成 ====='
SELECT count(*) AS 备份行数 FROM weld_manager.bak_form_sample_batch_101;

-- ---------- 2. 打补丁 ----------
DO $patch$
DECLARE
  v_sub_idx  int;
  v_pick_idx int;
  v_jid_idx  int;
  v_proc_idx int;
  v_pick     jsonb;
  v_jid      jsonb;
  v_proc     jsonb;
BEGIN
  -- 子表项下标
  SELECT (t.ord - 1) INTO v_sub_idx
  FROM public.form_meta m,
       LATERAL jsonb_array_elements(m.form_config::jsonb -> 'items') WITH ORDINALITY AS t(it, ord)
  WHERE m.code = 'inspection_sample_batch' AND t.it ->> 'type' = 'sub-table';
  IF v_sub_idx IS NULL THEN
    RAISE EXCEPTION '找不到 inspection_sample_batch 的子表项';
  END IF;

  -- 选口列 / 焊口ID列 / 工序列 下标与原文
  SELECT (c.ord - 1), c.col INTO v_pick_idx, v_pick
  FROM public.form_meta m,
       LATERAL jsonb_array_elements(m.form_config::jsonb -> 'items') AS t(it),
       LATERAL jsonb_array_elements(t.it -> 'children') WITH ORDINALITY AS c(col, ord)
  WHERE m.code = 'inspection_sample_batch' AND t.it ->> 'type' = 'sub-table'
    AND c.col ->> 'field' = 'weld_joint_no';
  IF v_pick_idx IS NULL THEN
    RAISE EXCEPTION '找不到子表列 weld_joint_no';
  END IF;

  SELECT (c.ord - 1), c.col INTO v_jid_idx, v_jid
  FROM public.form_meta m,
       LATERAL jsonb_array_elements(m.form_config::jsonb -> 'items') AS t(it),
       LATERAL jsonb_array_elements(t.it -> 'children') WITH ORDINALITY AS c(col, ord)
  WHERE m.code = 'inspection_sample_batch' AND t.it ->> 'type' = 'sub-table'
    AND c.col ->> 'field' = 'weld_joint_id';
  IF v_jid_idx IS NULL THEN
    RAISE EXCEPTION '找不到子表列 weld_joint_id';
  END IF;

  SELECT (c.ord - 1), c.col INTO v_proc_idx, v_proc
  FROM public.form_meta m,
       LATERAL jsonb_array_elements(m.form_config::jsonb -> 'items') AS t(it),
       LATERAL jsonb_array_elements(t.it -> 'children') WITH ORDINALITY AS c(col, ord)
  WHERE m.code = 'inspection_sample_batch' AND t.it ->> 'type' = 'sub-table'
    AND c.col ->> 'field' = 'process';
  IF v_proc_idx IS NULL THEN
    RAISE EXCEPTION '找不到子表列 process';
  END IF;

  -- 2.1 选口列：换组件、清老配置、挂新配置
  v_pick := jsonb_set(
    v_pick,
    '{props}',
    ((v_pick -> 'props')
      - 'multiple' - 'cardFields' - 'cardTitleField' - 'displayMode'
      - 'gridColumns' - 'emptySelectable' - 'selectableField'
      - 'selectableValues' - 'appearanceScheme' - 'enableValueLink'
      - 'dialogTitle' - 'dialogWidth'
      || jsonb_build_object(
           'placeholder', '请选择焊口',
           'expandMultipleToRows', true,
           'weldPickerConfig', jsonb_build_object('valueField', 'weld_joint_no')
         )),
    false
  );
  v_pick := jsonb_set(v_pick, '{type}', '"weld-joint-picker"'::jsonb, true);
  v_pick := jsonb_set(
    v_pick,
    '{formSelectorConfig}',
    jsonb_build_object('valueField', 'weld_joint_no', 'labelField', 'weld_joint_no'),
    true
  );

  -- 2.2 值关联列：候选池字段名与旧物理表不同，逐列校正
  v_jid  := jsonb_set(v_jid,  '{props,valueDisplayField}', '"weld_joint_id"'::jsonb, true);
  v_proc := jsonb_set(v_proc, '{props,valueDisplayField}', '"joint_process"'::jsonb, true);

  UPDATE public.form_meta
     SET form_config = jsonb_set(
           jsonb_set(
             jsonb_set(form_config::jsonb,
                       ARRAY['items', v_sub_idx::text, 'children', v_pick_idx::text], v_pick, false),
                       ARRAY['items', v_sub_idx::text, 'children', v_jid_idx::text],  v_jid,  false),
                       ARRAY['items', v_sub_idx::text, 'children', v_proc_idx::text], v_proc, false)::json,
         sys_update_datetime = now(),
         sys_modifier_id     = 'local'
   WHERE code = 'inspection_sample_batch';

  RAISE NOTICE '§101 已切换：选口列下标 % / 焊口ID列 % / 工序列 %',
               v_pick_idx, v_jid_idx, v_proc_idx;
END
$patch$;

COMMIT;

\echo '===== 2. 切换后的选口列 ====='
SELECT ch.col ->> 'field' AS field,
       ch.col ->> 'type'  AS type,
       ch.col ->> 'label' AS label,
       left((ch.col -> 'props')::text, 400) AS props,
       (ch.col -> 'formSelectorConfig')::text AS fsc
FROM public.form_meta m,
     LATERAL jsonb_array_elements(m.form_config::jsonb -> 'items') AS t(it),
     LATERAL jsonb_array_elements(t.it -> 'children') AS ch(col)
WHERE m.code = 'inspection_sample_batch' AND t.it ->> 'type' = 'sub-table'
  AND ch.col ->> 'field' = 'weld_joint_no';

\echo '===== 3. 自查：值关联列 ====='
SELECT ch.col ->> 'field' AS field,
       ch.col -> 'props' ->> 'enableValueLink'      AS 值关联,
       ch.col -> 'props' ->> 'valueSourceField'     AS 源字段,
       ch.col -> 'props' ->> 'valueDisplayField'    AS 取候选池的哪个字段
FROM public.form_meta m,
     LATERAL jsonb_array_elements(m.form_config::jsonb -> 'items') AS t(it),
     LATERAL jsonb_array_elements(t.it -> 'children') AS ch(col)
WHERE m.code = 'inspection_sample_batch' AND t.it ->> 'type' = 'sub-table'
  AND ch.col -> 'props' ->> 'enableValueLink' = 'true';

\echo '===== 4. 自查：子表里不应再出现旧选择器 ====='
-- ⚠ 这里必须用 position()，不能用 LIKE：LIKE 里 `_` 是单字符通配符，
--    '%weld_joint_pick%' 会把新写的 'weld-joint-picker' 也匹配上（假阳性）。
SELECT position('weld_joint_pick' in form_config::text)  AS 旧表单引用位置,
       position('"form-selector"' in form_config::text)  AS 旧组件位置,
       position('weld-joint-picker' in form_config::text) AS 新组件位置
FROM public.form_meta WHERE code = 'inspection_sample_batch';

\echo '===== 5. 自查：全库还有谁引用旧表单 weld_joint_pick ====='
SELECT id, code, name FROM public.form_meta
WHERE position('weld_joint_pick' in form_config::text) > 0
   OR position('weld_joint_pick' in coalesce(list_config::text, '{}')) > 0;

-- =============================================================================
-- 回滚：
--   UPDATE public.form_meta m
--      SET form_config = b.form_config, sys_update_datetime = now()
--     FROM weld_manager.bak_form_sample_batch_101 b
--    WHERE m.code = b.code AND b.backup_datetime = (
--            SELECT max(backup_datetime) FROM weld_manager.bak_form_sample_batch_101
--          );
-- =============================================================================
