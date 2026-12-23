# -*- coding: utf-8 -*-
"""pipe_material_base 表单的「材质」列显示成「名称」列的值（管子）。原因：
通用列表渲染 resolveListCellDisplayValue(row, cell, col) 在没有 col.displayField 时，
会优先取 row[`${col.field}_name`] 作为显示值；本表恰好真实存在 material_name 列（名称），
所以 field=material 的列被 material_name 覆盖。DB/接口返回的 material 值是对的（A312 TP316L）。
修复：在 list_config 和 views_config 的 material 列上显式 displayField='material'，阻止回退。
"""
import asyncio
import json

import asyncpg

DSN = 'postgresql://postgres:zqplatform@127.0.0.1:5432/zq_platform'


async def main():
    conn = await asyncpg.connect(DSN)
    try:
        async with conn.transaction():
            row = await conn.fetchrow("select id, list_config::text as lc, views_config::text as vc from form_meta where code='pipe_material_base'")
            lc = json.loads(row['lc']); vc = json.loads(row['vc'])
            hit = 0
            for c in lc.get('columns', []):
                if c.get('field') == 'material':
                    c['displayField'] = 'material'
                    hit += 1
            for v in vc.get('views', []):
                for c in (v.get('config') or {}).get('columns', []):
                    if c.get('field') == 'material':
                        c['displayField'] = 'material'
                        hit += 1
            print('patched material columns:', hit)
            assert hit == 2
            await conn.execute("update form_meta set list_config=$1::json, views_config=$2::json, sys_update_datetime=now() where id=$3",
                               json.dumps(lc, ensure_ascii=False), json.dumps(vc, ensure_ascii=False), row['id'])
    finally:
        await conn.close()


asyncio.run(main())
