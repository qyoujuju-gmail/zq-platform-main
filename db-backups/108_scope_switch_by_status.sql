-- =============================================================================
-- §108  焊工覆盖口径改成「配置行的启用开关」（撤回 §107 的下拉方案）
--
-- 背景（2026-10-12 用户实测 + 拍板）：
--   §107 把「配置值」改成 select 后，页面上并没有变成下拉（原因未定位；平台对
--   select 的选项解析走 effectiveOptions，未必认 props.options，这条路不再深挖）。
--   用户给的更稳口径：**用配置行自己的「启用」开关当布尔值** ——
--     启用   = 本批次口径：必须在本张批次单里抽到才算覆盖
--     停用   = 累计口径（默认）：一个焊工号曾经被抽检过就算覆盖
--   理由：switch 类型在这张表单里是**实测可用**的（用户刚改过同表单的「敏感」），
--   不依赖 select 的选项解析，也不用手打任何文本。
--
-- 本脚本做三件事：
--   1) 撤回 §107：app_config 的 config_value 从 select 还原为 textarea（从 bak_form_meta_107 取）
--   2) 配置行改成开关语义：config_key = welder_coverage_by_batch、config_value 清空、
--      status = false（默认不启用 = 累计口径）、is_secret = false、description 写清口径
--   3) 数据源 weld_app_config 改口径：**不再按 status 过滤**（否则"停用"的行根本读不到，
--      分不清"停用"和"没配"），并多返回 status 供前端判断
--
-- 备份/回滚：bak_form_meta_107（表单，已有）/ bak_sys_config_108 / bak_ds_app_config_108。
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_sys_config_108 AS
SELECT * FROM public.core_system_config WHERE false;
INSERT INTO weld_manager.bak_sys_config_108
SELECT * FROM public.core_system_config WHERE config_group = 'weld';

CREATE TABLE IF NOT EXISTS weld_manager.bak_ds_app_config_108 AS
SELECT * FROM public.core_data_source WHERE false;
INSERT INTO weld_manager.bak_ds_app_config_108
SELECT * FROM public.core_data_source WHERE code = 'weld_app_config';

\echo '===== 1. 改前：weld 组配置行 + app_config 的 config_value 类型 ====='
SELECT config_key, config_value, status, is_secret FROM public.core_system_config
WHERE config_group = 'weld' AND NOT is_deleted ORDER BY sort, config_key;
SELECT (t.it ->> 'type') AS config_value_字段类型
FROM public.form_meta m, LATERAL jsonb_array_elements(m.form_config::jsonb -> 'items') t(it)
WHERE m.code = 'app_config' AND t.it ->> 'field' = 'config_value';

-- ---------- 2. 撤回 §107：config_value 还原为 textarea ----------
DO $patch$
DECLARE v_cnt int;
BEGIN
  UPDATE public.form_meta m
     SET form_config = b.form_config,
         sys_update_datetime = now(),
         sys_modifier_id = 'local'
    FROM weld_manager.bak_form_meta_107 b
   WHERE m.code = 'app_config'
     AND b.backup_datetime = (SELECT max(backup_datetime) FROM weld_manager.bak_form_meta_107);
  GET DIAGNOSTICS v_cnt = ROW_COUNT;
  IF v_cnt = 0 THEN
    RAISE EXCEPTION '§108 撤回失败：bak_form_meta_107 里没有可用备份';
  END IF;
  RAISE NOTICE '§108 app_config 表单已从 bak_form_meta_107 还原（config_value 回到 textarea）';
END
$patch$;

-- ---------- 3. 配置行改成「启用开关」语义 ----------
DO $patch$
DECLARE
  v_desc text;
BEGIN
  v_desc := '焊工覆盖口径开关：启用=本批次（必须在本张批次单里抽到才算覆盖）／停用=累计（默认，一个焊工号曾经被抽检过即算覆盖）';

  IF EXISTS (SELECT 1 FROM public.core_system_config
              WHERE config_group = 'weld' AND config_key = 'welder_coverage_by_batch') THEN
    UPDATE public.core_system_config
       SET description = v_desc, config_value = '', is_secret = false,
           is_deleted = false, sys_update_datetime = now(), sys_modifier_id = 'local'
     WHERE config_group = 'weld' AND config_key = 'welder_coverage_by_batch';
    RAISE NOTICE '§108 welder_coverage_by_batch 已存在：只刷说明/清空配置值，**不覆盖用户已设的启用状态**';
  ELSIF EXISTS (SELECT 1 FROM public.core_system_config
                 WHERE config_group = 'weld' AND config_key = 'welder_coverage_scope') THEN
    UPDATE public.core_system_config
       SET config_key = 'welder_coverage_by_batch',
           config_value = '',
           status = false,          -- 默认不启用 = 累计口径
           is_secret = false,       -- 敏感与口径无关，顺手关掉（避免被脱敏冲掉真值）
           description = v_desc,
           sys_update_datetime = now(),
           sys_modifier_id = 'local'
     WHERE config_group = 'weld' AND config_key = 'welder_coverage_scope';
    RAISE NOTICE '§108 welder_coverage_scope → welder_coverage_by_batch（默认停用=累计）';
  ELSE
    INSERT INTO public.core_system_config
      (id, config_group, config_key, config_value, description,
       is_secret, status, sort, is_deleted,
       sys_create_datetime, sys_update_datetime, sys_creator_id)
    VALUES
      ('cfg_weldcovbatch1080', 'weld', 'welder_coverage_by_batch', '',
       v_desc, false, false, 10, false, now(), now(), 'local');
    RAISE NOTICE '§108 welder_coverage_by_batch 已新建（默认停用=累计）';
  END IF;
END
$patch$;

-- ---------- 4. 数据源：不再按 status 过滤，多返回 status ----------
DO $patch$
BEGIN
  UPDATE public.core_data_source
     SET name = '抽口应用配置',
         description = '专用选口页：读应用配置（core_system_config 的 weld 组，**不过滤 status**，含停用行）。选口弹窗用 welder_coverage_by_batch 的 status 判断口径。',
         sql_content = $sql$
SELECT config_key,
       config_value,
       status,
       description
FROM public.core_system_config
WHERE config_group = 'weld'
  AND is_deleted = false
ORDER BY sort, config_key
$sql$,
         params = '[]'::json,
         status = true,
         is_deleted = false,
         sys_update_datetime = now(),
         sys_modifier_id = 'local'
   WHERE code = 'weld_app_config';

  IF NOT FOUND THEN
    RAISE EXCEPTION '§108 找不到数据源 weld_app_config';
  END IF;
  RAISE NOTICE '§108 数据源 weld_app_config 已更新（不过滤 status）';
END
$patch$;

COMMIT;

\echo '===== 2. 改后：配置行（应有 welder_coverage_by_batch，status=f 默认累计） ====='
SELECT config_key, config_value, status AS 启用, is_secret AS 敏感
FROM public.core_system_config WHERE config_group = 'weld' AND NOT is_deleted
ORDER BY sort, config_key;

\echo '===== 3. 改后：app_config 的 config_value 类型（应回到 textarea） ====='
SELECT (t.it ->> 'type') AS config_value_字段类型,
       (t.it -> 'props' ->> 'rows') AS rows属性
FROM public.form_meta m, LATERAL jsonb_array_elements(m.form_config::jsonb -> 'items') t(it)
WHERE m.code = 'app_config' AND t.it ->> 'field' = 'config_value';

\echo '===== 4. 模拟前端读到的内容（选口弹窗拿到的就是这几行） ====='
SELECT config_key, config_value, status FROM public.core_system_config
WHERE config_group = 'weld' AND NOT is_deleted ORDER BY sort, config_key;

-- =============================================================================
-- 回滚：
--   -- 配置行（删掉本次新建/改名的行；若 #3 分支改的名，键名回退）：
--   UPDATE public.core_system_config SET config_key='welder_coverage_scope', status=true
--    WHERE config_group='weld' AND config_key='welder_coverage_by_batch';
--   -- 数据源：
--   UPDATE public.core_data_source SET sql_content = (SELECT sql_content FROM
--     weld_manager.bak_ds_app_config_108 ORDER BY sys_create_datetime DESC LIMIT 1)
--    WHERE code='weld_app_config';
-- =============================================================================
