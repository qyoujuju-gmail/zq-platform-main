-- 平台用户(core_user) → 人员信息表(person_info) 同步触发器
-- 依赖平台基础表 public.core_user 已存在；在平台初始化后执行。
-- 逻辑：
--   1) 用户新增/更新(name,mobile,title,is_deleted 变化) → 同步 person_info：name←name、phone←mobile、work_type←title；无匹配人员且 title 非空且未删除则自动新增（id_card 用占位“待补录-<user.id前16位>”）
--   2) 用户软删除(is_deleted=true)或硬删除 → 不删除 person_info，只置 is_valid=false；恢复 is_deleted=false → is_valid=true
--   3) 与登录/最后登录时间等无关字段更新不处理
-- 回填说明：本包 weld_manager 数据中已包含 2026-12-20 回填的 19 个有职位但原缺人员信息的用户（person_info 共 101 条）。

CREATE OR REPLACE FUNCTION weld_manager.fn_sync_person_from_user()
 RETURNS trigger
 LANGUAGE plpgsql
AS $function$
DECLARE
  v_person_id varchar;
  v_old_phone text;
  v_new_phone text;
  v_title text;
  v_placeholder text;
  v_name_changed boolean := false;
  v_mobile_changed boolean := false;
  v_title_changed boolean := false;
  v_restored boolean := false;
BEGIN
  IF TG_OP = 'DELETE' THEN
    v_old_phone := btrim(COALESCE(OLD.mobile, ''));
    UPDATE weld_manager.person_info
       SET is_valid = false, sys_update_datetime = now()
     WHERE (v_old_phone <> '' AND btrim(COALESCE(phone, '')) = v_old_phone)
        OR id_card = left('待补录-' || OLD.id, 20);
    RETURN OLD;
  END IF;

  IF TG_OP = 'UPDATE' THEN
    IF NEW.name IS NOT DISTINCT FROM OLD.name
       AND NEW.mobile IS NOT DISTINCT FROM OLD.mobile
       AND NEW.title IS NOT DISTINCT FROM OLD.title
       AND NEW.is_deleted IS NOT DISTINCT FROM OLD.is_deleted THEN
      RETURN NEW;
    END IF;
    v_old_phone := btrim(COALESCE(OLD.mobile, ''));
    v_name_changed := NEW.name IS DISTINCT FROM OLD.name;
    v_mobile_changed := NEW.mobile IS DISTINCT FROM OLD.mobile;
    v_title_changed := NEW.title IS DISTINCT FROM OLD.title;
    v_restored := COALESCE(OLD.is_deleted, false) AND NOT COALESCE(NEW.is_deleted, false);
  ELSE
    v_old_phone := '';
    v_name_changed := true;
    v_mobile_changed := true;
    v_title_changed := true;
  END IF;

  v_new_phone := btrim(COALESCE(NEW.mobile, ''));
  v_title := NULLIF(btrim(COALESCE(NEW.title, '')), '');
  v_placeholder := left('待补录-' || NEW.id, 20);

  IF v_old_phone <> '' THEN
    SELECT id INTO v_person_id FROM weld_manager.person_info
     WHERE btrim(COALESCE(phone, '')) = v_old_phone
     ORDER BY sys_create_datetime NULLS LAST, id LIMIT 1;
  END IF;
  IF v_person_id IS NULL AND v_new_phone <> '' THEN
    SELECT id INTO v_person_id FROM weld_manager.person_info
     WHERE btrim(COALESCE(phone, '')) = v_new_phone
     ORDER BY sys_create_datetime NULLS LAST, id LIMIT 1;
  END IF;
  IF v_person_id IS NULL THEN
    SELECT id INTO v_person_id FROM weld_manager.person_info WHERE id_card = v_placeholder LIMIT 1;
  END IF;

  IF v_person_id IS NOT NULL THEN
    UPDATE weld_manager.person_info p
       SET name = CASE WHEN v_name_changed THEN NEW.name ELSE p.name END,
           phone = CASE WHEN v_mobile_changed AND v_new_phone <> '' THEN NEW.mobile ELSE p.phone END,
           work_type = CASE WHEN v_title_changed THEN v_title ELSE p.work_type END,
           is_valid = CASE
                        WHEN COALESCE(NEW.is_deleted, false) THEN false
                        WHEN v_restored THEN true
                        ELSE p.is_valid
                      END,
           sys_update_datetime = now(),
           sys_modifier_id = 'core_user_sync'
     WHERE p.id = v_person_id;
  ELSIF NOT COALESCE(NEW.is_deleted, false) AND v_title IS NOT NULL THEN
    INSERT INTO weld_manager.person_info
      (id, sort, sys_create_datetime, sys_update_datetime, sys_creator_id, sys_modifier_id,
       name, id_card, id_card_valid_forever, phone, work_type, is_valid)
    VALUES (substr(replace(gen_random_uuid()::text, '-', ''), 1, 21), 0, now(), now(),
            'core_user_sync', 'core_user_sync',
            NEW.name, v_placeholder, false, NULLIF(v_new_phone, ''), v_title, true);
  END IF;
  RETURN NEW;
END;
$function$;

DROP TRIGGER IF EXISTS trg_core_user_sync_person ON public.core_user;
CREATE TRIGGER trg_core_user_sync_person
AFTER INSERT OR UPDATE OR DELETE ON public.core_user
FOR EACH ROW EXECUTE FUNCTION weld_manager.fn_sync_person_from_user();
