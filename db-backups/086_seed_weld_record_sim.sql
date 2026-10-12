-- =============================================================================
-- §086  模拟焊接记录数据（供「抽口焊工覆盖校验」测试用）
-- 目的：weld_record / weld_record_item 现有 28 / 188 行，覆盖不了业务，
--       补 2000 条 weld_record_item（焊口级）+ 对应的 weld_record 表头。
-- 口径：同一焊口的焊工归到「该焊口所属管线 + 焊接方式」下 ——
--       即 (line_no, welding_type) 一组焊工，这正是抽口要 100% 覆盖的范围。
-- 标记：所有模拟行 remark = '【模拟数据 2026-10-11】' —— 回滚按这个标记删。
-- 备份：bak_weld_record_20261011 / bak_weld_record_item_20261011
-- 回滚：
--   DELETE FROM weld_manager.weld_record_item  WHERE remark = '【模拟数据 2026-10-11】';
--   DELETE FROM weld_manager.weld_record       WHERE remark = '【模拟数据 2026-10-11】';
-- =============================================================================
\set ON_ERROR_STOP on

BEGIN;

-- ---------- 1. 备份 ----------
DROP TABLE IF EXISTS weld_manager.bak_weld_record_20261011;
DROP TABLE IF EXISTS weld_manager.bak_weld_record_item_20261011;
CREATE TABLE weld_manager.bak_weld_record_20261011      AS SELECT * FROM weld_manager.weld_record;
CREATE TABLE weld_manager.bak_weld_record_item_20261011 AS SELECT * FROM weld_manager.weld_record_item;

-- ---------- 2. 挑焊口：优先铺看板上的那 8 条管线，再按管线号顺延补到 2000 ----------
CREATE TEMP TABLE tmp_src ON COMMIT DROP AS
WITH mock_lines(unit_no, line_no) AS (VALUES
  ('7011/06','7011-2"-LN-06102-A01AA1-N'),
  ('7011/17','7011-1"-CBD-17102-A81KE0-N'),
  ('7011/17','7011-4"-P-17307-D81KE0-C'),
  ('7011/06','7011-3"-TG-06101-A19AB1-H'),
  ('7011/18','7011-6"-P-18666-A81KE0-C'),
  ('7011/06','7011-2"-LN-06101-A01AA1-N'),
  ('7011/06','7011-4"-BE-06107-B19AB1-H'),
  ('7011/05','7011-3"-LN-05101-A31AB1-N')
),
avail AS (
  SELECT wj.id, wj.unit_no, wj.line_no, wj.welding_type, wj.welding_method,
         wj.weld_joint_no, wj.weld_no, wj.page_no, wj.process, wj.weld_mark,
         CASE WHEN EXISTS (SELECT 1 FROM mock_lines m
                            WHERE m.unit_no = wj.unit_no AND m.line_no = wj.line_no)
              THEN 0 ELSE 1 END AS prio,
         row_number() OVER (PARTITION BY wj.unit_no, wj.line_no, wj.welding_type
                            ORDER BY wj.weld_joint_no) AS rn,
         count(*)     OVER (PARTITION BY wj.unit_no, wj.line_no, wj.welding_type) AS grp_cnt
  FROM weld_manager.weld_joint wj
  WHERE wj.welding_type IS NOT NULL
    AND wj.weld_joint_no IS NOT NULL
    AND NOT EXISTS (SELECT 1 FROM weld_manager.weld_record_item i
                    WHERE i.weld_joint_id = wj.id)
)
SELECT *, row_number() OVER (ORDER BY prio, unit_no, line_no, welding_type, rn) AS gno
FROM avail
WHERE grp_cnt >= 3 AND rn <= 60;

-- ---------- 3. 分配焊工：每组（管线+焊接方式）2~5 名焊工 ----------
CREATE TEMP TABLE tmp_asg ON COMMIT DROP AS
WITH names(nm, idx) AS (VALUES
  ('丁梓峰',0),('姬万宝',1),('王振国',2),('李文博',3),('张海涛',4),
  ('刘建国',5),('陈志强',6),('杨永康',7),('赵明远',8),('孙浩然',9),
  ('周锦程',10),('吴俊杰',11),('徐立新',12),('马晓东',13),('朱振宇',14),
  ('胡安定',15),('郭春生',16),('林昊宇',17),('何伟民',18),('高长胜',19)
)
SELECT s.*,
       (2 + (abs(hashtext(s.line_no || s.welding_type)) % 4))::int            AS k,
       (abs(hashtext(s.line_no || s.welding_type)) % 900)::int                AS wbase,
       ((s.rn - 1) % (2 + (abs(hashtext(s.line_no || s.welding_type)) % 4)))::int AS wi
FROM tmp_src s
WHERE s.gno <= 2000;

-- ---------- 4. 写 weld_record 表头：一条 = 一个焊工在某管线某焊接方式上的作业 ----------
CREATE TEMP TABLE tmp_head ON COMMIT DROP AS
SELECT a.unit_no, a.line_no, a.welding_type, a.wi,
       'SFPW' || lpad((60000 + (a.wbase % 4000) + a.wi * 13)::text, 5, '0') AS welder_no,
       n.nm AS welder_name,
       f.nm AS fitter_name,
       (DATE '2026-08-20' + ((a.wbase + a.wi * 7) % 48)) AS wdate
FROM (SELECT DISTINCT unit_no, line_no, welding_type, wi, wbase FROM tmp_asg) a
JOIN LATERAL (SELECT nm FROM (VALUES
  ('丁梓峰',0),('姬万宝',1),('王振国',2),('李文博',3),('张海涛',4),
  ('刘建国',5),('陈志强',6),('杨永康',7),('赵明远',8),('孙浩然',9),
  ('周锦程',10),('吴俊杰',11),('徐立新',12),('马晓东',13),('朱振宇',14),
  ('胡安定',15),('郭春生',16),('林昊宇',17),('何伟民',18),('高长胜',19)
) t(nm, idx) WHERE idx = ((a.wbase + a.wi * 7) % 20)) n ON true
JOIN LATERAL (SELECT nm FROM (VALUES
  ('丁梓峰',0),('姬万宝',1),('王振国',2),('李文博',3),('张海涛',4),
  ('刘建国',5),('陈志强',6),('杨永康',7),('赵明远',8),('孙浩然',9),
  ('周锦程',10),('吴俊杰',11),('徐立新',12),('马晓东',13),('朱振宇',14),
  ('胡安定',15),('郭春生',16),('林昊宇',17),('何伟民',18),('高长胜',19)
) t(nm, idx) WHERE idx = ((a.wbase + a.wi * 11 + 3) % 20)) f ON true;

INSERT INTO weld_manager.weld_record
  (id, unit_no, line_no, fitter, welder, welder_no, tack_welder,
   alignment_date, welding_date, remark, sort)
SELECT md5(random()::text || clock_timestamp()::text)::uuid,
       h.unit_no, h.line_no, h.fitter_name, h.welder_name,
       jsonb_build_array(h.welder_no)::text, '',
       h.wdate - 3, h.wdate, '【模拟数据 2026-10-11】', 0
FROM tmp_head h;

-- ---------- 5. 写 weld_record_item：2000 行焊口级明细 ----------
INSERT INTO weld_manager.weld_record_item
  (id, record_id, page_no, weld_joint_no, weld_no, welding_position, weld_mark,
   process, inspection_mark, remark, weld_joint_id)
SELECT md5(random()::text || clock_timestamp()::text || a.id)::uuid,
       r.id, a.page_no, a.weld_joint_no, a.weld_no,
       CASE WHEN a.rn % 2 = 0 THEN '1G' ELSE '5G' END,
       a.weld_mark, a.process, '',
       '【模拟数据 2026-10-11】', a.id
FROM tmp_asg a
JOIN weld_manager.weld_record r
  ON  r.unit_no   = a.unit_no
  AND r.line_no   = a.line_no
  AND r.welder_no = jsonb_build_array('SFPW' || lpad((60000 + (a.wbase % 4000) + a.wi * 13)::text, 5, '0'))::text
  AND r.remark    = '【模拟数据 2026-10-11】';

COMMIT;

-- ---------- 6. 结果 ----------
SELECT 'weld_record' AS tbl, count(*) FROM weld_manager.weld_record
UNION ALL SELECT 'weld_record_item', count(*) FROM weld_manager.weld_record_item
UNION ALL SELECT '  ↳ 其中模拟行', count(*) FROM weld_manager.weld_record WHERE remark='【模拟数据 2026-10-11】'
UNION ALL SELECT '  ↳ 其中模拟行', count(*) FROM weld_manager.weld_record_item WHERE remark='【模拟数据 2026-10-11】';
