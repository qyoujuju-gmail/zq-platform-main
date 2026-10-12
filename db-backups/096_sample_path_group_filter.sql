-- =============================================================================
-- §096  P3-A：抽口选口池支持【路径组相等】（PA/UT/TOFD→RT、MT→PT）
--
-- 背景（用户 2026-10-12 实测后指示）：
--   * P1（§095）已生效：确认委托时 inspection_mark 已回写成功
--   * 抽口选口页 RT 批次正常，PA 批次选不了口 —— 空池根因：
--     选择器第 4 条过滤走 inspection_method【精确相等】，而 PA 批次的
--     inspection_method='PA' 在焊口上不存在（字典只有 RT/PT/MT/TOFD，
--     PA 来自异常途径）→ 该管线 RT/BW(33) 的口一条也匹配不上。
--   * 判定“已委托”只看 inspection_mark 列（§095），批次号列不参与认口；
--     抽口后批次为空的焊口参与抽口会写相同 batch_no，所以批次号找不了口，
--     认口一律走 weld_joint_id 外键（§095 已是这个路径）。
--
-- 本脚本做了什么（纯配置 + 库对象，前端代码·镜像都不动）：
--   ① 视图 v_weld_joint_pick 加 path_group 列（焊口路径组）
--   ② 批次单 inspection_sample_batch 加只读字段 path_group（隐藏展示）
--   ③ beforeLoad 钩子末尾按检测方式派生 path_group（与 §095 注释里的
--      分组口径一致：PA/UT/TOFD→RT、MT→PT、其余原值）——对象级 jsonb_set
--      直接换 script 字段值，不做整串文本匹配（存的是真实换行，串匹配天坑，
--      已踩过一回）
--   ④ 选口控件的第 4 条过滤 sourceField/targetField 由 inspection_method
--      换成 path_group。该 formSelectorConfig 在 form_config 文本中【全库仅 1 处】
--      （§087 时代有两份，后因 jsonb 同值子树去重归一），改这一处即通吃全部入口。
--
-- 已知限制（本脚本接受，后续不在这轮做）：
--   * 钩子只在 beforeLoad 跑一次；若用户在页面上【手动改检测方式】，
--     path_group 不会联动重算。正常路径（从抽检台点新增，带 method_group）
--     无此问题。
--   * P3-B（分层展示：未抽过优先 + 已委托灰掉）要动前端，另行出方案。
--
-- 备份：
--   weld_manager.bak_view_weld_joint_pick_096   （视图定义，pg_views.definition）
--   weld_manager.bak_form_sample_batch_096      （批次单 form_config）
-- 回滚：
--   DROP VIEW weld_manager.v_weld_joint_pick;
--   <执行 bak_view_weld_joint_pick_096 里的 create_sql>
--   UPDATE public.form_meta SET form_config=(SELECT form_config
--     FROM weld_manager.bak_form_sample_batch_096) WHERE code='inspection_sample_batch';
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_view_weld_joint_pick_096 AS
SELECT 'CREATE OR REPLACE VIEW weld_manager.v_weld_joint_pick AS ' || definition AS create_sql,
       now() AS backed_up_at
FROM pg_views WHERE schemaname='weld_manager' AND viewname='v_weld_joint_pick';

CREATE TABLE IF NOT EXISTS weld_manager.bak_form_sample_batch_096 AS
SELECT code, form_config, now() AS backed_up_at
FROM public.form_meta WHERE code='inspection_sample_batch';

\echo '===== 1. 备份完成 ====='
SELECT 'view' AS 对象, count(*) FROM weld_manager.bak_view_weld_joint_pick_096
UNION ALL SELECT 'form', count(*) FROM weld_manager.bak_form_sample_batch_096;

-- ---------- 2. 视图加 path_group 列 ----------
CREATE OR REPLACE VIEW "weld_manager"."v_weld_joint_pick" AS
SELECT wj.*,
       b.inspection_batch_rt,
       b.inspection_batch_pt,
       CASE WHEN wj.inspection_method IN ('PA','UT','TOFD') THEN b.inspection_batch_rt
            WHEN wj.inspection_method = 'MT'                 THEN b.inspection_batch_pt
            ELSE b.inspection_batch_rt
       END AS current_path_batch,
       CASE WHEN wj.inspection_method IN ('PA','UT','TOFD') THEN 'RT'
            WHEN wj.inspection_method = 'MT'                 THEN 'PT'
            ELSE wj.inspection_method
       END AS path_group
FROM weld_manager.weld_joint wj
LEFT JOIN LATERAL (
  SELECT max(i.inspection_batch_rt) AS inspection_batch_rt,
         max(i.inspection_batch_pt) AS inspection_batch_pt
  FROM weld_manager.weld_record_item i
  WHERE i.weld_joint_id = wj.id          -- 同口多行聚合，天然一行一道口
) b ON true;

COMMENT ON COLUMN "weld_manager"."v_weld_joint_pick"."path_group"
  IS '焊口路径组（PA/UT/TOFD→RT；MT→PT；其余原值）。抽口选口过滤用这一列取代 inspection_method 精确相等';

-- ---------- 3. 批次单：钩子派生 + 加字段 + 换第 4 条过滤 ----------
DO $patch$
DECLARE
  v_jb          jsonb;
  v_txt         text;
  v_old_script  text;
  v_new_script  text;
  v_re          text;
  v_cnt         int;
BEGIN
  SELECT form_config INTO v_jb FROM public.form_meta
   WHERE code='inspection_sample_batch';
  IF v_jb IS NULL THEN RAISE EXCEPTION '§096 找不到批次单 form_config'; END IF;

  -- ③ beforeLoad 脚本：对象级替换 script，末尾追加 path_group 派生
  v_old_script := $sc$if ($query) {
  if ($query.unit_no) $setValue('unit_no', $query.unit_no);
  if ($query.line_no) $setValue('line_no', $query.line_no);
  if ($query.inspection_ratio) $setValue('inspection_ratio', Number($query.inspection_ratio));
  if ($query.welding_type) $setValue('welding_type', $query.welding_type);
  if ($query.method_group) $setValue('inspection_method', $query.method_group);
}
var d = new Date(), p = function (n) { return String(n).padStart(2, '0'); };
$setValue('batch_no', 'SP-' + d.getFullYear() + p(d.getMonth() + 1) + p(d.getDate()));
$setValue('sample_date', d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()));$sc$;

  v_new_script := $sc$if ($query) {
  if ($query.unit_no) $setValue('unit_no', $query.unit_no);
  if ($query.line_no) $setValue('line_no', $query.line_no);
  if ($query.inspection_ratio) $setValue('inspection_ratio', Number($query.inspection_ratio));
  if ($query.welding_type) $setValue('welding_type', $query.welding_type);
  if ($query.method_group) $setValue('inspection_method', $query.method_group);
}
var _pm = $getValue('inspection_method') || '';
var _pg = (_pm === 'MT') ? 'PT' : ((_pm === 'PA' || _pm === 'UT' || _pm === 'TOFD') ? 'RT' : _pm);
if (_pg) $setValue('path_group', _pg);
var d = new Date(), p = function (n) { return String(n).padStart(2, '0'); };
$setValue('batch_no', 'SP-' + d.getFullYear() + p(d.getMonth() + 1) + p(d.getDate()));
$setValue('sample_date', d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()));$sc$;

  IF (v_jb #>> '{lifecycleHooks,0,actionConfig,script}') IS DISTINCT FROM v_old_script THEN
    RAISE EXCEPTION '§096 钩子原文不一致，先看现值再改（备份未破坏，事务已回滚）';
  END IF;
  v_jb := jsonb_set(v_jb, '{lifecycleHooks,0,actionConfig,script}', to_jsonb(v_new_script));

  -- ④ 第 4 条过滤 sourceField/targetField：inspection_method → path_group
  --    §087 时代该 formSelectorConfig 有两份副本；但 form_config 早已是 jsonb 列，
  --    同值子树被 jsonb 去重，当前【全库仅 1 处】（三角度计数已实证收敛于 1）。
  v_re := $r$("sourceField"\s*:\s*)"inspection_method"(\s*,\s*"targetField"\s*:\s*)"inspection_method"$r$;
  SELECT count(*) INTO v_cnt FROM regexp_matches(v_jb::text, v_re, 'g');
  IF v_cnt <> 1 THEN
    RAISE EXCEPTION '§096 过滤对匹配到 % 处，预期正好 1', v_cnt;
  END IF;
  v_jb := regexp_replace(v_jb::text, v_re, '\1"path_group"\2"path_group"', 'g')::jsonb;
  SELECT count(*) INTO v_cnt FROM regexp_matches(v_jb::text, v_re, 'g');
  IF v_cnt <> 0 THEN
    RAISE EXCEPTION '§096 过滤替换后仍有 % 处残留', v_cnt;
  END IF;

  -- ② 加只读字段 path_group（拖到 items 尾部；已存在则跳过）
  --    含性判断不能用 @> 对象：数组 @> {对象} 要求【元素完全相等】，全键对象
  --    不等于单键 {field:path_group}，会误报。改用 EXISTS + jsonb_array_elements。
  IF NOT EXISTS (SELECT 1 FROM jsonb_array_elements(v_jb -> 'items') e WHERE e ->> 'field' = 'path_group') THEN
    v_jb := jsonb_set(v_jb, '{items}',
      (v_jb -> 'items') || '{"id":"pathgroupf0000001","type":"input","field":"path_group","label":"路径组(RT/PT)","props":{"width":"100%","disabled":true,"placeholder":"由检测方式自动派生"}}'::jsonb);
  END IF;
  IF NOT EXISTS (SELECT 1 FROM jsonb_array_elements(v_jb -> 'items') e WHERE e ->> 'field' = 'path_group') THEN
    RAISE EXCEPTION '§096 path_group 字段没加进 items';
  END IF;

  EXECUTE format('UPDATE public.form_meta
                  SET form_config = %s::json, sys_update_datetime = now()
                  WHERE code = %L',
                 quote_literal(v_jb::text), 'inspection_sample_batch');
  RAISE NOTICE '§096 已更新批次单：钩子派生 path_group + 新增只读字段 + 第4条过滤改 path_group';
END
$patch$;

COMMIT;

-- ---------- 4. 核验 ----------
\echo '===== A. 视图 path_group 分布 ====='
SELECT inspection_method, count(*) AS 口数, count(path_group) AS path_group_非空
FROM weld_manager.v_weld_joint_pick GROUP BY 1 ORDER BY 1;

\echo '===== B. 两份副本第4条过滤（应都指向 path_group）====='
SELECT v ->> 'formCode' AS form_code, v -> 'formFilters' -> 3 -> 'sourceField' AS filter4_source,
       v -> 'formFilters' -> 3 -> 'targetField' AS filter4_target
FROM public.form_meta f, LATERAL jsonb_path_query(f.form_config::jsonb, '$.**.formSelectorConfig') v
WHERE f.code='inspection_sample_batch';

\echo '===== C. 钩子脚本含 path_group 派生 ====='
SELECT (lh -> 'actionConfig' ->> 'script') LIKE '%path_group%' AS 钩子已派生
FROM public.form_meta f, jsonb_array_elements(f.form_config::jsonb -> 'lifecycleHooks') lh
WHERE f.code='inspection_sample_batch' AND lh ->> 'event' = 'beforeLoad';

\echo '===== D. 批次单 items 含 path_group ====='
SELECT string_agg(j ->> 'field', ', ') AS 字段清单
FROM public.form_meta f, jsonb_array_elements(f.form_config::jsonb -> 'items') j
WHERE f.code='inspection_sample_batch';

\echo '===== E. 模拟选口池：7011/10 管线 PA 批次应能选到 RT 组口 ====='
SELECT 'RT组(PA/UT/TOFD批次可见)' AS 场景, welding_type, count(*) AS 可选口数
FROM weld_manager.v_weld_joint_pick
WHERE unit_no='7011/10' AND line_no='7011-4"-P-10102-B31AB1-S4'
  AND path_group='RT' AND current_path_batch IS NULL
GROUP BY 2 ORDER BY 2;
SELECT 'PT组(MT批次可见)' AS 场景, welding_type, count(*) AS 可选口数
FROM weld_manager.v_weld_joint_pick
WHERE unit_no='7011/10' AND line_no='7011-4"-P-10102-B31AB1-S4'
  AND path_group='PT' AND current_path_batch IS NULL
GROUP BY 2 ORDER BY 2;