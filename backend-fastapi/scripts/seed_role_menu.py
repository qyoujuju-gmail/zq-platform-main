# -*- coding: utf-8 -*-
"""
seed_role_menu.py - 角色-菜单初始化脚本（幂等）

【背景】
  首次部署时 entrypoint 用 loaddata.py 导入 db_init.json（菜单/角色/用户）。
  但 core_role_menu 是 SQLAlchemy 的 Table（关联表），不是可独立导入的 ORM 模型类，
  loaddata.py 的 model_map（Base.registry.mappers）无法写入它。
  因此「角色-菜单分配」属于运行时状态，db_init.json 里没有。

【何时执行】
  backend entrypoint 在 loaddata.py 导入完成后自动调用（仅当全新数据库 USER_COUNT=0）。
  也可手动执行：  docker exec zq-platform-backend python scripts/seed_role_menu.py

【匹配方式】role.code + menu.path —— 两者都是稳定业务标识，不依赖运行时自增 id
【幂等性】  ON CONFLICT DO NOTHING，可重复执行
【安全性】  若某角色/菜单不存在，JOIN 自然跳过；只处理 is_deleted=false
【注意】    '/moniter/redis' 是菜单表历史遗留拼写，需按原样匹配

【为什么用单条 INSERT...SELECT 而非逐条循环】
  一条语句原子完成，且 JOIN 天然过滤掉库中不存在的角色/菜单；
  ON CONFLICT DO NOTHING 支持幂等重跑；rowcount 返回本次真正新插入的条数。
"""
import asyncio
import sys
from pathlib import Path
from typing import Dict, List

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal

# 规范的角色-菜单映射： role.code -> [menu.path, ...]
ROLE_MENU_MAPPING: Dict[str, List[str]] = {
    'admin': [
        '/ai-platform/workflow',
        '/application',
        '/chat',
        '/core',
        '/core/ui-config',
        '/data-center',
        '/database',
        '/database/rdbms',
        '/database/redis',
        '/datasource',
        '/form-manager',
        '/log',
        '/log/login-log',
        '/log/operation-log',
        '/logic-engine',
        '/logic-engine/workflow-runs',
        '/message',
        '/message/announcement',
        '/message/announcement-list',
        '/message/list',
        '/moniter/redis',
        '/monitor',
        '/monitor/database',
        '/monitor/server',
        '/online-development',
        '/online-development/db-connection',
        '/online/page',
        '/page-render/erp_dashboard',
        '/page-render/main_home',
        '/system-config',
        '/system/dept',
        '/system/menu',
        '/system/new-permission',
        '/system/post',
        '/system/role',
        '/system/user',
        '/tool',
        '/tool/dict',
        '/tool/file',
        '/tool/region',
        '/tool/schedule',
        '/user-center',
        '/user-center/',
        '/user-center/org-node',
    ],
    'employee': [
        '/online-development',
    ],
}


async def seed_role_menu(session: AsyncSession) -> int:
    """按 role.code + menu.path 幂等写入 core_role_menu，返回本次新插入条数。"""
    rows = [(code, path) for code, paths in ROLE_MENU_MAPPING.items() for path in paths]
    if not rows:
        return 0

    values = ', '.join(f'(:code_{i}, :path_{i})' for i in range(len(rows)))
    params: Dict[str, str] = {}
    for i, (code, path) in enumerate(rows):
        params[f'code_{i}'] = code
        params[f'path_{i}'] = path

    sql = text(
        'INSERT INTO core_role_menu (role_id, menu_id) '
        'SELECT r.id, m.id '
        'FROM (VALUES ' + values + ') AS mapping(role_code, path) '
        'JOIN core_role r ON r.code = mapping.role_code '
        'JOIN core_menu m ON m.path = mapping.path '
        'WHERE m.is_deleted = false '
        'ON CONFLICT (role_id, menu_id) DO NOTHING'
    )

    result = await session.execute(sql, params)
    await session.commit()
    inserted = result.rowcount if result.rowcount is not None and result.rowcount >= 0 else 0
    return inserted or 0


async def main():
    async with AsyncSessionLocal() as session:
        inserted_count = await seed_role_menu(session)
    print(f'角色-菜单初始化完成，新增 {inserted_count} 条（admin=44 / employee=1）')


if __name__ == '__main__':
    asyncio.run(main())
