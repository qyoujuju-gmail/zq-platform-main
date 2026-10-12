-- =============================================================================
-- §102  清掉「已委托」批次残留在子表里的行（一次性收尾）
--
-- 背景（2026-10-12）：
--   用户实测第 2 条：已委托过的 2 号口，一进批次单就出现在子表里，不该出现。
--   口径（用户 2026-10-12 定）：子表 inspection_sample_item 只是「从抽口池里抽出来、
--   还没委托」的暂存区；口一旦委托出去，就该从子表消失。
--
-- 为什么会有残留：
--   §099 已经在 fn_generate_commissions 的 confirm 分支里加了清空：
--       DELETE FROM weld_manager.inspection_sample_item it
--       USING tmp_confirm_batch t WHERE it.record_id = t.id;
--   判据是对的（实测残留行的 record_id = 批次 id）。但 tmp_confirm_batch 只收
--   `status = '预委托'` 的批次 —— **清空只在「确认的那一刻」发生**。
--   SP-20261012 在 2026-10-12 06:14:49 就确认了，而 §099 的 DELETE 是当天晚些时候
--   才替换进函数的，于是这 3 行（含已委托的 2 号口）留了下来。
--   其它批次（SP-20261007/08/09/11）都是未确认状态，子表留着是对的，不在本脚本范围。
--
-- 本脚本做一件事：把「已委托」批次名下残留的子表行清掉，让现状与 §099 的口径一致。
--   前瞻逻辑不动 —— 以后确认委托时 §099 会自动清。
--
-- 影响面：与 §098 第 3 节的结论一致 —— 看板 v_weld_inspection_dashboard 的 sampled CTE
--   自带 `WHERE isi.batch_no = 'SP-'||今日 AND (b.status IS NULL OR b.status='')`，
--   批次一转「已委托」就出局，与子表有没有行无关；v_uncommissioned_items 同样按 status 过滤。
--   委托记录不丢：inspection_commission_item 里有 weld_joint_id 可查回。
--
-- 备份/回滚：备份表 weld_manager.bak_sample_item_102（结构 + 被删行），回滚见文件末尾。
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份（先建空结构，再灌数据，便于重复执行） ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_sample_item_102 AS
SELECT i.*, now() AS backup_datetime
FROM weld_manager.inspection_sample_item i
WHERE false;

INSERT INTO weld_manager.bak_sample_item_102
SELECT i.*, now()
FROM weld_manager.inspection_sample_item i
JOIN weld_manager.inspection_sample_batch b ON b.id = i.record_id
WHERE b.status = '已委托';

\echo '===== 1. 待清理的行（备份已完成） ====='
SELECT b.batch_no,
       b.status                         AS 批次状态,
       i.weld_joint_no,
       i.weld_no,
       i.weld_joint_id,
       i.sys_create_datetime            AS 行建立时间
FROM weld_manager.inspection_sample_item i
JOIN weld_manager.inspection_sample_batch b ON b.id = i.record_id
WHERE b.status = '已委托'
ORDER BY b.batch_no, i.weld_joint_no;

-- ---------- 2. 清理 ----------
DELETE FROM weld_manager.inspection_sample_item i
USING weld_manager.inspection_sample_batch b
WHERE i.record_id = b.id
  AND b.status = '已委托';

-- ---------- 3. 自查：已委托批次的残留应归零 ----------
\echo '===== 2. 自查：已委托批次还有没有残留子表行（应为 0） ====='
SELECT count(*) AS 已委托批次的残留子表行数
FROM weld_manager.inspection_sample_item i
JOIN weld_manager.inspection_sample_batch b ON b.id = i.record_id
WHERE b.status = '已委托';

\echo '===== 3. 全库各批次子表行数（未确认批次的行数应与清理前一致） ====='
SELECT b.batch_no, b.status, count(i.id) AS 子表行数
FROM weld_manager.inspection_sample_batch b
LEFT JOIN weld_manager.inspection_sample_item i ON i.record_id = b.id
GROUP BY b.batch_no, b.status
ORDER BY b.batch_no;

COMMIT;

-- =============================================================================
-- 回滚（把删掉的行插回子表）：
--   INSERT INTO weld_manager.inspection_sample_item
--   SELECT id, sys_create_datetime, sys_update_datetime, sys_creator_id, sys_modifier_id,
--          sys_dept_id, sort, remark, record_id, batch_no, unit_no, line_no,
--          weld_joint_no, process, weld_no, weld_joint_id, welding_type,
--          inspection_method, welding_method
--     FROM weld_manager.bak_sample_item_102;
--   （列名以库中实际顺序为准；备份表比原表多一列 backup_datetime，回插时勿带）
-- =============================================================================
