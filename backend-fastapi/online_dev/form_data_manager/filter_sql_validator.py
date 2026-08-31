#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""默认过滤 SQL 片段校验（WHERE 条件表达式）"""
import re
from typing import Set

from utils.sql_param_compile import extract_sql_param_names

_ALLOWED_PARAM_NAMES = frozenset({"currentUserId", "currentDeptId"})

_DANGEROUS_KEYWORDS = (
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "TRUNCATE",
    "ALTER",
    "CREATE",
    "GRANT",
    "REVOKE",
    "EXEC",
    "EXECUTE",
    "SELECT",
    "UNION",
    "INTERSECT",
    "EXCEPT",
    "INTO",
    "OUTFILE",
    "LOAD_FILE",
    "SLEEP",
    "BENCHMARK",
    "INFORMATION_SCHEMA",
    "PG_CATALOG",
)

_MAX_FRAGMENT_LENGTH = 2000


def normalize_filter_sql_fragment(fragment: str) -> str:
    """规范化 SQL 片段：去除首尾空白及可选的 WHERE 前缀。"""
    sql = (fragment or "").strip()
    if not sql:
        return ""
    return re.sub(r"^\s*WHERE\s+", "", sql, count=1, flags=re.IGNORECASE)


def validate_filter_sql_fragment(fragment: str) -> bool:
    """校验 WHERE 后的条件片段是否安全。"""
    if not fragment or not isinstance(fragment, str):
        return False

    sql = normalize_filter_sql_fragment(fragment)
    if not sql or len(sql) > _MAX_FRAGMENT_LENGTH:
        return False

    if ";" in sql:
        parts = sql.split(";")
        if any(p.strip() for p in parts[1:]):
            return False

    sql_upper = sql.upper()
    for keyword in _DANGEROUS_KEYWORDS:
        if re.search(rf"\b{keyword}\b", sql_upper):
            return False

    if re.search(r"--|/\*|\*/|#", sql):
        return False

    param_names = extract_sql_param_names(sql)
    if not _validate_param_names(param_names):
        return False

    return True


def _validate_param_names(param_names: Set[str]) -> bool:
    for name in param_names:
        if name not in _ALLOWED_PARAM_NAMES:
            return False
    return True
