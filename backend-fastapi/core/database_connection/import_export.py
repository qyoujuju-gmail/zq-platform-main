#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""社区版：不支持外部数据库连接导入导出"""
from __future__ import annotations

from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession


class DatabaseConnectionImportExportException(Exception):
    pass


async def export_config(db: AsyncSession, connection_id: str) -> Dict[str, Any]:
    raise DatabaseConnectionImportExportException("社区版不支持数据库连接导出")


async def check_import(db: AsyncSession, code: str) -> Dict[str, Any]:
    return {"code_exists": False, "can_import": False, "password_required": False}


async def import_config(db: AsyncSession, data: Dict[str, Any]) -> Any:
    raise DatabaseConnectionImportExportException("社区版不支持数据库连接导入")
