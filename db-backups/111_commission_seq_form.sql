-- =============================================================================
-- §111  委托单流水号维护页（逐个前缀，可改「下次从哪个号开始编」）
--
-- 背景（2026-10-12 用户要求）：
--   用户要能看当前委托单流水号、并能改本次的起始号。例：单元号 7011-06 的委托单
--   现在从 006 开始，想改成从 008 开始往后编。
--
-- 编号机制（现状，来自 fn_generate_commissions，不改）：
--   prefix      = project_code || '-' || inspection_method || split_part(unit_no,'/',2)
--   取号        = UPSERT public.code_sequence(business_type='inspection_commission', prefix, date_key='')
--                 DO UPDATE SET current_seq = current_seq + 1 RETURNING current_seq
--   委托单号    = prefix || '-' || lpad(v_seq, 4, '0')
--   ⇒ **current_seq = 已经用掉的最大号；下一张 = current_seq + 1**。
--     想让下一张从 0008 开始 → 把 current_seq 改成 7（页面上字段名写清了这一点）。
--   本脚本**不动函数**，只给这张表做一个能改的维护页，避免改口径带来的跳号风险。
--
-- 平台事实（本次查清，后续可复用）：
--   * 业务应用菜单在 public.core_menu（application_id = WeldManager 那行），
--     表单列表页 URL = /form-render/<form code>，component = online-dev/form-render/index。
--   * 业务菜单**不需要** core_role_menu 授权（那两位业务菜单的映射行是 0 行，照样可见）。
--   * 数字输入组件在表单设计器里叫 'input-number'（→ el-input-number）；
--     用 input 存 int4 列会因参数类型不匹配报错，必须用 input-number。
--
-- 本脚本做两件事（纯配置，Ctrl+F5 生效，不重建镜像）：
--   1) 新建表单 form_meta.code='commission_seq'（委托单流水号），主表 public.code_sequence；
--      列表显示 单号前缀 / 当前最大号 / 业务类型 / 日期键；只允许改 current_seq。
--   2) 在 WeldManager 应用的「工艺焊接管理」目录下加菜单项「委托单流水号」→ /form-render/commission_seq
--
-- 备份/回滚：bak_form_meta_111 / bak_menu_111；回滚见文件末尾。
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_form_meta_111 (
  code          varchar(100),
  form_config   json,
  list_config   json,
  backup_datetime timestamp without time zone DEFAULT now()
);
INSERT INTO weld_manager.bak_form_meta_111 (code, form_config, list_config)
SELECT code, form_config, list_config FROM public.form_meta
WHERE code = 'commission_seq'
  AND NOT EXISTS (SELECT 1 FROM weld_manager.bak_form_meta_111);

CREATE TABLE IF NOT EXISTS weld_manager.bak_menu_111 AS
SELECT * FROM public.core_menu WHERE false;
INSERT INTO weld_manager.bak_menu_111
SELECT * FROM public.core_menu WHERE id = 'mn_commission_seq111'
  AND NOT EXISTS (SELECT 1 FROM weld_manager.bak_menu_111);

\echo '===== 1. 改前：code_sequence 现状（current_seq = 已用掉的最大号） ====='
SELECT prefix, current_seq AS 已用到, current_seq + 1 AS 下一张将编, business_type, date_key
FROM public.code_sequence WHERE NOT is_deleted ORDER BY business_type, prefix;

\echo '===== 2. 改前：应用菜单里有没有同名项 ====='
SELECT id, name, path FROM public.core_menu
WHERE is_deleted = false AND application_id = 'EBajY5BkFSbO4bmNMgEIm'
  AND (path ILIKE '%commission_seq%' OR name ILIKE '%流水号%');

-- ---------- 3. 建表单 ----------
DO $patch$
DECLARE
  v_form_config jsonb;
  v_list_config jsonb;
  v_col_tpl     jsonb;
  v_app_id      varchar(21);
  v_cnt         int;
BEGIN
  SELECT application_id INTO v_app_id FROM public.form_meta WHERE code = 'app_config';
  IF v_app_id IS NULL THEN
    RAISE EXCEPTION '§111 找不到 app_config，取不到 application_id';
  END IF;

  v_form_config := jsonb_build_object(
    'size', 'default',
    'labelWidth', '120px',
    'labelPosition', 'top',
    'items', jsonb_build_array(
      jsonb_build_object('id','a1110000000000000000000000000001','type','input','field','id',
        'label','主键ID','regList',jsonb_build_array(),'isSystemField',true,
        'props',jsonb_build_object('width','100%','disabled',true,'required',false,'maxlength',21,
                                   'placeholder','系统自动生成','showWordLimit',true)),
      jsonb_build_object('id','a1110000000000000000000000000002','type','input','field','business_type',
        'label','业务类型','regList',jsonb_build_array(),
        'props',jsonb_build_object('width','100%','disabled',true,'required',false,'maxlength',100,
                                   'placeholder','inspection_commission = 委托单编号，不用改','showWordLimit',true)),
      jsonb_build_object('id','a1110000000000000000000000000003','type','input','field','prefix',
        'label','单号前缀','regList',jsonb_build_array(),
        'props',jsonb_build_object('width','100%','disabled',true,'required',false,'maxlength',50,
                                   'placeholder','由委托生成自动创建，别手改（改了会另开一套号）','showWordLimit',true)),
      jsonb_build_object('id','a1110000000000000000000000000004','type','input','field','date_key',
        'label','日期键','regList',jsonb_build_array(),
        'props',jsonb_build_object('width','100%','disabled',true,'required',false,'maxlength',20,
                                   'showWordLimit',true)),
      jsonb_build_object('id','a1110000000000000000000000000005','type','input-number','field','current_seq',
        'label','已用掉的最大流水号（下一张 = 本值 + 1）','regList',jsonb_build_array(),
        'props',jsonb_build_object('width','100%','required',true,'min',0,'precision',0,'step',1,
                                   'placeholder','例：想让下一张从 0008 开始 → 这里填 7'))
    )
  );

  -- 列表配置：直接拿 app_config 的当模板（字段键最全），只换列、去掉默认筛选、关掉增删
  SELECT list_config::jsonb INTO v_list_config FROM public.form_meta WHERE code = 'app_config';
  IF v_list_config IS NULL THEN
    RAISE EXCEPTION '§111 找不到 app_config 的 list_config 作模板';
  END IF;

  v_col_tpl := v_list_config -> 'columns' -> 0;  -- 单个列的完整键集合

  v_list_config := jsonb_set(v_list_config, '{columns}', jsonb_build_array(
      jsonb_set(jsonb_set(jsonb_set(v_col_tpl, '{field}', '"prefix"'), '{label}', '"单号前缀"'),
                '{width}', '"200"'),
      jsonb_set(jsonb_set(jsonb_set(jsonb_set(v_col_tpl, '{field}', '"current_seq"'), '{label}', '"已用掉的最大号"'),
                '{width}', '"160"'), '{dbType}', '"int4"'),
      jsonb_set(jsonb_set(jsonb_set(v_col_tpl, '{field}', '"business_type"'), '{label}', '"业务类型"'),
                '{width}', '"200"'),
      jsonb_set(jsonb_set(jsonb_set(v_col_tpl, '{field}', '"date_key"'), '{label}', '"日期键"'),
                '{width}', '"120"')
    ), true);

  v_list_config := jsonb_set(v_list_config, '{table,defaultFilters}', '[]'::jsonb, true);
  v_list_config := jsonb_set(v_list_config, '{table,showSelection}', 'false'::jsonb, true);
  v_list_config := jsonb_set(v_list_config, '{buttons,showAdd}', 'false'::jsonb, true);
  v_list_config := jsonb_set(v_list_config, '{buttons,showDelete}', 'false'::jsonb, true);
  v_list_config := jsonb_set(v_list_config, '{buttons,showBatchDelete}', 'false'::jsonb, true);
  v_list_config := jsonb_set(v_list_config, '{buttons,showExport}', 'false'::jsonb, true);
  v_list_config := jsonb_set(v_list_config, '{buttons,showImport}', 'false'::jsonb, true);
  v_list_config := jsonb_set(v_list_config, '{queryFields}', '[]'::jsonb, true);

  IF EXISTS (SELECT 1 FROM public.form_meta WHERE code = 'commission_seq') THEN
    UPDATE public.form_meta
       SET name = '委托单流水号', description = '维护委托单编号流水号：current_seq = 已用掉的最大号，下一张 = 本值 + 1。改大即跳号，改小会重号（有唯一约束挡着）。',
           form_config = v_form_config::json, list_config = v_list_config::json,
           status = 'published', is_deleted = false,
           sys_update_datetime = now(), sys_modifier_id = 'local'
     WHERE code = 'commission_seq';
    RAISE NOTICE '§111 表单 commission_seq 已更新';
  ELSE
    INSERT INTO public.form_meta
      (id, application_id, name, code, form_type, description, status, version, db_config,
       main_table, main_table_schema, main_table_database,
       show_in_mobile, globally_visible, form_config, list_config, sort, is_deleted,
       sys_create_datetime, sys_update_datetime, sys_creator_id)
    VALUES
      ('fm_commission_seq110', v_app_id, '委托单流水号', 'commission_seq', 'normal',
       '维护委托单编号流水号：current_seq = 已用掉的最大号，下一张 = 本值 + 1。改大即跳号，改小会重号（有唯一约束挡着）。',
       'published', 1, 'default',
       'code_sequence', 'public', 'zq_platform',
       false, false, v_form_config::json, v_list_config::json, 90, false,
       now(), now(), 'local');
    RAISE NOTICE '§111 表单 commission_seq 已新建';
  END IF;
END
$patch$;

-- ---------- 4. 挂应用菜单 ----------
DO $patch$
DECLARE v_parent varchar(21); v_cnt int;
BEGIN
  -- 与「检测委托单」同级：工艺焊接管理目录
  SELECT parent_id INTO v_parent FROM public.core_menu
   WHERE id = '_i_T8pxx-pBKekrqQnWqM';   -- 检测委托单菜单
  IF v_parent IS NULL THEN
    RAISE EXCEPTION '§111 找不到「检测委托单」菜单，取不到父目录';
  END IF;

  UPDATE public.core_menu
     SET name = '委托单流水号', title = '委托单流水号',
         path = '/form-render/commission_seq', component = 'online-dev/form-render/index',
         type = 'online_form', parent_id = v_parent, application_id = 'EBajY5BkFSbO4bmNMgEIm',
         "order" = 5, "hideInMenu" = false, is_deleted = false,
         sys_update_datetime = now(), sys_modifier_id = 'local'
   WHERE id = 'mn_commission_seq111';
  GET DIAGNOSTICS v_cnt = ROW_COUNT;

  IF v_cnt = 0 THEN
    INSERT INTO public.core_menu
      (id, application_id, parent_id, name, title, type, path, component,
       "order", "hideInMenu", is_deleted,
       sys_create_datetime, sys_update_datetime, sys_creator_id)
    VALUES
      ('mn_commission_seq111', 'EBajY5BkFSbO4bmNMgEIm', v_parent, '委托单流水号', '委托单流水号',
       'online_form', '/form-render/commission_seq', 'online-dev/form-render/index',
       5, false, false, now(), now(), 'local');
    RAISE NOTICE '§111 菜单项「委托单流水号」已新建（父目录 = 工艺焊接管理）';
  ELSE
    RAISE NOTICE '§111 菜单项「委托单流水号」已更新';
  END IF;
END
$patch$;

COMMIT;

\echo '===== 3. 改后：表单已就位（主表/字段/列表列） ====='
SELECT code, name, form_type, status, main_table, main_table_schema, application_id
FROM public.form_meta WHERE code = 'commission_seq';
SELECT t.it->>'field' AS 字段, t.it->>'type' AS 组件, t.it->>'label' AS 标题,
       t.it->'props'->>'disabled' AS 禁用, t.it->'props'->>'required' AS 必填
FROM public.form_meta m, LATERAL jsonb_array_elements(m.form_config::jsonb->'items') AS t(it)
WHERE m.code = 'commission_seq';
SELECT c->>'field' AS 列表列, c->>'label' AS 标题, c->>'width' AS 宽
FROM public.form_meta m, LATERAL jsonb_array_elements(m.list_config::jsonb->'columns') AS c
WHERE m.code = 'commission_seq';
SELECT (list_config::jsonb->'buttons'->>'showAdd') AS 可新增,
       (list_config::jsonb->'buttons'->>'showEdit') AS 可修改,
       (list_config::jsonb->'buttons'->>'showDelete') AS 可删除,
       (list_config::jsonb->'table'->>'showSelection') AS 多选列
FROM public.form_meta WHERE code = 'commission_seq';

\echo '===== 4. 改后：应用菜单（委托单流水号应和检测委托单同级同目录） ====='
SELECT id, parent_id, name, type, path, component, "order" AS ord
FROM public.core_menu
WHERE is_deleted = false AND application_id = 'EBajY5BkFSbO4bmNMgEIm'
  AND (path ILIKE '%form-render%' OR path ILIKE '%page-render%')
ORDER BY parent_id NULLS FIRST, "order", name;

-- =============================================================================
-- 回滚：
--   -- 菜单：
--   DELETE FROM public.core_menu WHERE id = 'mn_commission_seq111';
--   -- 表单（本次是新建的，整行删）：
--   DELETE FROM public.form_meta WHERE code = 'commission_seq';
--   （若之前已存在，用 weld_manager.bak_form_meta_111 里的 form_config/list_config 还原）
-- =============================================================================
