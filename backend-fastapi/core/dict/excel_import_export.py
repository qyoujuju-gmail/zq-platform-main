#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""字典 Excel 导入/导出（字典 + 字典项双 Sheet）"""
from __future__ import annotations

from io import BytesIO
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.base_service import BaseService
from core.dict.model import Dict
from core.dict_item.model import DictItem
from utils.excel import ExcelHandler

DICT_SHEET_NAME = "字典"
ITEM_SHEET_NAME = "字典项"

DICT_COLUMNS = {
    "name": "字典名称",
    "code": "字典编码",
    "status": "状态",
    "is_global": "是否全局",
    "remark": "备注",
}

ITEM_COLUMNS = {
    "dict_code": "字典编码",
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
    return text in ("启用", "是", "全局", "true", "1", "yes", "y")


def _parse_sort(value: Any) -> int:
    if value is None or value == "":
        return 0
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return 0


def _dict_export_row(item: Dict) -> Dict[str, Any]:
    return {
        "name": item.name,
        "code": item.code,
        "status": "启用" if item.status else "禁用",
        "is_global": "是" if item.is_global else "否",
        "remark": item.remark or "",
    }


async def _get_export_dicts(
    db: AsyncSession,
    application_id: Optional[str] = None,
) -> List[Dict]:
    filters = [Dict.is_deleted == False]  # noqa: E712
    if application_id:
        filters.append(or_(
            Dict.application_id == application_id,
            Dict.is_global == True,  # noqa: E712
        ))
    else:
        filters.append(or_(
            Dict.application_id.is_(None),
            Dict.is_global == True,  # noqa: E712
        ))

    result = await db.execute(
        select(Dict).where(*filters).order_by(Dict.sort, Dict.sys_create_datetime)
    )
    return list(result.scalars().all())


async def export_dicts_with_items_to_excel(
    db: AsyncSession,
    application_id: Optional[str] = None,
) -> BytesIO:
    """导出当前应用可见的字典及其字典项"""
    dicts = await _get_export_dicts(db, application_id)
    dict_code_map = {item.id: item.code for item in dicts}

    dict_rows = [_dict_export_row(item) for item in dicts]

    item_rows: List[Dict[str, Any]] = []
    if dict_code_map:
        result = await db.execute(
            select(DictItem).where(
                DictItem.dict_id.in_(list(dict_code_map.keys())),
                DictItem.is_deleted == False,  # noqa: E712
            ).order_by(DictItem.sort, DictItem.sys_create_datetime)
        )
        for item in result.scalars().all():
            item_rows.append({
                "dict_code": dict_code_map.get(item.dict_id, ""),
                "label": item.label or "",
                "value": item.value or "",
                "status": "启用" if item.status else "禁用",
                "sort": item.sort or 0,
                "remark": item.remark or "",
            })

    return ExcelHandler.export_multi_sheet([
        {"name": DICT_SHEET_NAME, "columns": DICT_COLUMNS, "data": dict_rows},
        {"name": ITEM_SHEET_NAME, "columns": ITEM_COLUMNS, "data": item_rows},
    ])


def get_import_template() -> BytesIO:
    """生成双 Sheet 导入模板"""
    return ExcelHandler.export_multi_sheet([
        {"name": DICT_SHEET_NAME, "columns": DICT_COLUMNS, "data": []},
        {"name": ITEM_SHEET_NAME, "columns": ITEM_COLUMNS, "data": []},
    ])


async def _soft_delete_dict_items(db: AsyncSession, dict_id: str) -> None:
    await db.execute(
        update(DictItem)
        .where(
            DictItem.dict_id == dict_id,
            DictItem.is_deleted == False,  # noqa: E712
        )
        .values(is_deleted=True)
    )


async def import_dicts_with_items_from_excel(
    db: AsyncSession,
    file_content: bytes,
    application_id: Optional[str] = None,
    conflict_mode: str = "skip",
) -> Dict[str, int]:
    """
    从 Excel 导入字典及字典项
    conflict_mode: skip（跳过已存在编码）| overwrite（覆盖已存在字典及其字典项）
    """
    dict_rows = ExcelHandler.import_from_sheet(
        file_content, DICT_COLUMNS, sheet_name=DICT_SHEET_NAME
    )
    item_rows = ExcelHandler.import_from_sheet(
        file_content, ITEM_COLUMNS, sheet_name=ITEM_SHEET_NAME
    )

    stats = {
        "dict_success": 0,
        "dict_skip": 0,
        "dict_fail": 0,
        "item_success": 0,
        "item_fail": 0,
    }

    code_to_id: Dict[str, str] = {}

    for row in dict_rows:
        name = (row.get("name") or "").strip() if row.get("name") is not None else ""
        code = (row.get("code") or "").strip() if row.get("code") is not None else ""
        if not name or not code:
            stats["dict_fail"] += 1
            continue

        existing = await db.execute(
            select(Dict).where(
                Dict.code == code,
                Dict.is_deleted == False,  # noqa: E712
            )
        )
        existing_dict = existing.scalar_one_or_none()

        if existing_dict:
            if conflict_mode != "overwrite":
                stats["dict_skip"] += 1
                continue

            existing_dict.name = name
            existing_dict.status = _parse_bool(row.get("status"), True)
            existing_dict.is_global = _parse_bool(row.get("is_global"), False)
            existing_dict.remark = str(row.get("remark") or "")
            BaseService.apply_update_audit_fields(existing_dict)
            await _soft_delete_dict_items(db, existing_dict.id)
            code_to_id[code] = existing_dict.id
            stats["dict_success"] += 1
            continue

        dict_obj = Dict(
            application_id=application_id,
            name=name,
            code=code,
            status=_parse_bool(row.get("status"), True),
            is_global=_parse_bool(row.get("is_global"), False),
            remark=str(row.get("remark") or ""),
        )
        BaseService.apply_create_audit_fields(dict_obj)
        db.add(dict_obj)
        await db.flush()
        code_to_id[code] = dict_obj.id
        stats["dict_success"] += 1

    for row in item_rows:
        dict_code = (row.get("dict_code") or "").strip() if row.get("dict_code") is not None else ""
        label = row.get("label")
        value = row.get("value")
        if not dict_code or (not label and not value):
            stats["item_fail"] += 1
            continue

        dict_id = code_to_id.get(dict_code)
        if not dict_id:
            stats["item_fail"] += 1
            continue

        item = DictItem(
            dict_id=dict_id,
            label=str(label) if label is not None else "",
            value=str(value) if value is not None else "",
            status=_parse_bool(row.get("status"), True),
            sort=_parse_sort(row.get("sort")),
            remark=str(row.get("remark") or ""),
        )
        BaseService.apply_create_audit_fields(item)
        db.add(item)
        stats["item_success"] += 1

    await db.commit()
    return stats
