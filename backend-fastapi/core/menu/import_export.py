#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""菜单 JSON 导入/导出"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.menu.model import Menu
from core.menu.service import MenuService

logger = logging.getLogger(__name__)


class MenuImportExportException(Exception):
    pass


MENU_EXPORT_FIELDS = [
    "name", "title", "authCode", "path", "type", "component", "redirect",
    "activePath", "query", "noBasicLayout", "icon", "activeIcon", "order",
    "hideInMenu", "hideChildrenInMenu", "hideInBreadcrumb", "hideInTab",
    "affixTab", "affixTabOrder", "keepAlive", "maxNumOfOpenTab", "fullPathKey",
    "link", "iframeSrc", "openInNewWindow", "badge", "badgeType", "badgeVariants",
    "sort",
]


def _menu_to_export_dict(menu: Menu, parent_name: Optional[str]) -> dict:
    data = {field: getattr(menu, field, None) for field in MENU_EXPORT_FIELDS}
    data["parent_name"] = parent_name
    return data


async def export_menus_by_application(db: AsyncSession, application_id: str) -> List[dict]:
    result = await db.execute(
        select(Menu).where(
            Menu.application_id == application_id,
            Menu.is_deleted == False,  # noqa: E712
        ).order_by(Menu.order, Menu.sort)
    )
    menus = list(result.scalars().all())
    id_to_name = {m.id: m.name for m in menus}
    return [
        _menu_to_export_dict(m, id_to_name.get(m.parent_id) if m.parent_id else None)
        for m in menus
    ]


async def check_import_menus(
    db: AsyncSession,
    menus: List[dict],
    application_id: str,
) -> Dict[str, Any]:
    conflicts = []
    for item in menus:
        name = item.get("name")
        if not name:
            continue
        exists = await MenuService.check_name_exists(
            db, name, application_id=application_id
        )
        if exists:
            conflicts.append(name)
    return {
        "conflict_names": conflicts,
        "can_import": len(conflicts) == 0,
    }


async def import_menus(
    db: AsyncSession,
    menus: List[dict],
    application_id: str,
    mode: str = "create_new",
) -> List[Menu]:
    """两轮写入：先创建节点，再回填 parent_id"""
    if not menus:
        return []

    conflict_names: List[str] = []
    if mode in ("merge", "create_new"):
        check = await check_import_menus(db, menus, application_id)
        conflict_names = list(check.get("conflict_names") or [])
        if conflict_names:
            logger.info("菜单合并/新建模式跳过冲突: %s", conflict_names)
            menus = [m for m in menus if m.get("name") not in conflict_names]

    name_to_id: Dict[str, str] = {}
    created: List[Menu] = []

    from app.base_service import BaseService

    # 冲突父菜单已存在于目标应用：预填 name→id，避免子节点断亲
    for conflict_name in conflict_names:
        existing = await db.execute(
            select(Menu).where(
                Menu.application_id == application_id,
                Menu.name == conflict_name,
                Menu.is_deleted == False,  # noqa: E712
            )
        )
        row = existing.scalar_one_or_none()
        if row:
            name_to_id[conflict_name] = row.id

    # Round 1
    valid_items = []
    for item in menus:
        name = item.get("name")
        if not name:
            continue
        valid_items.append(item)
        menu = Menu(
            application_id=application_id,
            is_system=False,
            parent_id=None,
            name=name,
            title=item.get("title"),
            authCode=item.get("authCode"),
            path=item.get("path") or "/",
            type=item.get("type") or "catalog",
            component=item.get("component"),
            redirect=item.get("redirect"),
            activePath=item.get("activePath"),
            query=item.get("query"),
            noBasicLayout=item.get("noBasicLayout") or False,
            icon=item.get("icon"),
            activeIcon=item.get("activeIcon"),
            order=item.get("order") or 0,
            hideInMenu=item.get("hideInMenu") or False,
            hideChildrenInMenu=item.get("hideChildrenInMenu") or False,
            hideInBreadcrumb=item.get("hideInBreadcrumb") or False,
            hideInTab=item.get("hideInTab") or False,
            affixTab=item.get("affixTab") or False,
            affixTabOrder=item.get("affixTabOrder"),
            keepAlive=item.get("keepAlive") or False,
            maxNumOfOpenTab=item.get("maxNumOfOpenTab"),
            fullPathKey=item.get("fullPathKey") if item.get("fullPathKey") is not None else True,
            link=item.get("link"),
            iframeSrc=item.get("iframeSrc"),
            openInNewWindow=item.get("openInNewWindow") or False,
            badge=item.get("badge"),
            badgeType=item.get("badgeType"),
            badgeVariants=item.get("badgeVariants"),
            sort=item.get("sort") or 0,
        )
        BaseService.apply_create_audit_fields(menu)
        db.add(menu)
        await db.flush()
        name_to_id[name] = menu.id
        created.append(menu)

    # Round 2: parent_id
    for item, menu in zip(valid_items, created):
        parent_name = item.get("parent_name")
        if parent_name and parent_name in name_to_id:
            menu.parent_id = name_to_id[parent_name]

    await db.flush()
    logger.info("菜单导入成功: %d 条", len(created))
    return created
