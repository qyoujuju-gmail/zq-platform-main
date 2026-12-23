#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""UI 配置 JSON 导入/导出"""
from __future__ import annotations

import logging
from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.ui_config.model import UIConfig
from core.ui_config.service import UIConfigService

logger = logging.getLogger(__name__)


class UIConfigImportExportException(Exception):
    pass


async def export_configs_by_application(db: AsyncSession, application_id: str) -> Dict[str, dict]:
    result = await db.execute(
        select(UIConfig).where(
            UIConfig.application_id == application_id,
            UIConfig.is_deleted == False,  # noqa: E712
        )
    )
    configs = {}
    for row in result.scalars().all():
        configs[row.config_key] = {
            "config_key": row.config_key,
            "config_type": row.config_type,
            "config_value": row.config_value,
            "description": row.description or "",
            "status": row.status if row.status is not None else True,
            "sort": row.sort or 0,
        }
    return configs


async def check_import(db: AsyncSession, config_key: str, application_id: str) -> Dict[str, Any]:
    existing = await UIConfigService.get_by_key(db, config_key, application_id)
    return {
        "code_exists": existing is not None,
        "can_import": True,
        "exists": existing is not None,
    }


async def import_config(db: AsyncSession, data: Dict[str, Any]) -> UIConfig:
    config_key = (data.get("config_key") or "").strip()
    if not config_key:
        raise UIConfigImportExportException("缺少必要字段: config_key")

    application_id = data.get("application_id")
    existing = await UIConfigService.get_by_key(db, config_key, application_id)

    if existing:
        existing.config_value = data.get("config_value")
        existing.config_type = data.get("config_type") or existing.config_type
        existing.description = data.get("description") or existing.description
        existing.status = data.get("status", True)
        existing.sort = data.get("sort", 0)
        from app.base_service import BaseService
        BaseService.apply_update_audit_fields(existing)
        await db.flush()
        await db.refresh(existing)
        return existing

    row = UIConfig(
        application_id=application_id,
        config_key=config_key,
        config_type=data.get("config_type") or "preferences",
        config_value=data.get("config_value"),
        description=data.get("description") or "",
        status=data.get("status", True),
        sort=data.get("sort", 0),
    )
    from app.base_service import BaseService
    BaseService.apply_create_audit_fields(row)
    db.add(row)
    await db.flush()
    await db.refresh(row)
    logger.info("UI 配置导入成功: %s", config_key)
    return row
