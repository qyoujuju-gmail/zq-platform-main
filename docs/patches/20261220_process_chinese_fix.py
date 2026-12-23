# -*- coding: utf-8 -*-
"""工序字典改为汉字（待返修/已焊接/返修未检/未检/已检合格）后的联动修复：
- 触发器写/认「已焊接」，不再用不在字典里的 G；
- weld_joint.process、weld_record_item.process 旧代码 WD/G 等映射到汉字；
- weld_process_data.process 校验规则原 ^.{0,2}$ 放不下汉字，改为 20 字。
"""
import asyncio
import json

import asyncpg

DSN = 'postgresql://postgres:zqplatform@127.0.0.1:5432/zq_platform'

SET_FN = r"""
CREATE OR REPLACE FUNCTION weld_manager.fn_set_weld_joint_process_on_record()
  RETURNS trigger LANGUAGE plpgsql AS $function$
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
"""

RESET_FN = r"""
CREATE OR REPLACE FUNCTION weld_manager.fn_reset_weld_joint_process_on_del()
  RETURNS trigger LANGUAGE plpgsql AS $function$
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
"""

MAP = """
CASE process
  WHEN 'RR' THEN '待返修'
  WHEN 'WD' THEN '已焊接'
  WHEN 'RU' THEN '返修未检'
  WHEN 'PD' THEN '未检'
  WHEN 'OK' THEN '已检合格'
  WHEN 'G'  THEN '已焊接'
  ELSE process
END
"""


async def main():
    conn = await asyncpg.connect(DSN)
    try:
        async with conn.transaction():
            # weld_joint.process 被两个视图依赖，PostgreSQL 不允许直接改类型；
            # 先保存定义 → drop 两个视图 → 改 varchar(20) → 原样重建。
            views = await conn.fetch("""
              select distinct v.oid, v.relname, pg_get_viewdef(v.oid, true) as definition
              from pg_depend d
              join pg_rewrite rw on rw.oid=d.objid
              join pg_class v on v.oid=rw.ev_class
              join pg_namespace ns on ns.oid=v.relnamespace
              where d.refobjid='weld_manager.weld_joint'::regclass
                and ns.nspname='weld_manager'
                and d.refobjsubid=(select attnum from pg_attribute where attrelid='weld_manager.weld_joint'::regclass and attname='process')
              order by v.relname
            """)
            print('views depending on weld_joint.process:', [v['relname'] for v in views])
            for v in views:
                await conn.execute(f"DROP VIEW weld_manager.{v['relname']}")

            # 字典改成汉字后值最长 4 字；weld_joint.process 原 varchar(2) 放不下（weld_record_item 已是 20）
            await conn.execute("ALTER TABLE weld_manager.weld_joint ALTER COLUMN process TYPE varchar(20)")
            for v in views:
                await conn.execute(f"CREATE VIEW weld_manager.{v['relname']} AS {v['definition']}")

            await conn.execute(SET_FN)
            await conn.execute(RESET_FN)
            j = await conn.execute(f"UPDATE weld_manager.weld_joint SET process = {MAP} WHERE process IN ('RR','WD','RU','PD','OK','G')")
            i = await conn.execute(f"UPDATE weld_manager.weld_record_item SET process = {MAP} WHERE process IN ('RR','WD','RU','PD','OK','G')")
            print('mapped weld_joint:', j, 'weld_record_item:', i)

            fc_text = await conn.fetchval("select form_config::text from public.form_meta where code='weld_process_data'")
            fc = json.loads(fc_text)
            def walk(x):
                if isinstance(x, dict):
                    if x.get('field') == 'process':
                        old = x.get('regList')
                        x['regList'] = [{'message': '最多输入 20 个字符', 'pattern': '^.{0,20}$'}]
                        print('process regList old -> new:', old)
                    for v in x.values():
                        if isinstance(v, (dict, list)):
                            walk(v)
                elif isinstance(x, list):
                    for v in x:
                        walk(v)
            walk(fc.get('items') or [])
            # 表结构元数据里 process 的 maxLength 同步从 2 放宽到 20（若存在）
            for tc in (fc.get('tableConfigs') or []):
                for fld in (tc.get('fields') or []):
                    if fld.get('name') == 'process' and fld.get('maxLength') == 2:
                        fld['maxLength'] = 20
            await conn.execute("update public.form_meta set form_config=$1::jsonb where code='weld_process_data'", json.dumps(fc, ensure_ascii=False))

        print('after weld_joint:', await conn.fetch("select process,count(*) as n from weld_manager.weld_joint group by process order by n desc limit 8"))
        print('after weld_record_item:', await conn.fetch("select process,count(*) as n from weld_manager.weld_record_item group by process order by n desc limit 8"))
    finally:
        await conn.close()


asyncio.run(main())
