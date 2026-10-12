-- =============================================================================
-- §092 修复「生成委托」500：fn_generate_commissions 重载歧义（§082 遗留）
--
-- 现象：看板点「生成委托」→ 前端弹「预生成失败：Internal Server Error」
--
-- 根因（后端原始异常，不是被掩盖的那条）：
--   asyncpg.exceptions.AmbiguousFunctionError:
--     function weld_manager.fn_generate_commissions(unknown, unknown, unknown) is not unique
--
-- §082 给函数加了第 4 参 p_mode 并设了【默认值 'prepare'】，同时【保留】了 3 参重载。
-- 于是「只传 3 个参数」同时命中两个候选：
--   ① 3 参重载本身
--   ② 4 参版（第 4 个用默认值补上）
-- PostgreSQL 判定无法择优 → 直接报错。工作流节点就是这个 3 参调用。
--
--   §082 当时写的「老的三参调用不受影响」是【错的】；
--   验证脚本一直用 4 参显式调用（`fn_generate_commissions(NULL,NULL,'dryrun','prepare')`），
--   所以这个洞没被验证覆盖到 —— 连带 §082 §8 里「预生成仍正常，因为 p_mode 默认就是 prepare」
--   那句推理也是错的（默认值恰恰是歧义的来源）。
--
-- 复现（解析期即报错，不会真执行，无副作用）：
--   PREPARE repro AS SELECT weld_manager.fn_generate_commissions($1, $2, $3);
--   → ERROR: function ...(unknown, unknown, unknown) is not unique
--
-- 修法（二选一，取前者）：
--   ① 删掉 3 参重载 —— 3 参调用唯一命中 4 参版、p_mode 取默认 'prepare'，
--      正是 §082 想要的「预生成草稿」语义；且彻底消除歧义，以后谁写 3 参调用都不会再踩。
--   ② 把工作流节点 SQL 改写成 4 参、第 4 参写死 'prepare' —— 能修，但把雷留着，
--      下一个写 3 参调用的人还会撞上同样的报错。
--
-- 删除安全性（已核）：全库【没有任何】SQL 对象调用它（pg_proc.prosrc 0 命中）；
--   两个工作流里只有 inspection_generate_commission 是 3 参调用（它就是要 prepare）；
--   调度任务 0 命中；后端 Python / 前端无引用。
--
-- 备份：weld_manager.bak_fn_gen_3arg_092（被删重载的完整定义）
-- 回滚：SELECT definition FROM weld_manager.bak_fn_gen_3arg_092;  -- 取回后 EXECUTE
--       （恢复后「生成委托」会重新 500，仅作留档用）
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份 3 参重载 ----------
CREATE TABLE IF NOT EXISTS weld_manager.bak_fn_gen_3arg_092 AS
SELECT p.oid::regprocedure::text AS signature,
       pg_get_functiondef(p.oid) AS definition,
       now()                     AS backed_up_at
FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = 'weld_manager' AND p.proname = 'fn_generate_commissions' AND p.pronargs = 3;

\echo '===== 备份到的 3 参重载（回滚用）====='
SELECT signature, length(definition) AS 定义长度 FROM weld_manager.bak_fn_gen_3arg_092;

-- ---------- 2. 删掉 3 参重载 ----------
DROP FUNCTION weld_manager.fn_generate_commissions(character varying, character varying, character varying);

COMMIT;

-- ---------- 3. 核验 ----------
\echo '===== 重载清单（应只剩 4 参一个，且 4 个参数都有默认值）====='
SELECT p.oid::regprocedure AS 签名,
       pg_get_function_arguments(p.oid) AS 参数列表,
       p.pronargdefaults AS 带默认值个数
FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname = 'weld_manager' AND p.proname = 'fn_generate_commissions';

\echo '===== 三个 unknown 参数能否解析（原来在这里报歧义）====='
PREPARE repro3 AS SELECT weld_manager.fn_generate_commissions($1, $2, $3) AS n;
\echo '  ↑ 无 ERROR = 已解析成功（会落到 4 参版、p_mode 取默认 prepare）'
DEALLOCATE repro3;

\echo '===== 四个参数（确认委托那条链路）仍能解析 ====='
PREPARE repro4 AS SELECT weld_manager.fn_generate_commissions($1, $2, $3, $4) AS n;
DEALLOCATE repro4;

-- ---------- 4. 干跑：3 参调用真跑一遍，事务内回滚 ----------
\echo '===== 干跑 3 参调用（全量、事务内，结束 ROLLBACK）====='
BEGIN;
SELECT count(*) AS 委托前 FROM weld_manager.inspection_commission;
\echo '-- 3 参调用（= 工作流节点的那句；应走 prepare，出草稿）--'
SELECT weld_manager.fn_generate_commissions(NULL, NULL, 'dryrun092') AS 预生成张数;
SELECT count(*) AS 委托后 FROM weld_manager.inspection_commission;
\echo '-- 批次状态（应出现 预委托，且不出现已委托）--'
SELECT status, count(*) FROM weld_manager.inspection_sample_batch GROUP BY 1 ORDER BY 1;
\echo '-- 生成的草稿单 --'
SELECT commission_no, inspection_batch, inspection_method, status
FROM weld_manager.inspection_commission ORDER BY sys_create_datetime DESC LIMIT 5;
ROLLBACK;

\echo '===== 回滚后确认分毫未动 ====='
SELECT count(*) AS 委托数 FROM weld_manager.inspection_commission;
SELECT status, count(*) FROM weld_manager.inspection_sample_batch GROUP BY 1 ORDER BY 1;
