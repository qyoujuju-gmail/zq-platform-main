#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""表单 View 提交策略校验"""
from __future__ import annotations

from typing import Any, Dict, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from online_dev.form_manager.model import FormMeta
from online_dev.form_manager.views_config import find_view_by_id
from online_dev.form_data_manager.service import FormDataService
from utils.context import get_current_user_info_from_context


class FormViewSubmitError(Exception):
    def __init__(self, message: str, code: str = "ALREADY_SUBMITTED"):
        super().__init__(message)
        self.code = code


def _get_view_submit_policy(view: Optional[Dict[str, Any]]) -> str:
    if not view or view.get("type") != "form":
        return "unlimited"
    config = view.get("config") or {}
    return config.get("submitPolicy") or "unlimited"


async def get_form_view_by_id(
    db: AsyncSession,
    form_code: str,
    view_id: str,
) -> tuple[FormMeta, Dict[str, Any]]:
    stmt = select(FormMeta).where(
        FormMeta.code == form_code,
        FormMeta.is_deleted == False,
    )
    result = await db.execute(stmt)
    form = result.scalar_one_or_none()
    if not form:
        raise FormViewSubmitError("表单不存在", "FORM_NOT_FOUND")

    view = find_view_by_id(form.views_config, view_id, form.list_config)
    if not view:
        raise FormViewSubmitError("视图不存在", "VIEW_NOT_FOUND")
    return form, view


async def find_my_submission_id(
    db: AsyncSession,
    form_code: str,
    view_id: str,
) -> Optional[str]:
    form, view = await get_form_view_by_id(db, form_code, view_id)
    if _get_view_submit_policy(view) != "once_per_user":
        return None

    user_info = get_current_user_info_from_context() or {}
    user_id = user_info.get("user_id")
    if not user_id:
        return None

    service = await FormDataService.create_service(db, form_code)
    pk_field = service.main_pk_field
    sql, params = service.sql_builder.build_select(
        table=service.form_meta.main_table,
        columns=[pk_field],
        where={"sys_creator_id": user_id},
        schema=await service._resolve_schema(db, service.form_meta.main_table_schema) or None,
        database=service.form_meta.main_table_database or None,
        limit=1,
    )
    rows = await service._execute_query(db, sql, params)
    if not rows:
        return None
    row = rows[0]
    if isinstance(row, dict):
        val = row.get(pk_field)
        if val is None:
            for k, v in row.items():
                if str(k).lower() == pk_field.lower():
                    val = v
                    break
        return str(val) if val is not None else None
    return str(row[0]) if row else None


async def ensure_can_submit(
    db: AsyncSession,
    form_code: str,
    view_id: Optional[str],
) -> None:
    if not view_id:
        return

    existing_id = await find_my_submission_id(db, form_code, view_id)
    if existing_id:
        raise FormViewSubmitError("您已提交过，不能重复提交")
