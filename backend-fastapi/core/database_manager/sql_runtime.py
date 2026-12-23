#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""业务 SQL 运行时：default 与第三方连接统一经 database_manager 执行"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple, Union

from sqlalchemy.ext.asyncio import AsyncSession

from core.database_connection.resolver import ConnectionResolver
from core.database_manager.service import AsyncDatabaseManagerService
from core.database_manager.sql_utils import qualify_sqlserver_schema_tables
from utils.sql_param_compile import compile_sql_with_named_params, filter_params_for_sql


def normalize_sql_target(
    db_type: str,
    db_database: str,
    db_schema: str,
    connection_default_database: str = "",
) -> Tuple[str, str]:
    """解析执行目标库与模式（按数据库类型归一化）。"""
    database = (db_database or "").strip()
    schema = (db_schema or "").strip()
    db_type = (db_type or "postgresql").lower()
    default_db = (connection_default_database or "").strip()

    if db_type == "mysql":
        if not database and schema:
            database = schema
            schema = ""
        if not database:
            database = default_db
    elif db_type == "postgresql":
        if not database:
            database = default_db
    elif db_type == "sqlserver":
        if not database:
            database = default_db or "master"
    elif db_type in ("oracle", "dameng"):
        if not database:
            database = default_db

    return database, schema


def resolve_effective_schema_name(
    db_type: str,
    configured_schema: str,
    default_schema: str = "",
    *,
    configured_database: str = "",
) -> str:
    """解析 handler 会话 schema（与流程节点 resolve_handler_schema_name 对齐）。"""
    db = (db_type or "postgresql").lower()
    schema = (configured_schema or "").strip()
    database = (configured_database or "").strip()
    if db == "mysql":
        return database or schema or (default_schema or "")
    if not schema or (schema == "public" and db != "postgresql"):
        return (default_schema or schema or "")
    return schema


async def execute_named_sql(
    platform_db: AsyncSession,
    db_connection: str,
    sql: str,
    params: Dict[str, Any] | None = None,
    *,
    is_query: bool = True,
    db_database: str = "",
    db_schema: str = "",
) -> Tuple[Union[List[Dict[str, Any]], int], str]:
    """
    经 ConnectionResolver + AsyncDatabaseManagerService 执行命名参数 SQL。

    Returns:
        (query rows 或 affected_rows, 解析后的 db_type)
    """
    conn = (db_connection or "default").strip() or "default"
    exec_params = filter_params_for_sql(sql, params or {})

    info = await ConnectionResolver.resolve(conn, platform_db)
    target_database, target_schema = normalize_sql_target(
        info.db_type,
        db_database,
        db_schema,
        info.database or "",
    )

    exec_sql = sql
    service = await AsyncDatabaseManagerService.create(conn, platform_db)
    default_schema = service._default_schema() if hasattr(service, "_default_schema") else ""
    effective_schema = resolve_effective_schema_name(
        info.db_type,
        target_schema,
        default_schema,
        configured_database=target_database,
    )
    if info.db_type == "sqlserver" and effective_schema and effective_schema.lower() != "dbo":
        exec_sql = qualify_sqlserver_schema_tables(exec_sql, effective_schema)

    compiled_sql = compile_sql_with_named_params(exec_sql, exec_params, info.db_type)
    result_data = await service.execute_sql(
        compiled_sql,
        is_query=is_query,
        database=target_database or None,
        schema_name=effective_schema or None,
    )
    if not result_data.get("success"):
        raise ValueError(result_data.get("message", "SQL 执行失败"))

    if is_query:
        return result_data.get("rows") or [], info.db_type
    affected = result_data.get("affected_rows")
    return int(affected) if affected is not None else 0, info.db_type
