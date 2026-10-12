-- =============================================================================
-- §095  P1：确认委托时，把「检测标识」写进 weld_record_item.inspection_mark
--
-- 口径（用户 2026-10-12 定）：
--   * 批号 inspection_batch_rt/_pt ：抽口保存时就写（P2，本脚本不做）
--   * 检测标识 inspection_mark     ：确认委托时写；【判定一口有没有委托，只看这一列】
--     非空即算（后续返修会用字典里的 M/K/C/R1/R2/NF 等值改写）
--   * 委托单号：本列【不加】——委托明细 inspection_commission_item 有 weld_record_id
--     外键，要用时联合查询即可
--   * 工序标识 process：不动（另有来路）
--
-- 落点：回写代码【只有一处】—— fn_generate_commissions 的 confirm 分支里那句
--       UPDATE weld_manager.weld_record_item。工作流「抽检确认委托」只是
--       SELECT fn_generate_commissions(...,'confirm') 调它，所以【工作流不用动】。
--       （已核：全库 prosrc 中 UPDATE weld_record_item 只出现 1 次）
--
-- 写进去的值 = c.inspection_method（具体检测方法，如 RT / PA / UT / TOFD / MT）。
--   依据：检测标识字典 NDC_mark(o1fFEa7o9jmP9yOjOMHMI) 里有 RT/PT/UT/MT/PA(名 PAUT)/TOFD
--   等 12 项，具体方法全部合法；用户原话「如RT、PT等等」。
--   若要改成「路径组」（PA/UT/TOFD→RT、MT→PT），把那两处 c.inspection_method 换成
--   对应的 CASE 表达式即可。
--
-- 两处改动（都在这同一条 UPDATE 里）：
--   ① SET   追加 inspection_mark = c.inspection_method
--   ② WHERE 追加 OR wi.inspection_mark IS DISTINCT FROM c.inspection_method
--      —— 保证「批号已写过、只差标识」的行也会被更新（重复确认时幂等）
--
-- ★ 已知遗留（本脚本【故意不改】，单列一项）：
--   该 UPDATE 只按 t.batch_no = c.inspection_batch 关联，而【同一天的批次共用一个
--   batch_no】(SP-YYYYMMDD)，所以带筛选确认（只确认某 检测方式/焊接方式）时，
--   会把同批号下其它单元/管线的委托单一并纳入。
--   对批号列无害（写进去的就是同一个批号字符串）；对本脚本新增的【标识】有害
--   （会给未被确认批次的焊口也打上标识）。
--   收紧办法：加 AND t.unit_no = c.unit_no AND t.line_no = c.line_no
--   （已验：单元/管线全部对得上；但 c.welding_method 与 b.welding_type 是两套值，
--     焊接那一维暂时对不上，需另行确认）。
--
-- 备份：weld_manager.bak_fn_gen_095（改前的完整函数定义）
-- 回滚：SELECT definition FROM weld_manager.bak_fn_gen_095;  -- 取回后 EXECUTE 即可
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份函数定义 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_fn_gen_095 AS
SELECT p.oid::regprocedure::text AS signature,
       pg_get_functiondef(p.oid)   AS definition,
       now()                       AS backed_up_at
FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = 'weld_manager' AND p.proname = 'fn_generate_commissions';

\echo '===== 备份到的函数（回滚用）====='
SELECT signature, length(definition) AS 定义长度 FROM weld_manager.bak_fn_gen_095;

-- ---------- 2. 打两个补丁 ----------
DO $patch$
DECLARE
  v_def text;
  v_new text;
BEGIN
  SELECT pg_get_functiondef(p.oid) INTO v_def
  FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
  WHERE n.nspname = 'weld_manager' AND p.proname = 'fn_generate_commissions' AND p.pronargs = 4;
  IF v_def IS NULL THEN RAISE EXCEPTION '§095 找不到 4 参 fn_generate_commissions'; END IF;

  IF v_def LIKE '%inspection_mark%' THEN
    RAISE NOTICE '§095 函数里已有 inspection_mark，跳过（幂等）'; RETURN;
  END IF;

  -- ① SET：在 inspection_batch_pt 那行后面插 inspection_mark
  v_new := regexp_replace(v_def,
    '(inspection_batch_pt\s*=\s*CASE WHEN mg\.g = ''PT'' THEN c\.inspection_batch ELSE wi\.inspection_batch_pt END,)',
    E'\\1\n           inspection_mark      = c.inspection_method,');
  IF v_new = v_def THEN RAISE EXCEPTION '§095 SET 子句没匹配上，先看函数定义再改'; END IF;

  -- ② WHERE：把最后的判定条件括起来，或上「标识不一致」
  v_def := v_new;
  v_new := regexp_replace(v_def,
    '(ELSE wi\.inspection_batch_pt IS DISTINCT FROM c\.inspection_batch END)\)',
    E'\\1\n         OR wi.inspection_mark IS DISTINCT FROM c.inspection_method)');
  IF v_new = v_def THEN RAISE EXCEPTION '§095 WHERE 子句没匹配上，先看函数定义再改'; END IF;

  EXECUTE v_new;
  RAISE NOTICE '§095 已更新函数：确认委托时写 inspection_mark = 检测方式';
END
$patch$;

COMMIT;

-- ---------- 3. 核验 ----------
\echo '===== 改后的那段 UPDATE ====='
SELECT substring(prosrc from position('UPDATE weld_manager.weld_record_item' in prosrc) for 1100) AS 回写语句
FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = 'weld_manager' AND p.proname = 'fn_generate_commissions';

\echo '===== 空跑：事务内把已确认批次回置为「预委托」→ 跑一次确认 → 看标识 → 回滚 ====='
\echo '-- 跑前：有标识的明细行数（应为 0）--'
SELECT count(*) AS 有标识行数 FROM weld_manager.weld_record_item WHERE inspection_mark IS NOT NULL;

BEGIN;
  UPDATE weld_manager.inspection_sample_batch SET status = '预委托' WHERE status = '已委托';
  SELECT weld_manager.fn_generate_commissions(NULL, NULL, 'dryrun095', 'confirm') AS 确认批次数;
  \echo '-- 跑后：标识分布（应出现 RT / PA）--'
  SELECT inspection_mark AS 检测标识, count(*) AS 明细行数
  FROM weld_manager.weld_record_item WHERE inspection_mark IS NOT NULL
  GROUP BY 1 ORDER BY 1;
  \echo '-- 同时确认批号列仍被正常写（应与标识同步出现）--'
  SELECT count(*) FILTER (WHERE inspection_batch_rt IS NOT NULL) AS 有RT批号行数,
         count(*) FILTER (WHERE inspection_mark IS NOT NULL)     AS 有标识行数
  FROM weld_manager.weld_record_item;
ROLLBACK;

\echo '===== 回滚后（应仍为 0，证明空跑没落库）====='
SELECT count(*) AS 有标识行数 FROM weld_manager.weld_record_item WHERE inspection_mark IS NOT NULL;
SELECT status AS 批次状态, count(*) FROM weld_manager.inspection_sample_batch GROUP BY 1 ORDER BY 1;
