-- =============================================================================
-- §107  「应用配置」的「配置值」改成下拉选择（累计 / 本批次）
--
-- 背景（2026-10-12 用户要求）：
--   口径 `welder_coverage_scope` 原来要在「配置值」里手打 batch/cumulative，容易打错。
--   用户要求改成下拉。
--
-- 约束（必须一起处理，否则会打坏另外两行）：
--   `config_value` 是 app_config 这张表单的**共用字段** ——
--   project_code（ASD-HHKS）、commission_group_fields（welding_method）也写在这一列。
--   所以下拉**不能做成封闭枚举**：同时打开 filterable + allowCreate，
--   非选项文本仍可照常输入/保存（实测渲染链路：PreviewItem 的 select 分支
--   把 item.props 透传给 ElSelect，filterable 取 item.props.filterable，
--   allowCreate 走 v-bind=item.props；选项格式 {label, value}）。
--
-- 影响面：只改 public.form_meta 中 code='app_config' 的 form_config 里
--   field='config_value' 那一个 item；不动表结构、不动任何前端代码。
--   form_config 是渲染时实时读的 —— 页面上 Ctrl+F5 刷新即生效，无需重建镜像。
--
-- 备份/回滚：weld_manager.bak_form_meta_107（改前 form_config 全量）；回滚见文件末尾。
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_form_meta_107 (
  code            varchar(100),
  form_config     json,
  backup_datetime timestamp without time zone DEFAULT now()
);

INSERT INTO weld_manager.bak_form_meta_107 (code, form_config)
SELECT code, form_config FROM public.form_meta WHERE code = 'app_config';

\echo '===== 1. 改前：config_value 这个 item ====='
SELECT jsonb_pretty(t.it)
FROM public.form_meta m,
     LATERAL jsonb_array_elements(m.form_config::jsonb -> 'items') AS t(it)
WHERE m.code = 'app_config' AND t.it ->> 'field' = 'config_value';

-- ---------- 2. 打补丁 ----------
DO $patch$
DECLARE
  v_idx int;
  v_props jsonb;
BEGIN
  SELECT (t.ord - 1) INTO v_idx
  FROM public.form_meta m,
       LATERAL jsonb_array_elements(m.form_config::jsonb -> 'items') WITH ORDINALITY AS t(it, ord)
  WHERE m.code = 'app_config' AND t.it ->> 'field' = 'config_value';

  IF v_idx IS NULL THEN
    RAISE EXCEPTION '找不到 app_config 的 config_value 字段';
  END IF;

  v_props := jsonb_build_object(
    'width', '100%',
    'required', false,
    'filterable', true,
    'allowCreate', true,
    'clearable', true,
    'placeholder', '累计=不看批次；本批次=必须本张批次单里抽到（其它配置项可直接输入文本）',
    'options', jsonb_build_array(
      jsonb_build_object('label', '累计（不看批次）', 'value', 'cumulative'),
      jsonb_build_object('label', '本批次（必须本次抽到）', 'value', 'batch')
    )
  );

  UPDATE public.form_meta
     SET form_config = jsonb_set(
                          jsonb_set(form_config::jsonb,
                                    ARRAY['items', v_idx::text, 'type'],
                                    '"select"'::jsonb, true),
                          ARRAY['items', v_idx::text, 'props'],
                          v_props, true)::json,
         sys_update_datetime = now(),
         sys_modifier_id     = 'local'
   WHERE code = 'app_config';

  RAISE NOTICE '§107 config_value 下标 %：已改为 select（可搜索 + 允许自定义输入）', v_idx;
END
$patch$;

COMMIT;

\echo '===== 2. 改后：config_value 这个 item（应为 select + options + allowCreate） ====='
SELECT jsonb_pretty(t.it)
FROM public.form_meta m,
     LATERAL jsonb_array_elements(m.form_config::jsonb -> 'items') AS t(it)
WHERE m.code = 'app_config' AND t.it ->> 'field' = 'config_value';

\echo '===== 3. 自查：同表单其它字段未被波及 ====='
SELECT string_agg(t.it ->> 'field' || ':' || (t.it ->> 'type'), '  ' ORDER BY t.ord) AS 字段与类型
FROM public.form_meta m,
     LATERAL jsonb_array_elements(m.form_config::jsonb -> 'items') WITH ORDINALITY AS t(it, ord)
WHERE m.code = 'app_config';

\echo '===== 4. 现存 weld 组配置值（下拉里能对上的是 cumulative） ====='
SELECT config_key, config_value FROM public.core_system_config
WHERE config_group = 'weld' AND NOT is_deleted ORDER BY sort, config_key;

-- =============================================================================
-- 回滚（把 config_value 还原成 textarea）：
--   UPDATE public.form_meta m
--      SET form_config = b.form_config, sys_update_datetime = now()
--     FROM weld_manager.bak_form_meta_107 b
--    WHERE m.code = b.code AND m.code = 'app_config'
--      AND b.backup_datetime = (SELECT max(backup_datetime) FROM weld_manager.bak_form_meta_107);
-- =============================================================================
