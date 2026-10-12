-- =============================================================================
-- §088  检验批回写改道：weld_joint.inspection_batch → weld_record_item 两条路径列
--
-- 背景：
--   ① 旧列 weld_joint.inspection_batch 要删（用户决定），检验批改放
--      weld_record_item.inspection_batch_rt / _pt；
--   ② 抽口候选池已改为 v_weld_joint_pick（§087），读的就是这两列。
--   本脚本把仅有的两处【写旧列】的代码改成【按路径写明细两列】。
--   除此之外库中不再有任何对象写 weld_joint.inspection_batch。
--
-- 改动内容（两个重载各一处）：
--   4 参版 fn_generate_commissions(..., p_mode) 的 confirm 分支
--   3 参版 fn_generate_commissions(...)          的 prepare 尾部回写
--   两处均改为：
--     * 目标表 weld_joint → weld_record_item
--     * 按 CROSS JOIN LATERAL 算出本批次的路径分组 g（RT/PT）
--     * g='RT' 写 inspection_batch_rt，g='PT' 写 inspection_batch_pt，另一列保持不动
--     * 关联条件用 wi.weld_joint_id = ...，【不带行数限制】——
--       同一道口的所有明细行必须同值（库里实测有 2 道口挂多行明细）
--     * IS DISTINCT FROM 判重保留，避免无谓更新
--
-- 口径（路径分组，与视图/选择器完全一致）：
--   RT 组 = RT / PA / UT / TOFD ；PT 组 = PT / MT
--
-- 保真说明：用 pg_get_functiondef 取原文 → 只做一次字符串替换 → EXECUTE 重建。
--   不手抄整段函数体，避免抄错。替换是长度无关的精确匹配，替换不到就报错停住。
--
-- 备份：weld_manager.bak_fn_generate_commissions_20261011（两个重载的原始定义）
-- 回滚：
--   DO $r$ DECLARE r record; BEGIN
--     FOR r IN SELECT definition FROM weld_manager.bak_fn_generate_commissions_20261011 LOOP
--       EXECUTE r.definition; END LOOP; END $r$;
--
-- 实测（本条脚本执行前用等价语句验证过）：
--   * 人工造一道「同口两行」的明细 → 两行都写上了同一个 RT 批次号 ✓
--   * 串路检查（RT 批次是否落进 _pt 列）= 0 行 ✓
--   * 全部写入落 _rt 列，分布与委托检测方式一一对应 ✓
--   * 库中当前只有 RT 委托，无 PT/MT 委托 —— _pt 分支由本脚本末尾的
--     「MT 路径试跑」用真实 inspection_sample_item 行覆盖验证。
-- =============================================================================
\set ON_ERROR_STOP on

-- ---------- 1. 备份两个重载的原始定义 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_fn_generate_commissions_20261011 AS
SELECT p.oid::regprocedure::text AS signature,
       pg_get_functiondef(p.oid) AS definition,
       now()                     AS backed_up_at
FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = 'weld_manager' AND p.proname = 'fn_generate_commissions';

-- ---------- 2. 打补丁 ----------
BEGIN;

DO $do4$
DECLARE
  v_src text;
  v_old text := $old$
    UPDATE weld_manager.weld_joint wj
    SET inspection_batch = c.inspection_batch
    FROM weld_manager.inspection_commission c
    JOIN weld_manager.inspection_commission_item ci
      ON ci.inspection_commission_id = c.id
    JOIN tmp_confirm_batch t
      ON t.batch_no = c.inspection_batch
    WHERE wj.id = ci.weld_joint_id
      AND wj.inspection_batch IS DISTINCT FROM c.inspection_batch;$old$;
  v_new text := $new$
    -- §088：按检测路径写 weld_record_item 两列；同一道口的所有明细行同值
    UPDATE weld_manager.weld_record_item wi
    SET inspection_batch_rt = CASE WHEN mg.g = 'RT' THEN c.inspection_batch ELSE wi.inspection_batch_rt END,
        inspection_batch_pt = CASE WHEN mg.g = 'PT' THEN c.inspection_batch ELSE wi.inspection_batch_pt END,
        sys_update_datetime  = now()
    FROM weld_manager.inspection_commission c
    JOIN weld_manager.inspection_commission_item ci
      ON ci.inspection_commission_id = c.id
    JOIN tmp_confirm_batch t
      ON t.batch_no = c.inspection_batch
    CROSS JOIN LATERAL (SELECT CASE WHEN c.inspection_method IN ('PA','UT','TOFD') THEN 'RT'
                                    WHEN c.inspection_method = 'MT' THEN 'PT'
                                    ELSE c.inspection_method END AS g) mg
    WHERE wi.weld_joint_id = ci.weld_joint_id
      AND (CASE WHEN mg.g = 'RT'
                THEN wi.inspection_batch_rt IS DISTINCT FROM c.inspection_batch
                ELSE wi.inspection_batch_pt IS DISTINCT FROM c.inspection_batch END);$new$;
BEGIN
  SELECT pg_get_functiondef(p.oid) INTO v_src
  FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
  WHERE n.nspname = 'weld_manager' AND p.proname = 'fn_generate_commissions' AND p.pronargs = 4;

  IF position(v_new in v_src) > 0 THEN RAISE NOTICE '§088 4 参版已是新写法，跳过'; RETURN; END IF;
  IF position(v_old in v_src) = 0 THEN
    RAISE EXCEPTION '§088 4 参版未找到待替换块（函数已被改动？先看备份）';
  END IF;

  v_src := replace(v_src, v_old, v_new);
  EXECUTE v_src;
  RAISE NOTICE '§088 4 参版已改写';
END
$do4$;

DO $do3$
DECLARE
  v_src text;
  v_old text := $old$
    UPDATE weld_manager.weld_joint wj SET inspection_batch = v_batch.batch_no
    FROM weld_manager.inspection_sample_item i
    WHERE i.batch_no = v_batch.batch_no AND i.unit_no = v_batch.unit_no AND i.line_no = v_batch.line_no
      AND i.inspection_method = v_batch.inspection_method AND i.welding_type = v_batch.welding_type
      AND wj.id = i.weld_joint_id
      AND wj.inspection_batch IS DISTINCT FROM v_batch.batch_no;$old$;
  v_new text := $new$
    -- §088：按检测路径写 weld_record_item 两列；同一道口的所有明细行同值
    UPDATE weld_manager.weld_record_item wi
    SET inspection_batch_rt = CASE WHEN mg.g = 'RT' THEN v_batch.batch_no ELSE wi.inspection_batch_rt END,
        inspection_batch_pt = CASE WHEN mg.g = 'PT' THEN v_batch.batch_no ELSE wi.inspection_batch_pt END,
        sys_update_datetime  = now()
    FROM weld_manager.inspection_sample_item i
    CROSS JOIN LATERAL (SELECT CASE WHEN v_batch.inspection_method IN ('PA','UT','TOFD') THEN 'RT'
                                    WHEN v_batch.inspection_method = 'MT' THEN 'PT'
                                    ELSE v_batch.inspection_method END AS g) mg
    WHERE i.batch_no = v_batch.batch_no AND i.unit_no = v_batch.unit_no AND i.line_no = v_batch.line_no
      AND i.inspection_method = v_batch.inspection_method AND i.welding_type = v_batch.welding_type
      AND wi.weld_joint_id = i.weld_joint_id
      AND (CASE WHEN mg.g = 'RT'
                THEN wi.inspection_batch_rt IS DISTINCT FROM v_batch.batch_no
                ELSE wi.inspection_batch_pt IS DISTINCT FROM v_batch.batch_no END);$new$;
BEGIN
  SELECT pg_get_functiondef(p.oid) INTO v_src
  FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
  WHERE n.nspname = 'weld_manager' AND p.proname = 'fn_generate_commissions' AND p.pronargs = 3;

  IF position(v_new in v_src) > 0 THEN RAISE NOTICE '§088 3 参版已是新写法，跳过'; RETURN; END IF;
  IF position(v_old in v_src) = 0 THEN
    RAISE EXCEPTION '§088 3 参版未找到待替换块（函数已被改动？先看备份）';
  END IF;

  v_src := replace(v_src, v_old, v_new);
  EXECUTE v_src;
  RAISE NOTICE '§088 3 参版已改写';
END
$do3$;

COMMIT;

-- ---------- 3. 核验：写旧列的代码是否已绝迹 ----------
\echo '===== 还有哪些函数在【写】weld_joint.inspection_batch（应为 0 行）====='
SELECT p.oid::regprocedure AS sig
FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = 'weld_manager'
  AND pg_get_functiondef(p.oid) ~ 'UPDATE weld_manager\.weld_joint[^;]*SET[^;]*inspection_batch';

\echo '===== 两个重载是否已含新列（应各 1 行）====='
SELECT p.oid::regprocedure AS sig,
       pg_get_functiondef(p.oid) LIKE '%inspection_batch_rt%' AS 含新列
FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = 'weld_manager' AND p.proname = 'fn_generate_commissions'
ORDER BY p.pronargs;

\echo '===== 改后的回写片段（4 参版）====='
SELECT substring(pg_get_functiondef(p.oid)
         from position('UPDATE weld_manager.weld_record_item' in pg_get_functiondef(p.oid)) for 900)
FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = 'weld_manager' AND p.proname = 'fn_generate_commissions' AND p.pronargs = 4;

-- ---------- 4. MT 路径试跑：用真实 inspection_sample_item 行验证 _pt 分支 ----------
\echo '===== MT 路径试跑（事务内，结束回滚）====='
BEGIN;
UPDATE weld_manager.weld_record_item wi
SET inspection_batch_rt = CASE WHEN mg.g = 'RT' THEN 'TEST088X' ELSE wi.inspection_batch_rt END,
    inspection_batch_pt = CASE WHEN mg.g = 'PT' THEN 'TEST088X' ELSE wi.inspection_batch_pt END,
    sys_update_datetime  = now()
FROM weld_manager.inspection_sample_item i
CROSS JOIN LATERAL (SELECT CASE WHEN 'MT' IN ('PA','UT','TOFD') THEN 'RT'
                                WHEN 'MT' = 'MT' THEN 'PT'
                                ELSE 'MT' END AS g) mg
WHERE wi.weld_joint_id = i.weld_joint_id
  AND (CASE WHEN mg.g = 'RT'
            THEN wi.inspection_batch_rt IS DISTINCT FROM 'TEST088X'
            ELSE wi.inspection_batch_pt IS DISTINCT FROM 'TEST088X' END);
\echo '-- MT 应只写 _pt 列：'
SELECT count(*) FILTER (WHERE inspection_batch_pt = 'TEST088X') AS pt列命中,
       count(*) FILTER (WHERE inspection_batch_rt = 'TEST088X') AS rt列命中_应为0
FROM weld_manager.weld_record_item;
ROLLBACK;
