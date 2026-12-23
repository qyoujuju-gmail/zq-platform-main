#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据源视图：根据结构化筛选条件自动注入 SQL WHERE，无需在 SQL 中手写 :param 占位符。

WHERE 条件构建与表单列表共用 core.database_manager.named_where_builder。
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Tuple

from core.database_manager.named_where_builder import build_named_where_clause
from core.database_manager.sql_utils import normalize_db_type

AUTO_FILTERS_PARAM_KEY = "__autoFilters__"
DEFAULT_FILTERS_CONFIG_KEY = "defaultFiltersConfig"
DEFAULT_FILTER_SQL_KEY = "defaultFilterSql"
DEFAULT_FILTER_SQL_PARAM_KEY = DEFAULT_FILTER_SQL_KEY

# 允许 table.column / column
_COLUMN_NAME_RE = re.compile(
    r"^[a-zA-Z_][a-zA-Z0-9_]*(?:\.[a-zA-Z_][a-zA-Z0-9_]*)?$"
)

_TRAILING_CLAUSE_RE = re.compile(
    r"\b(GROUP\s+BY|ORDER\s+BY|HAVING|LIMIT|OFFSET|FETCH\s+(?:FIRST|NEXT))\b",
    re.IGNORECASE,
)

_NULL_FILTER_TYPES = frozenset({"null", "not_null", "is_null", "is_not_null"})


def _normalize_filter_type(raw_type: str) -> str:
    cond_type = (raw_type or "like").strip().lower()
    if cond_type == "is_null":
        return "null"
    if cond_type == "is_not_null":
        return "not_null"
    return cond_type


def extract_auto_filters(
    params: Optional[Dict[str, Any]],
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """从执行入参中剥离 __autoFilters__，返回 (剩余 params, 筛选条件列表)。"""
    remaining = dict(params or {})
    raw = remaining.pop(AUTO_FILTERS_PARAM_KEY, None)
    if raw is None:
        return remaining, []

    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return remaining, []
        try:
            raw = json.loads(text)
        except json.JSONDecodeError:
            return remaining, []

    if not isinstance(raw, list):
        return remaining, []

    filters: List[Dict[str, Any]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        column = str(item.get("column") or item.get("field") or "").strip()
        if not column or not _COLUMN_NAME_RE.match(column):
            continue

        cond_type = _normalize_filter_type(str(item.get("type") or "like"))
        value = item.get("value")
        if cond_type not in _NULL_FILTER_TYPES:
            if value is None or value == "":
                continue
            if isinstance(value, list) and len(value) == 0:
                continue

        entry: Dict[str, Any] = {
            "column": column,
            "type": cond_type,
            "caseSensitive": item.get(
                "caseSensitive", item.get("case_sensitive", True)
            ),
        }
        if cond_type not in _NULL_FILTER_TYPES:
            entry["value"] = value
        filters.append(entry)
    return remaining, filters


def _parse_default_filters_config(raw: str) -> Optional[Dict[str, Any]]:
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(data, dict):
        return None

    logic = str(data.get("logic", "and")).lower()
    if logic not in ("and", "or"):
        logic = "and"

    conditions: List[Dict[str, Any]] = []
    for item in data.get("conditions", []):
        if not isinstance(item, dict):
            continue
        field = str(item.get("field") or "").strip()
        operator = _normalize_filter_type(
            str(item.get("operator") or item.get("type") or "")
        )
        if not field or not operator or not _COLUMN_NAME_RE.match(field):
            continue

        entry: Dict[str, Any] = {"field": field, "type": operator}
        if operator in ("null", "not_null"):
            conditions.append(entry)
            continue

        value = item.get("value")
        if value is None or value == "":
            continue

        if operator == "in":
            if isinstance(value, list):
                filter_values = [str(v).strip() for v in value if str(v).strip()]
            else:
                filter_values = [
                    v.strip() for v in str(value).split(",") if v.strip()
                ]
            if not filter_values:
                continue
            entry["value"] = filter_values
        else:
            entry["value"] = value
        conditions.append(entry)

    if not conditions:
        return None
    return {"logic": logic, "conditions": conditions}


def _parse_default_filter_sql(
    raw_sql: str,
    params: Dict[str, Any],
) -> Tuple[Optional[str], Dict[str, Any]]:
    from online_dev.form_data_manager.filter_sql_validator import (
        normalize_filter_sql_fragment,
        validate_filter_sql_fragment,
    )
    from utils.sql_param_compile import extract_sql_param_names

    fragment = normalize_filter_sql_fragment(raw_sql)
    if not fragment or not validate_filter_sql_fragment(fragment):
        return None, {}

    param_names = extract_sql_param_names(fragment)
    bind: Dict[str, Any] = {}

    if "currentUserId" in param_names:
        user_id = params.get("currentUserId")
        if not user_id:
            return "1 = 0", {}
        bind["currentUserId"] = user_id

    if "currentDeptId" in param_names:
        dept_id = params.get("currentDeptId")
        if not dept_id:
            return "1 = 0", {}
        bind["currentDeptId"] = dept_id

    return fragment, bind


def extract_default_filter_params(
    params: Optional[Dict[str, Any]],
) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]], Optional[str], Dict[str, Any]]:
    """剥离 defaultFiltersConfig / defaultFilterSql，返回 (剩余 params, 条件组, SQL 片段, 绑定参数)。"""
    remaining = dict(params or {})
    filter_group: Optional[Dict[str, Any]] = None
    sql_fragment: Optional[str] = None
    sql_bind: Dict[str, Any] = {}

    config_raw = remaining.pop(DEFAULT_FILTERS_CONFIG_KEY, None)
    if config_raw:
        filter_group = _parse_default_filters_config(str(config_raw))

    sql_raw = remaining.pop(DEFAULT_FILTER_SQL_KEY, None)
    if sql_raw and str(sql_raw).strip():
        sql_fragment, sql_bind = _parse_default_filter_sql(str(sql_raw), remaining)

    return remaining, filter_group, sql_fragment, sql_bind


def _auto_filters_to_conditions(
    filters: List[Dict[str, Any]],
) -> Dict[str, Any]:
    conditions: Dict[str, Any] = {}
    for item in filters:
        column = item["column"]
        cond_type = _normalize_filter_type(item.get("type") or "like")
        cond: Dict[str, Any] = {
            "type": cond_type,
            "case_sensitive": item.get("caseSensitive", True) is not False,
        }
        if cond_type not in ("null", "not_null"):
            cond["value"] = item.get("value")
        conditions[column] = cond
    return conditions


def build_auto_filter_clause(
    filters: List[Dict[str, Any]],
    db_type: str = "postgresql",
) -> Tuple[str, Dict[str, Any]]:
    """构建 WHERE 片段（不含 WHERE 关键字）及绑定参数。"""
    if not filters:
        return "", {}
    return build_named_where_clause(
        _auto_filters_to_conditions(filters),
        normalize_db_type(db_type),
        param_prefix="af",
    )


def build_default_filter_group_clause(
    group: Dict[str, Any],
    db_type: str = "postgresql",
) -> Tuple[str, Dict[str, Any]]:
    """将 defaultFiltersConfig 条件组转为 WHERE 片段。"""
    return build_named_where_clause(
        {
            "__filter_group__": {
                "logic": group.get("logic", "and"),
                "conditions": group.get("conditions", []),
            }
        },
        normalize_db_type(db_type),
        param_prefix="df",
    )


def _inject_clause_into_sql(sql: str, clause: str) -> str:
    """在合适位置注入 WHERE 片段（不含 WHERE 关键字）。"""
    body, pagination_suffix = _strip_pagination_suffix((sql or "").strip())
    boundary = _find_clause_boundary(body)
    prefix = body[:boundary].rstrip()
    middle_suffix = body[boundary:]
    tail = f"{middle_suffix}{pagination_suffix}"

    if _has_where_clause(prefix):
        return f"{prefix} AND ({clause}){tail}".strip()
    return f"{prefix} WHERE ({clause}){tail}".strip()


def _strip_pagination_suffix(sql: str) -> Tuple[str, str]:
    """分离主体 SQL 与末尾分页子句（复用 service 同款规则）。"""
    from core.data_source.service import DataSourceService

    body = DataSourceService._strip_sql_pagination_clause(sql)
    suffix = sql[len(body) :] if len(sql) > len(body) else ""
    return body, suffix


def _find_clause_boundary(sql_body: str) -> int:
    match = _TRAILING_CLAUSE_RE.search(sql_body)
    return match.start() if match else len(sql_body)


def _has_where_clause(sql_segment: str) -> bool:
    return bool(re.search(r"\bWHERE\b", sql_segment, flags=re.IGNORECASE))


def inject_all_filters_into_sql(
    sql: str,
    *,
    auto_filters: Optional[List[Dict[str, Any]]] = None,
    filter_group: Optional[Dict[str, Any]] = None,
    sql_fragment: Optional[str] = None,
    sql_bind: Optional[Dict[str, Any]] = None,
    db_type: str = "postgresql",
) -> Tuple[str, Dict[str, Any]]:
    """合并默认过滤与查询筛选，注入 SQL WHERE。"""
    parts: List[str] = []
    bind_params: Dict[str, Any] = {}

    normalized_db = normalize_db_type(db_type)

    if filter_group:
        group_clause, group_bind = build_default_filter_group_clause(
            filter_group, normalized_db
        )
        if group_clause:
            parts.append(group_clause)
            bind_params.update(group_bind)

    if sql_fragment:
        parts.append(f"({sql_fragment})")
        bind_params.update(sql_bind or {})

    if auto_filters:
        auto_clause, auto_bind = build_auto_filter_clause(auto_filters, normalized_db)
        if auto_clause:
            parts.append(auto_clause)
            bind_params.update(auto_bind)

    if not parts:
        return sql, {}

    combined = " AND ".join(f"({part})" for part in parts)
    merged = _inject_clause_into_sql(sql, combined)
    return merged, bind_params


def inject_auto_filters_into_sql(
    sql: str,
    filters: List[Dict[str, Any]],
    db_type: str = "postgresql",
) -> Tuple[str, Dict[str, Any]]:
    """
    在合适位置注入自动筛选 WHERE。
    - 已有 WHERE：在 GROUP/ORDER/HAVING/LIMIT 之前追加 AND (...)
    - 无 WHERE：在相同位置插入 WHERE (...)
    """
    return inject_all_filters_into_sql(
        sql,
        auto_filters=filters,
        db_type=db_type,
    )
