-- =============================================================================
-- §098  P0 库侧收尾：确认委托时收紧关联范围 + 移除批次子表行（抽口工作区收尾）
--
-- 用户口径（2026-10-12 定）：
--   * P2 取消 —— 检验批号只在【委托】时写，抽口时不写。
--     （现状已如此：§095 的 SET 里 inspection_batch_rt/_pt 和 inspection_mark
--       是同一条 UPDATE、同进同出 → 批号非空 ⟺ 已委托，没有中间态。）
--   * 确认委托后，该批已委托的口【从批次子表 inspection_sample_item 移除】，
--     下次抽口打开这张单时子表是干净的。
--     记录不丢：委托明细 inspection_commission_item 里有 weld_joint_id 可查回。
--   * 收紧 §095 遗留的串写：确认写回原本只按 batch_no 单键关联，
--     而同一天批次共用一个批号（SP-YYYYMMDD），会串到别的管线的批次上。
--
-- 为什么删行不影响看板（已核视图定义）：
--   看板 v_weld_inspection_dashboard 的 sampled CTE 自带
--     WHERE isi.batch_no = 'SP-'||今日 AND (b.status IS NULL OR b.status='')
--   即「今天这张单 + 未委托」。批次一转「已委托」就不再计入，
--   本删除对「已抽数量」无影响 → 看板口径不用改。
--   v_uncommissioned_items（未委托抽口明细）同样按 status 过滤，也不用改。
--
-- 两处改动（都在 fn_generate_commissions 的 confirm 分支里）：
--   ① tmp_confirm_batch 的 EXISTS 与回写 UPDATE 的 JOIN，都加上单元号+管线号匹配
--      —— 已核：16 张委托单的单元/管线全部能唯一对上自己的批次，不会漏写
--      （此前看到 88 对 16，是 batch_no 重号扇出的假匹配）
--   ② 回写 UPDATE 之后，删掉「本批已出委托明细」的批次子表行
--
-- 写法说明：不改用 regexp_replace —— 替换串里的换行会踩转义天坑。
--   这里用 dollar-quote 存真实换行 + replace() 精确替换，出现次数计数做断言。
--
-- 备份：weld_manager.bak_fn_gen_098（改前的完整函数定义）
-- 回滚：SELECT definition FROM weld_manager.bak_fn_gen_098;  -- 取回后 EXECUTE 即可
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份函数定义 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_fn_gen_098 AS
SELECT p.oid::regprocedure::text AS signature,
       pg_get_functiondef(p.oid)   AS definition,
       now()                       AS backed_up_at
FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = 'weld_manager' AND p.proname = 'fn_generate_commissions';

\echo '===== 备份到的函数（回滚用）====='
SELECT signature, length(definition) AS 定义长度 FROM weld_manager.bak_fn_gen_098;

-- ---------- 2. 打三个补丁 ----------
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
  IF v_def IS NULL THEN RAISE EXCEPTION '§098 找不到 4 参 fn_generate_commissions'; END IF;

  IF v_def LIKE '%§098 抽口工作区收尾%' THEN
    RAISE NOTICE '§098 已打过补丁，跳过（幂等）'; RETURN;
  END IF;

  -- ①a tmp_confirm_batch 的 EXISTS：批号 + 单元号 + 管线号
  v_old := $t$WHERE c.inspection_batch = b.batch_no);$t$;
  v_new := $t$WHERE c.inspection_batch = b.batch_no
                      AND c.unit_no = b.unit_no AND c.line_no = b.line_no);$t$;
  v_cnt := (length(v_def) - length(replace(v_def, v_old, ''))) / length(v_old);
  IF v_cnt <> 1 THEN RAISE EXCEPTION '§098 ①a 匹配到 % 处，预期 1', v_cnt; END IF;
  v_def := replace(v_def, v_old, v_new);

  -- ①b 回写 UPDATE 的 JOIN：同样补单元号 + 管线号
  v_old := $t$ON t.batch_no = c.inspection_batch$t$;
  v_new := $t$ON t.batch_no = c.inspection_batch
      AND t.unit_no = c.unit_no AND t.line_no = c.line_no$t$;
  v_cnt := (length(v_def) - length(replace(v_def, v_old, ''))) / length(v_old);
  IF v_cnt <> 1 THEN RAISE EXCEPTION '§098 ①b 匹配到 % 处，预期 1', v_cnt; END IF;
  v_def := replace(v_def, v_old, v_new);

  -- ② 回写之后：删掉本批已出委托明细的批次子表行
  v_old := $t$OR wi.inspection_mark IS DISTINCT FROM c.inspection_method);$t$;
  v_new := $t$OR wi.inspection_mark IS DISTINCT FROM c.inspection_method);

    -- §098 抽口工作区收尾：本批已委托的口从批次子表移除（记录不丢，委托明细里有 weld_joint_id）
    DELETE FROM weld_manager.inspection_sample_item it
    USING tmp_confirm_batch t,
          weld_manager.inspection_commission c,
          weld_manager.inspection_commission_item ci
    WHERE it.record_id = t.id
      AND c.inspection_batch = it.batch_no
      AND c.unit_no = t.unit_no AND c.line_no = t.line_no
      AND ci.inspection_commission_id = c.id
      AND ci.weld_joint_id = it.weld_joint_id;$t$;
  v_cnt := (length(v_def) - length(replace(v_def, v_old, ''))) / length(v_old);
  IF v_cnt <> 1 THEN RAISE EXCEPTION '§098 ② 匹配到 % 处，预期 1', v_cnt; END IF;
  v_def := replace(v_def, v_old, v_new);

  EXECUTE v_def;
  RAISE NOTICE '§098 已更新函数：收紧关联范围 + 委托后清批次子表行';
END
$patch$;

COMMIT;

-- ---------- 3. 核验：改后的三段 ----------
\echo '===== A. tmp_confirm_batch 的 EXISTS（应含单元号/管线号）====='
SELECT substring(prosrc from position('只认真有委托单的批次' in prosrc) for 240) AS 片段
FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
WHERE n.nspname='weld_manager' AND p.proname='fn_generate_commissions';

\echo '===== B. 回写 UPDATE 的 JOIN 与新增的 DELETE ====='
SELECT substring(prosrc from position('JOIN tmp_confirm_batch t' in prosrc) for 150) AS join片段,
       substring(prosrc from position('§098 抽口工作区收尾' in prosrc) for 480) AS delete片段
FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
WHERE n.nspname='weld_manager' AND p.proname='fn_generate_commissions';

-- ---------- 4. 空跑：挑一张「已委托且有子表行」的批次走一遍 confirm（全程回滚，不落库）-----
--    样本：SP-20261011 / 7011/06 / 7011-2"-LN-06102-A01AA1-N
--      · 6 行子表行、有对上的委托单 → 验证 DELETE 落点对不对
--      · SP-20261011 这个批号下共 8 张单 → 看 DELETE 会不会串到别的管线
--    注：SP-20261007 那两张不能用 —— 它们的 inspection_method / welding_type 是空的，
--        prepare 的循环本来就不认它们。
\echo '===== C. 空跑前 ====='
BEGIN;
  SELECT b.batch_no, b.unit_no, b.line_no, coalesce(b.status,'(空)') AS 状态,
         (SELECT count(*) FROM weld_manager.inspection_sample_item it WHERE it.record_id=b.id) AS 子表行
  FROM weld_manager.inspection_sample_batch b WHERE b.batch_no='SP-20261011' ORDER BY b.line_no;

  -- 事务内把样本单置回「预委托」，让 confirm 认它
  UPDATE weld_manager.inspection_sample_batch SET status='预委托'
   WHERE batch_no='SP-20261011' AND unit_no='7011/06' AND line_no='7011-2"-LN-06102-A01AA1-N';

  SELECT weld_manager.fn_generate_commissions(p_creator_id => 'dryrun098', p_mode => 'confirm') AS 确认批次数;

  \echo '===== D. 空跑后：只有这一张转已委托、只有它的子表清空 ====='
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
