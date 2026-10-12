-- =============================================================================
-- §103  批次单子表默认 1 行（复用 §9 的老修法）
--
-- 背景（2026-10-12）：
--   用户实测：从检测看板点「抽口」跳到焊口抽口池，子表是空的 —— 没有那一行空行，
--   必须手点「添加」才出现一行。这与 §9（2026-10-02，weld_record_entry 子表
--   weld_record_item）踩过的是**同一个坑**，当时的结论原样适用：
--     子表项 form_config->items[*].props 既无 required 也无 minRows
--       → getSubTableInitialRowCount(props) 返回 0
--       → 新增表单初始 formData['inspection_sample_item'] = []
--       → 默认 0 行。
--   核过 subTableHelpers.ts:2-23：
--     getSubTableMinRows(props)         = required ? max(minRows,1) : minRows
--     getSubTableInitialRowCount(props) = autoRowsFromField ? 0 : getSubTableMinRows(props)
--
-- 本次修法（§9 同款，纯配置、零源码）：给子表 props 加 minRows: 1。
--   ✅ 与 §9 的差别：§9 给 weld_record_entry 加的是 required:true。
--      这里**故意用 minRows 而不是 required**：required 会同时挂上「子表必填」校验
--      （PreviewItem.getSubTableRules），而本表子表是「抽出来还没委托」的暂存区，
--      批量确认委托后 §099 会把它整张清空 —— 那时再保存这张单会被必填校验拦住。
--      minRows:1 只负责「初始行数 + 删除下限」，不挂校验。两者对
--      getSubTableMinRows 的效果一致：minRows:1 → 1；required:true → max(0,1)=1。
--
-- 影响面：只改「新增表单」的初始化；既有记录的行来自库内数据
--   （补行分支带 !props.isEdit，见 PreviewItem.ensureSubTableData）。
--   前端无需重建镜像 —— form_config 是渲染时实时读的，浏览器硬刷新（Ctrl+F5）即可。
--
-- 备份/回滚：weld_manager.bak_form_sample_batch_103（改前 form_config 全量）。
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_form_sample_batch_103 (
  code            varchar(100),
  form_config     json,
  backup_datetime timestamp without time zone DEFAULT now()
);

INSERT INTO weld_manager.bak_form_sample_batch_103 (code, form_config)
SELECT code, form_config FROM public.form_meta WHERE code = 'inspection_sample_batch';

\echo '===== 1. 改前：子表项 props ====='
SELECT t.it -> 'props' AS 子表props
FROM public.form_meta m,
     LATERAL jsonb_array_elements(m.form_config::jsonb -> 'items') AS t(it)
WHERE m.code = 'inspection_sample_batch' AND t.it ->> 'type' = 'sub-table';

-- ---------- 2. 打补丁 ----------
DO $patch$
DECLARE
  v_idx int;
BEGIN
  SELECT (t.ord - 1) INTO v_idx
  FROM public.form_meta m,
       LATERAL jsonb_array_elements(m.form_config::jsonb -> 'items') WITH ORDINALITY AS t(it, ord)
  WHERE m.code = 'inspection_sample_batch' AND t.it ->> 'type' = 'sub-table';
  IF v_idx IS NULL THEN
    RAISE EXCEPTION '找不到 inspection_sample_batch 的子表项';
  END IF;

  UPDATE public.form_meta
     SET form_config = jsonb_set(form_config::jsonb,
                                 ARRAY['items', v_idx::text, 'props', 'minRows'],
                                 '1'::jsonb, true)::json,
         sys_update_datetime = now(),
         sys_modifier_id     = 'local'
   WHERE code = 'inspection_sample_batch';

  RAISE NOTICE '§103 子表项下标 %：props.minRows 已置 1', v_idx;
END
$patch$;

COMMIT;

\echo '===== 2. 改后：子表项 props（应有 minRows: 1，且不应有 required） ====='
SELECT t.it -> 'props' AS 子表props
FROM public.form_meta m,
     LATERAL jsonb_array_elements(m.form_config::jsonb -> 'items') AS t(it)
WHERE m.code = 'inspection_sample_batch' AND t.it ->> 'type' = 'sub-table';

\echo '===== 3. 自查：选口列与值关联列未被本次改动波及 ====='
SELECT ch.col ->> 'field' AS field,
       ch.col ->> 'type'  AS type,
       ch.col -> 'props' ->> 'valueDisplayField' AS 取候选池字段
FROM public.form_meta m,
     LATERAL jsonb_array_elements(m.form_config::jsonb -> 'items') AS t(it),
     LATERAL jsonb_array_elements(t.it -> 'children') AS ch(col)
WHERE m.code = 'inspection_sample_batch' AND t.it ->> 'type' = 'sub-table'
  AND ch.col ->> 'field' IN ('weld_joint_no', 'weld_joint_id', 'process')
ORDER BY ch.col ->> 'field';

-- =============================================================================
-- 回滚：
--   UPDATE public.form_meta m
--      SET form_config = b.form_config, sys_update_datetime = now()
--     FROM weld_manager.bak_form_sample_batch_103 b
--    WHERE m.code = b.code AND b.backup_datetime = (
--            SELECT max(backup_datetime) FROM weld_manager.bak_form_sample_batch_103
--          );
-- =============================================================================
