#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""批量解析文件创建者/修改者显示名"""
from typing import Dict, Iterable, List, Optional, Set

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.user.model import User


def collect_user_ids(items: Iterable) -> List[str]:
    """从文件记录中收集创建者/修改者 ID。"""
    ids: Set[str] = set()
    for item in items:
        creator_id = getattr(item, "sys_creator_id", None)
        if creator_id:
            ids.add(creator_id)
        modifier_id = getattr(item, "sys_modifier_id", None)
        if modifier_id:
            ids.add(modifier_id)
    return list(ids)


async def batch_user_display_names(
    db: AsyncSession,
    user_ids: Optional[Iterable[str]] = None,
) -> Dict[str, str]:
    """
    批量获取用户显示名。
    优先真实姓名 name，其次 username。
    """
    ids = [uid for uid in (user_ids or []) if uid]
    if not ids:
        return {}

    result = await db.execute(
        select(User.id, User.name, User.username).where(
            User.id.in_(ids),
            User.is_deleted == False,  # noqa: E712
        )
    )
    name_map: Dict[str, str] = {}
    for user_id, name, username in result.all():
        display = (name or "").strip() or (username or "").strip()
        if display:
            name_map[user_id] = display
    return name_map
