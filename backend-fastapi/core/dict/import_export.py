#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""字典 JSON 导入/导出"""
from __future__ import annotations

import logging
from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.dict.model import Dict
from core.dict.service import DictService
from core.dict_item.model import DictItem

logger = logging.getLogger(__name__)


class DictImportExportException(Exception):
    pass


async def _load_dict_items(db: AsyncSession, dict_id: str) -> List[dict]:
    result = await db.execute(
        select(DictItem).where(
            DictItem.dict_id == dict_id,
            DictItem.is_deleted == False,  # noqa: E712
        ).order_by(DictItem.sort)
    )
    items = []
    for row in result.scalars().all():
        items.append({
            "label": row.label or "",
            "value": row.value or "",
            "icon": row.icon or "",
            "status": row.status if row.status is not None else True,
            "remark": row.remark or "",
            "sort": row.sort or 0,
        })
    return items


async def export_config(db: AsyncSession, dict_id: str) -> Dict[str, Any]:
    row = await DictService.get_by_id(db, dict_id)
    if not row:
        raise DictImportExportException("字典不存在")
    return {
        "name": row.name,
        "code": row.code,
        "status": row.status if row.status is not None else True,
        "remark": row.remark or "",
        "is_global": row.is_global or False,
        "items": await _load_dict_items(db, row.id),
    }


async def check_import(db: AsyncSession, code: str) -> Dict[str, Any]:
    code_exists = False
    if code:
        result = await db.execute(
            select(Dict.id).where(
                Dict.code == code,
                Dict.is_deleted == False,  # noqa: E712
            )
        )
        code_exists = result.scalar_one_or_none() is not None
    return {
        "code_exists": code_exists,
        "can_import": not code_exists,
    }


async def import_config(db: AsyncSession, data: Dict[str, Any]) -> Dict:
    code = (data.get("code") or "").strip()
    if not code or not data.get("name"):
        raise DictImportExportException("缺少必要字段: name 或 code")

    existing = await db.execute(
        select(Dict).where(Dict.code == code, Dict.is_deleted == False)  # noqa: E712
    )
    if existing.scalar_one_or_none():
        raise DictImportExportException(f"字典编码已存在: {code}")

    dict_row = Dict(
        application_id=data.get("application_id"),
        name=data["name"],
        code=code,
        status=data.get("status", True),
        remark=data.get("remark") or "",
        is_global=data.get("is_global", False),
    )
    from app.base_service import BaseService
    BaseService.apply_create_audit_fields(dict_row)
    db.add(dict_row)
    await db.flush()

    for item_data in data.get("items") or []:
        item = DictItem(
            dict_id=dict_row.id,
            label=item_data.get("label") or "",
            value=item_data.get("value") or "",
            icon=item_data.get("icon") or "",
            status=item_data.get("status", True),
            remark=item_data.get("remark") or "",
            sort=item_data.get("sort", 0),
        )
        BaseService.apply_create_audit_fields(item)
        db.add(item)

    await db.flush()
    await db.refresh(dict_row)
    logger.info("字典导入成功: %s", dict_row.code)
    return dict_row
