#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
表单附件业务上下文访问：能查看表单记录即可访问该记录上的附件。
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Set

from fastapi import HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from online_dev.form_data_manager.attachment_import import (
    ATTACHMENT_COMPONENT_TYPES,
    collect_attachment_fields,
)
from online_dev.form_data_manager.dependencies import check_form_permission
from online_dev.form_data_manager.fd_field_template import collect_fd_fields_from_template
from online_dev.form_data_manager.service import FormDataService
from online_dev.form_data_manager.zip_export import parse_stored_file_ids

# 访问鉴权：除导入用附件控件外，签名/OCR 等也存 fileId
FORM_FILE_COMPONENT_TYPES = frozenset(
    {
        *ATTACHMENT_COMPONENT_TYPES,
        "signature-pad",
        "ai-image-ocr",
    }
)


def _collect_attachment_field_names_including_sub(
    form_config: Optional[Dict[str, Any]],
) -> Set[str]:
    """收集主表 + 子表上的附件类字段名（用于归属校验）。"""
    names: Set[str] = set()
    items = (form_config or {}).get("items") or []

    def traverse(item_list: List[Dict], in_sub_table: bool = False) -> None:
        for item in item_list or []:
            if not isinstance(item, dict):
                continue
            item_type = item.get("type") or ""
            field = (item.get("field") or "").strip()
            raw_props = item.get("props")
            props = raw_props if isinstance(raw_props, dict) else {}

            if item_type == "sub-table":
                traverse(item.get("children") or [], in_sub_table=True)
                continue

            if item_type == "custom-block":
                template_html = props.get("templateHtml") or ""
                # 归属校验只需字段名；模板内可能含嵌套子表附件字段
                names.update(
                    collect_fd_fields_from_template(
                        template_html,
                        type_filter=FORM_FILE_COMPONENT_TYPES,
                        any_table=True,
                    )
                )
                continue

            if (
                item_type in FORM_FILE_COMPONENT_TYPES
                and field
                and not props.get("isVirtualField")
            ):
                names.add(field)

            if item.get("columns"):
                for col in item["columns"]:
                    if isinstance(col, dict):
                        traverse(col.get("children") or [], in_sub_table)
            if item.get("items"):
                for sub in item["items"]:
                    if isinstance(sub, dict):
                        traverse(sub.get("children") or [], in_sub_table)
            if item.get("children"):
                traverse(item.get("children") or [], in_sub_table)

    traverse(items)
    # 与导入侧主表收集对齐，确保不漏字段
    names.update(collect_attachment_fields(form_config or {}).keys())
    return names


def list_record_attachment_ids(
    form_config: Optional[Dict[str, Any]],
    record: Dict[str, Any],
) -> Set[str]:
    """从单条表单数据（含 sub_tables）提取所有附件 fileId。"""
    field_names = _collect_attachment_field_names_including_sub(form_config)
    ids: Set[str] = set()

    for field in field_names:
        ids.update(parse_stored_file_ids(record.get(field)))

    sub_tables = record.get("sub_tables") or {}
    if isinstance(sub_tables, dict):
        for rows in sub_tables.values():
            if not isinstance(rows, list):
                continue
            for row in rows:
                if not isinstance(row, dict):
                    continue
                for field in field_names:
                    ids.update(parse_stored_file_ids(row.get(field)))

    return {fid for fid in ids if fid}


async def assert_form_files_readable(
    db: AsyncSession,
    request: Request,
    form_code: str,
    pk: str,
    file_ids: Iterable[str],
    *,
    service: Optional[FormDataService] = None,
) -> FormDataService:
    """
    校验：当前用户有 form:view，且 file_ids 均属于该条记录的附件字段。

    :raises HTTPException: 401/403/404
    """
    await check_form_permission(form_code, "view", request, db)

    wanted = [str(fid).strip() for fid in file_ids if fid and str(fid).strip()]
    if not wanted:
        raise HTTPException(status_code=400, detail="缺少文件ID")

    svc = service or await FormDataService.create_service(db, form_code)
    # 归属以库中原始附件字段为准，不受字段级隐藏/脱敏影响
    record = await svc.get(db, pk, apply_field_perms=False)
    allowed = list_record_attachment_ids(svc._form_config, record)

    missing = [fid for fid in wanted if fid not in allowed]
    if missing:
        raise HTTPException(
            status_code=403,
            detail="文件不属于该表单数据或无权访问",
        )
    return svc
