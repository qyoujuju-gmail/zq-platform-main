#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""字典项 Excel 导入/导出（按单个字典）"""
from __future__ import annotations

from io import BytesIO
from typing import Any, Dict, List

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.base_service import BaseService
from core.dict.service import DictService
from core.dict_item.model import DictItem
from utils.excel import ExcelHandler

ITEM_SHEET_NAME = "字典项"

ITEM_COLUMNS = {
    "label": "显示名称",
    "value": "实际值",
    "status": "状态",
    "sort": "排序",
    "remark": "备注",
}


def _parse_bool(value: Any, default: bool = True) -> bool:
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    return text in ("启用", "是", "true", "1", "yes", "y")


def _parse_sort(value: Any) -> int:
    if value is None or value == "":
        return 0
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return 0


def _item_export_row(item: DictItem) -> Dict[str, Any]:
    return {
        "label": item.label or "",
        "value": item.value or "",
        "status": "启用" if item.status else "禁用",
        "sort": item.sort or 0,
        "remark": item.remark or "",
    }


async def _soft_delete_dict_items(db: AsyncSession, dict_id: str) -> None:
    await db.execute(
        update(DictItem)
        .where(
            DictItem.dict_id == dict_id,
            DictItem.is_deleted == False,  # noqa: E712
        )
        .values(is_deleted=True)
    )


async def export_dict_items_to_excel(db: AsyncSession, dict_id: str) -> BytesIO:
    """导出指定字典的字典项"""
    dict_obj = await DictService.get_by_id(db, dict_id)
    if not dict_obj:
        raise ValueError("字典不存在")

    result = await db.execute(
        select(DictItem).where(
            DictItem.dict_id == dict_id,
            DictItem.is_deleted == False,  # noqa: E712
        ).order_by(DictItem.sort, DictItem.sys_create_datetime)
    )
    rows = [_item_export_row(item) for item in result.scalars().all()]
    return ExcelHandler.export_to_excel(rows, ITEM_COLUMNS, ITEM_SHEET_NAME)


def get_import_template() -> BytesIO:
    """生成字典项导入模板"""
    return ExcelHandler.export_to_excel([], ITEM_COLUMNS, ITEM_SHEET_NAME)


async def import_dict_items_from_excel(
    db: AsyncSession,
    dict_id: str,
    file_content: bytes,
    conflict_mode: str = "append",
) -> Dict[str, int]:
    """
    向指定字典导入字典项
    conflict_mode: append（追加，跳过重复值）| overwrite（覆盖全部字典项）
    """
    dict_obj = await DictService.get_by_id(db, dict_id)
    if not dict_obj:
        raise ValueError("字典不存在")

    rows = ExcelHandler.import_from_sheet(
        file_content, ITEM_COLUMNS, sheet_name=ITEM_SHEET_NAME
    )

    stats = {"success": 0, "skip": 0, "fail": 0}

    existing_values: set[str] = set()
    if conflict_mode == "overwrite":
        await _soft_delete_dict_items(db, dict_id)
    else:
        result = await db.execute(
            select(DictItem.value).where(
                DictItem.dict_id == dict_id,
                DictItem.is_deleted == False,  # noqa: E712
            )
        )
        existing_values = {
            str(row).strip()
            for row in result.scalars().all()
            if row is not None and str(row).strip()
        }

    for row in rows:
        label = row.get("label")
        value = row.get("value")
        if (label is None or str(label).strip() == "") and (
            value is None or str(value).strip() == ""
        ):
            stats["fail"] += 1
            continue

        value_str = str(value).strip() if value is not None else ""
        if conflict_mode != "overwrite" and value_str and value_str in existing_values:
            stats["skip"] += 1
            continue

        item = DictItem(
            dict_id=dict_id,
            label=str(label).strip() if label is not None else "",
            value=value_str,
            status=_parse_bool(row.get("status"), True),
            sort=_parse_sort(row.get("sort")),
            remark=str(row.get("remark") or ""),
        )
        BaseService.apply_create_audit_fields(item)
        db.add(item)
        if value_str:
            existing_values.add(value_str)
        stats["success"] += 1

    await db.commit()
    return stats
