#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""社区版数据库连接服务桩（仅平台默认库，无多库管理）"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from core.database_connection.resolver import ConnectionResolver


class DatabaseConnectionService:
    @staticmethod
    async def get_manager_configs(db: AsyncSession) -> List[Dict[str, Any]]:
        info = ConnectionResolver.default_connection_info()
        return [
            {
                "db_name": "default",
                "db_type": info.db_type,
                "host": info.host,
                "port": info.port,
                "user": info.user,
                "database": info.database,
                "display_name": info.display_name or "平台默认数据库",
                "name": info.display_name or "平台默认数据库",
                "has_password": bool(info.password),
                "is_system": True,
            }
        ]

    @staticmethod
    async def get_by_code(db: AsyncSession, code: str) -> None:
        if code and code != "default":
            return None
        info = ConnectionResolver.default_connection_info()
        return _DefaultConnectionRow(info)

    @staticmethod
    async def get_by_id(db: AsyncSession, connection_id: str) -> None:
        return None

    @staticmethod
    async def check_code_exists(db: AsyncSession, code: str) -> bool:
        return code == "default"

    @staticmethod
    async def test_connection_info(info) -> Dict[str, Any]:
        return {"success": True, "message": "平台默认数据库连接正常"}


class _DefaultConnectionRow:
    def __init__(self, info):
        self.id = "default"
        self.code = "default"
        self.name = info.display_name or "平台默认数据库"
        self.db_type = info.db_type
        self.host = info.host
        self.port = info.port
        self.user = info.user
        self.default_database = info.database
        self.status = True
        self.is_system = True
        self.application_id = None


def merge_azure_extra_options(extra_options: Dict[str, Any]) -> Dict[str, Any]:
    return dict(extra_options or {})
