# -*- coding: utf-8 -*-
"""工序标识仍未更新（下一环）：afterSubmitSuccess 的 weld_record_sync 工作流把 weld_joint.process 覆盖成 src.process，
而 weld_record_item.process 是 NULL（原公式里空也被写进去）。
- fn_set_weld_joint_process_on_record 同时把本行 weld_record_item.process 置「已焊接」；
- weld_record_sync SQL 的 process 改为 COALESCE(NULLIF(src.process,''), '已焊接')，不会把空盖回去；
- weld_record_sync_process 工作流里的旧码 WD/RR/RU 改为汉字；
- weld_pick_candidates 数据源里的 process='WD' 判断改为 '已焊接'；
- 回填已录入明细的 NULL process 与对应 weld_joint.process。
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
    UPDATE weld_manager.weld_record_item
       SET process = '已焊接'
     WHERE id = NEW.id
       AND (process IS NULL OR process = '');
  END IF;
  RETURN NEW;
END;
$function$;
"""


def patch_sql_sync(sql: str) -> str:
    a = '    process = src.process'
    b = "    process = COALESCE(NULLIF(src.process, ''), '已焊接')"
    c = '       OR wj.process IS DISTINCT FROM src.process);'
    d = "       OR wj.process IS DISTINCT FROM COALESCE(NULLIF(src.process, ''), '已焊接'));"
    assert sql.count(a) == 1 and sql.count(c) == 1, (sql.count(a), sql.count(c))
    return sql.replace(a, b).replace(c, d)


def patch_sql_sync_process(sql: str) -> str:
    assert sql.count("THEN 'WD'") == 1 and sql.count("WHEN j.process = 'RR' THEN 'RU'") == 1
    return sql.replace("THEN 'WD'", "THEN '已焊接'").replace(
        "WHEN j.process = 'RR' THEN 'RU'", "WHEN j.process = '待返修' THEN '返修未检'"
    )


def patch_json(text, fn, code):
    j = json.loads(text)
    n = 0
    for node in j.get('nodes', []):
        data = node.get('data') or {}
        sql = data.get('sql')
        if isinstance(sql, str) and 'weld_joint' in sql and 'process' in sql:
            new = fn(sql)
            data['sql'] = new
            n += 1
    assert n >= 1, (code, n)
    return j


async def main():
    conn = await asyncpg.connect(DSN)
    try:
        async with conn.transaction():
            await conn.execute(SET_FN)
            x1 = await conn.execute("UPDATE weld_manager.weld_record_item SET process='已焊接' WHERE (process IS NULL OR process='') AND weld_joint_id IS NOT NULL")
            x2 = await conn.execute("UPDATE weld_manager.weld_joint j SET process='已焊接' WHERE (j.process IS NULL OR j.process='') AND EXISTS (SELECT 1 FROM weld_manager.weld_record_item i WHERE i.weld_joint_id=j.id)")
            print('backfill item/joint:', x1, x2)

            rows = await conn.fetch("select id, code, definition::text as d, published_definition::text as p from ai_workflow where code in ('weld_record_sync','weld_record_sync_process')")
            for r in rows:
                code = r['code']
                fn = patch_sql_sync if code == 'weld_record_sync' else patch_sql_sync_process
                d = patch_json(r['d'], fn, code)
                p = patch_json(r['p'], fn, code) if r['p'] else None
                await conn.execute("update ai_workflow set definition=$1::json, published_definition=$2::json where id=$3",
                                   json.dumps(d, ensure_ascii=False), json.dumps(p, ensure_ascii=False) if p else None, r['id'])
                print('patched workflow', code)
                if code == 'weld_record_sync':
                    # same old sql was snapshotted as version 1 in ai_workflow_version
                    v = await conn.fetchval("select definition::text from ai_workflow_version where workflow_id=$1 and version=1", r['id'])
                    if v:
                        vj = patch_json(v, patch_sql_sync, code)
                        await conn.execute("update ai_workflow_version set definition=$1::json where workflow_id=$2 and version=1", json.dumps(vj, ensure_ascii=False), r['id'])
                        print('patched workflow_version 1')
                if code == 'weld_record_sync_process':
                    await conn.execute("update ai_workflow set description=$1 where id=$2", 'weld_record submit -> sync weld_joint.process (空→已焊接, 待返修→返修未检)', r['id'])

            # weld_pick_candidates data source: old code WD -> 已焊接
            sql = await conn.fetchval("select sql_content from core_data_source where code='weld_pick_candidates'")
            n = sql.count("'WD'")
            print('weld_pick_candidates WD occurrences:', n)
            assert n > 0
            await conn.execute("update core_data_source set sql_content=$1 where code='weld_pick_candidates'", sql.replace("'WD'", "'已焊接'"))

        print('after joint:', await conn.fetch("select process,count(*) as n from weld_manager.weld_joint group by process order by n desc limit 5"))
        print('after item:', await conn.fetch("select process,count(*) as n from weld_manager.weld_record_item group by process order by n desc limit 8"))
    finally:
        await conn.close()


asyncio.run(main())
