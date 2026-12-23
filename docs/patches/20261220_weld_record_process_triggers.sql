-- 2026-12-20 修复：焊接记录录入后焊口仍可选（后台 G 工序占位规则触发器丢失）
-- 注：用户随后把 Process 字典改成汉字，占位值 G 已改成「已焊接」；列宽/依赖视图/校验规则/存量映射见 20261220_process_chinese_fix.py
-- 依据：原 §021 设计 — 插入 weld_record_item 后把 weld_joint.process 置 '已焊接'（卡片灰显、防重复选），删除且无记录时重置 NULL。
-- 新版 DB 中函数仍在，但两个 trigger 丢失。这里重建 trigger（补充 UPDATE weld_joint_id 的处理），并回填已在记录中的空 process。

BEGIN;

CREATE OR REPLACE FUNCTION weld_manager.fn_set_weld_joint_process_on_record()
  RETURNS trigger
  LANGUAGE plpgsql
AS $function$
BEGIN
  IF NEW.weld_joint_id IS NOT NULL THEN
    UPDATE weld_manager.weld_joint
       SET process = '已焊接'
     WHERE id = NEW.weld_joint_id
       AND (process IS NULL OR process = '');
  END IF;
  RETURN NEW;
END;
$function$;

CREATE OR REPLACE FUNCTION weld_manager.fn_reset_weld_joint_process_on_del()
  RETURNS trigger
  LANGUAGE plpgsql
AS $function$
BEGIN
  IF OLD.weld_joint_id IS NOT NULL THEN
    IF NOT EXISTS (
      SELECT 1 FROM weld_manager.weld_record_item wri
       WHERE wri.weld_joint_id = OLD.weld_joint_id
    ) THEN
      UPDATE weld_manager.weld_joint
         SET process = NULL
       WHERE id = OLD.weld_joint_id
         AND process = '已焊接';
    END IF;
  END IF;
  RETURN OLD;
END;
$function$;

DROP TRIGGER IF EXISTS trg_weld_record_item_set_process ON weld_manager.weld_record_item;
CREATE TRIGGER trg_weld_record_item_set_process
  AFTER INSERT OR UPDATE OF weld_joint_id ON weld_manager.weld_record_item
  FOR EACH ROW EXECUTE FUNCTION weld_manager.fn_set_weld_joint_process_on_record();

DROP TRIGGER IF EXISTS trg_weld_record_item_reset_process ON weld_manager.weld_record_item;
CREATE TRIGGER trg_weld_record_item_reset_process
  AFTER DELETE OR UPDATE OF weld_joint_id ON weld_manager.weld_record_item
  FOR EACH ROW EXECUTE FUNCTION weld_manager.fn_reset_weld_joint_process_on_del();

-- 回填：已有焊接明细指向的焊口，process 为空 → '已焊接'（与上面的 set 触发器同口径；不动已有 WD/RR 等）
UPDATE weld_manager.weld_joint j
   SET process = '已焊接'
 WHERE (j.process IS NULL OR j.process = '')
   AND EXISTS (
     SELECT 1 FROM weld_manager.weld_record_item i
      WHERE i.weld_joint_id = j.id
   );

COMMIT;
