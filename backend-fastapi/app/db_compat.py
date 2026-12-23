#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库兼容层工具

提供跨数据库（PostgreSQL、MySQL、SQL Server、达梦）的 JSON 操作兼容函数
"""
from typing import Any, List

from sqlalchemy.sql import ColumnElement

from app.db_dialect import (
    json_array_contains_any as _json_array_contains_any,
    json_contains_expr,
    json_extract_expr,
    json_has_key_expr,
    normalize_platform_db_type,
)


def get_db_type() -> str:
    """获取当前平台数据库类型。"""
    return normalize_platform_db_type()


def json_contains(column: ColumnElement, value: Any) -> ColumnElement:
    return json_contains_expr(column, value)


def json_extract(column: ColumnElement, key: str) -> ColumnElement:
    return json_extract_expr(column, key)


def json_has_key(column: ColumnElement, key: str) -> ColumnElement:
    return json_has_key_expr(column, key)


def json_array_contains_any(column: ColumnElement, values: List[Any]) -> List[ColumnElement]:
    return _json_array_contains_any(column, values)
