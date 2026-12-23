#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""数据库连接解析器（社区版仅支持 default 平台库）"""
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from core.database_connection.types import ConnectionInfo
from core.database_manager.service import parse_database_url, resolve_connection_database_fields


class ConnectionResolver:
    @staticmethod
    def invalidate_cache(code: Optional[str] = None) -> None:
        return None

    @staticmethod
    def default_connection_info() -> ConnectionInfo:
        db_info = resolve_connection_database_fields(
            parse_database_url(settings.DATABASE_URL or "") or {}
        )
        if not db_info.get("db_type"):
            raise ValueError("Invalid DATABASE_URL configuration")
        return ConnectionInfo(
            code="default",
            db_type=db_info["db_type"],
            host=db_info["host"],
            port=db_info["port"],
            user=db_info["user"],
            password=db_info["password"],
            database=db_info["database"],
            is_system=True,
            display_name=db_info.get("display_name") or db_info["database"] or "default",
            extra_options=db_info.get("extra_options"),
        )

    @classmethod
    async def resolve(
        cls,
        code: str,
        db: Optional[AsyncSession] = None,
    ) -> ConnectionInfo:
        if code and code != "default":
            raise ValueError(
                f"社区版不支持外部数据库连接 '{code}'，请使用平台默认数据库 (default)"
            )
        return cls.default_connection_info()
