-- =============================================================================
-- §099  抽口工作区收尾口径修正：委托后【整张清空】批次子表
--
-- 用户口径（2026-10-12 定）：
--   §098 时按「镜委托明细」删 —— 只删进了 inspection_commission_item 的行，
--   批次里"抽了口但没进委托明细"的行会留下（空跑样本里 6 行只删了 3 行）。
--   用户改为：**批次一确认委托，就整张清空该批次子表**。
--
-- 记录不丢：委托明细 inspection_commission_item 里有 weld_joint_id，随时可查回。
-- 看板不受影响：v_weld_inspection_dashboard 的 sampled CTE 自带
--   「今天那张单 + 未委托」过滤，批次转已委托即出局，与删行无关（§098 已核）。
--
-- 唯一改动：把 §098 加的 DELETE 换成按批次整张清空。
--
-- 备份：weld_manager.bak_fn_gen_099（改前 = §098 版函数定义）
-- 回滚：SELECT definition FROM weld_manager.bak_fn_gen_099;  -- 取回后 EXECUTE 即可
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份（§098 版） ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_fn_gen_099 AS
SELECT p.oid::regprocedure::text AS signature,
       pg_get_functiondef(p.oid)   AS definition,
       now()                       AS backed_up_at
FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = 'weld_manager' AND p.proname = 'fn_generate_commissions';

\echo '===== 备份到的函数（回滚用）====='
SELECT signature, length(definition) AS 定义长度 FROM weld_manager.bak_fn_gen_099;

-- ---------- 2. 把 DELETE 换成整张清空 ----------
DO $patch$
DECLARE
  v_def text;
  v_old text;
  v_new text;
  v_cnt int;
BEGIN
  SELECT pg_get_functiondef(p.oid) INTO v_def
  FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
  WHERE n.nspname = 'weld_manager' AND p.proname = 'fn_generate_commissions' AND p.pronargs = 4;
  IF v_def IS NULL THEN RAISE EXCEPTION '§099 找不到 4 参 fn_generate_commissions'; END IF;

  IF v_def LIKE '%§099 抽口工作区收尾%' THEN
    RAISE NOTICE '§099 已打过补丁，跳过（幂等）'; RETURN;
  END IF;

  v_old := $t$    -- §098 抽口工作区收尾：本批已委托的口从批次子表移除（记录不丢，委托明细里有 weld_joint_id）
    DELETE FROM weld_manager.inspection_sample_item it
    USING tmp_confirm_batch t,
          weld_manager.inspection_commission c,
          weld_manager.inspection_commission_item ci
    WHERE it.record_id = t.id
      AND c.inspection_batch = it.batch_no
      AND c.unit_no = t.unit_no AND c.line_no = t.line_no
      AND ci.inspection_commission_id = c.id
      AND ci.weld_joint_id = it.weld_joint_id;$t$;

  v_new := $t$    -- §099 抽口工作区收尾：本批确认委托后，整张清空批次子表
    --   （用户 2026-10-12 定：批次一委托就整张清空，不按委托明细逐行删）
    --   记录不丢：委托明细 inspection_commission_item 里有 weld_joint_id 可查回
    DELETE FROM weld_manager.inspection_sample_item it
    USING tmp_confirm_batch t
    WHERE it.record_id = t.id;$t$;

  v_cnt := (length(v_def) - length(replace(v_def, v_old, ''))) / length(v_old);
  IF v_cnt <> 1 THEN RAISE EXCEPTION '§099 原 DELETE 匹配到 % 处，预期 1', v_cnt; END IF;
  v_def := replace(v_def, v_old, v_new);
  IF v_def LIKE '%ci.weld_joint_id = it.weld_joint_id%' THEN
    RAISE EXCEPTION '§099 替换后仍有旧 DELETE 残留';
  END IF;

  EXECUTE v_def;
  RAISE NOTICE '§099 已更新：委托后整张清空批次子表';
END
$patch$;

COMMIT;

-- ---------- 3. 核验：改后的收尾段 ----------
\echo '===== A. 收尾段（应是整张清空）====='
SELECT substring(prosrc from position('§099 抽口工作区收尾' in prosrc) for 330) AS 收尾段
FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
WHERE n.nspname='weld_manager' AND p.proname='fn_generate_commissions';

\echo '===== B. 应已无 §098 旧写法 ====='
SELECT count(*) AS 旧写法残留 FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
WHERE n.nspname='weld_manager' AND p.proname='fn_generate_commissions'
  AND prosrc LIKE '%ci.weld_joint_id = it.weld_joint_id%';

-- ---------- 4. 空跑：同一张样本再走一遍（全程回滚，不落库）----------
--    样本：SP-20261011 / 7011/06 / 7011-2"-LN-06102-A01AA1-N（6 行子表行，有对上委托单）
--    预期：6 → 0（§098 时是 6 → 3）
\echo '===== C. 空跑前 ====='
BEGIN;
  SELECT b.batch_no, b.unit_no, b.line_no, coalesce(b.status,'(空)') AS 状态,
         (SELECT count(*) FROM weld_manager.inspection_sample_item it WHERE it.record_id=b.id) AS 子表行
  FROM weld_manager.inspection_sample_batch b WHERE b.batch_no='SP-20261011' ORDER BY b.line_no;

  UPDATE weld_manager.inspection_sample_batch SET status='预委托'
   WHERE batch_no='SP-20261011' AND unit_no='7011/06' AND line_no='7011-2"-LN-06102-A01AA1-N';

  SELECT weld_manager.fn_generate_commissions(p_creator_id => 'dryrun099', p_mode => 'confirm') AS 确认批次数;

  \echo '===== D. 空跑后：目标那张应清 0，其它 7 张一行不动 ====='
  SELECT b.batch_no, b.unit_no, b.line_no, coalesce(b.status,'(空)') AS 状态,
         (SELECT count(*) FROM weld_manager.inspection_sample_item it WHERE it.record_id=b.id) AS 子表行
  FROM weld_manager.inspection_sample_batch b WHERE b.batch_no='SP-20261011' ORDER BY b.line_no;

  \echo '===== E. 回写检查：新写入标识的管线（应只有 7011-2"-LN-06102）====='
  SELECT wi.unit_no, wi.line_no, wi.inspection_mark AS 标识, count(*) AS 行数
  FROM weld_manager.weld_record_item wi
  WHERE wi.inspection_mark IS NOT NULL AND wi.inspection_mark <> ''
  GROUP BY 1,2,3 ORDER BY 4 DESC;
ROLLBACK;

\echo '===== F. 回滚后（状态与子表行数应复原）====='
SELECT b.batch_no, b.unit_no, b.line_no, coalesce(b.status,'(空)') AS 状态,
       (SELECT count(*) FROM weld_manager.inspection_sample_item it WHERE it.record_id=b.id) AS 子表行
FROM weld_manager.inspection_sample_batch b WHERE b.batch_no='SP-20261011' ORDER BY b.line_no;
