\echo '=== A. 函数签名（应为 4 个参数）==='
SELECT pg_get_function_arguments(p.oid)
FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = 'weld_manager' AND p.proname = 'fn_generate_commissions';

\echo '=== B. 工作流节点 SQL 与 mode 参数 ==='
SELECT n->'data'->>'sql' AS sql, n->'data'->'params'->1->>'value' AS mode_value
FROM public.ai_workflow w, jsonb_array_elements(w.definition::jsonb->'nodes') n
WHERE w.id = 'f2af1efd589f41e483180' AND n->>'id' = 'db_sql-gen';

SELECT (definition::text = published_definition::text) AS 两字段一致
FROM public.ai_workflow WHERE id = 'f2af1efd589f41e483180';

\echo '=== C. confirm 空跑（当前无预委托批次，应 0，且不改动）==='
SELECT weld_manager.fn_generate_commissions(NULL, NULL, 'smoke', 'confirm') AS 确认数;

\echo '=== D. prepare → 删一行 → confirm 全流程干跑 ==='
SELECT count(*) AS 回写前焊口数 FROM weld_manager.weld_joint WHERE inspection_batch IS NOT NULL;

BEGIN;

SELECT weld_manager.fn_generate_commissions(NULL, NULL, 'dryrun', 'prepare') AS 预生成委托数;

\echo '--- D1. 批次状态（应出现「预委托」）---'
SELECT coalesce(status, '(空)') AS status, count(*)
FROM weld_manager.inspection_sample_batch GROUP BY 1 ORDER BY 1;

\echo '--- D2. 预生成阶段回写焊口数（应与「回写前」相等，证明未回写）---'
SELECT count(*) AS 预生成后回写焊口数 FROM weld_manager.weld_joint WHERE inspection_batch IS NOT NULL;

\echo '--- D3. 造一个「被人工删掉」的焊口 ---'
CREATE TEMP TABLE tmp_victim ON COMMIT DROP AS
SELECT ci.weld_joint_id
FROM weld_manager.inspection_commission_item ci
JOIN weld_manager.inspection_commission c ON c.id = ci.inspection_commission_id
WHERE c.sys_creator_id = 'dryrun'
LIMIT 1;

DELETE FROM weld_manager.inspection_commission_item ci
WHERE ci.weld_joint_id = (SELECT weld_joint_id FROM tmp_victim)
  AND ci.inspection_commission_id IN (
    SELECT id FROM weld_manager.inspection_commission WHERE sys_creator_id = 'dryrun');

SELECT (SELECT weld_joint_id FROM tmp_victim) AS 被删焊口, count(*) AS 剩余明细行
FROM weld_manager.inspection_commission_item ci
JOIN weld_manager.inspection_commission c ON c.id = ci.inspection_commission_id
WHERE c.sys_creator_id = 'dryrun';

SELECT weld_manager.fn_generate_commissions(NULL, NULL, 'dryrun', 'confirm') AS 确认批次数;

\echo '--- D4. 批次状态（预委托 → 已委托）---'
SELECT coalesce(status, '(空)') AS status, count(*)
FROM weld_manager.inspection_sample_batch GROUP BY 1 ORDER BY 1;

\echo '--- D5. 被删行的焊口：回写值应为 NULL（不该被标成已委托）---'
SELECT (SELECT inspection_batch FROM weld_manager.weld_joint
        WHERE id = (SELECT weld_joint_id FROM tmp_victim)) AS 被删焊口回写值;

\echo '--- D6. 其余明细焊口：应已回写 ---'
SELECT count(DISTINCT wj.id) AS 已回写焊口数
FROM weld_manager.weld_joint wj
JOIN weld_manager.inspection_commission_item ci ON ci.weld_joint_id = wj.id
JOIN weld_manager.inspection_commission c ON c.id = ci.inspection_commission_id
WHERE c.sys_creator_id = 'dryrun' AND wj.inspection_batch IS NOT NULL;

\echo '--- D7. 重复 confirm：应 0（幂等）---'
SELECT weld_manager.fn_generate_commissions(NULL, NULL, 'dryrun', 'confirm') AS 重复确认数;

ROLLBACK;

\echo '=== E. 回滚后核对：数据应恢复原样 ==='
SELECT coalesce(status, '(空)') AS status, count(*)
FROM weld_manager.inspection_sample_batch GROUP BY 1 ORDER BY 1;
SELECT count(*) AS 回写后焊口数 FROM weld_manager.weld_joint WHERE inspection_batch IS NOT NULL;
SELECT count(*) AS 委托残留 FROM weld_manager.inspection_commission WHERE sys_creator_id IN ('dryrun', 'smoke');
