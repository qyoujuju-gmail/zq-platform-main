#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
命名参数 WHERE 条件构建（与 form_data_manager.DynamicSQLBuilder._build_where_named 一致）。

供表单列表与数据源自动筛选共用，避免多方言逻辑漂移。
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from core.database_manager.sql_utils import (
    build_like_filter_expr,
    normalize_db_type,
    quote_identifier,
)


def quote_field_name(field: str, db_type: str) -> str:
    """引用字段名，支持 table.column。"""
    normalized = normalize_db_type(db_type)
    if "." in field:
        table, column = field.split(".", 1)
        return (
            f"{quote_identifier(table, normalized)}."
            f"{quote_identifier(column, normalized)}"
        )
    return quote_identifier(field, normalized)


def build_named_where_clause(
    conditions: Dict[str, Any],
    db_type: str = "postgresql",
    *,
    param_prefix: str = "param",
) -> Tuple[str, Dict[str, Any]]:
    """
    构建 WHERE 子句（使用命名参数）。

    支持 __filter_sql__、__filter_group__、__search__ 及常规字段条件，
    语义与 DynamicSQLBuilder._build_where_named 保持一致。
    """
    normalized_db = normalize_db_type(db_type)
    clauses: List[str] = []
    params: Dict[str, Any] = {}
    param_counter = 0

    for field, condition in conditions.items():
        if condition is None:
            continue

        if field == "__filter_sql__" and isinstance(condition, dict):
            fragment = (condition.get("fragment") or "").strip()
            sql_params = condition.get("params") or {}
            if fragment:
                clause = fragment
                for pk, pv in sql_params.items():
                    new_pk = f"fs_{param_counter}_{pk}"
                    clause = re.sub(rf":{re.escape(pk)}\b", f":{new_pk}", clause)
                    params[new_pk] = pv
                    param_counter += 1
                clauses.append(f"({clause})")
            continue

        if field == "__filter_group__" and isinstance(condition, dict):
            logic = str(condition.get("logic", "and")).upper()
            if logic not in ("AND", "OR"):
                logic = "AND"
            group_clauses: List[str] = []
            for group_idx, sub in enumerate(condition.get("conditions", [])):
                if not isinstance(sub, dict):
                    continue
                sub_field = sub.get("field")
                sub_type = sub.get("type")
                if not sub_field or not sub_type:
                    continue
                sub_cond: Dict[str, Any] = {"type": sub_type}
                if sub_type not in ("null", "not_null"):
                    sub_val = sub.get("value")
                    if sub_val is None or sub_val == "":
                        continue
                    sub_cond["value"] = sub_val
                sub_where, sub_params = build_named_where_clause(
                    {sub_field: sub_cond},
                    normalized_db,
                    param_prefix=param_prefix,
                )
                if not sub_where:
                    continue
                for pk, pv in sub_params.items():
                    new_pk = f"{pk}_g{group_idx}"
                    sub_where = sub_where.replace(f":{pk}", f":{new_pk}")
                    params[new_pk] = pv
                group_clauses.append(f"({sub_where})")
            if group_clauses:
                joiner = f" {logic} "
                clauses.append(f"({joiner.join(group_clauses)})")
            continue

        if field == "__search__" and isinstance(condition, dict):
            keyword = condition.get("keyword")
            search_fields = condition.get("fields", [])
            if keyword and search_fields:
                search_clauses: List[str] = []
                for search_field in search_fields:
                    quoted_search_field = quote_field_name(search_field, normalized_db)
                    param_name = f"{param_prefix}_{param_counter}"
                    if normalized_db == "postgresql":
                        search_clauses.append(
                            f"CAST({quoted_search_field} AS TEXT) ILIKE :{param_name}"
                        )
                    else:
                        search_clauses.append(
                            f"LOWER(CAST({quoted_search_field} AS VARCHAR(4000))) "
                            f"LIKE LOWER(:{param_name})"
                        )
                    params[param_name] = f"%{keyword}%"
                    param_counter += 1
                if search_clauses:
                    clauses.append(f"({' OR '.join(search_clauses)})")
            continue

        quoted_field = quote_field_name(field, normalized_db)

        if isinstance(condition, dict):
            cond_type = condition.get("type", "eq")
            value = condition.get("value")

            if cond_type == "like" and value:
                case_sensitive = condition.get("case_sensitive", True)
                param_name = f"{param_prefix}_{param_counter}"
                like_expr = build_like_filter_expr(
                    quoted_field, case_sensitive, normalized_db
                )
                clauses.append(like_expr.format(param_name))
                params[param_name] = f"%{value}%"
                param_counter += 1
            elif cond_type == "eq" and value is not None:
                param_name = f"{param_prefix}_{param_counter}"
                case_sensitive = condition.get("case_sensitive", True)
                if case_sensitive:
                    clauses.append(f"{quoted_field} = :{param_name}")
                else:
                    clauses.append(
                        f"LOWER({quoted_field}) = LOWER(:{param_name})"
                    )
                params[param_name] = value
                param_counter += 1
            elif cond_type == "ne" and value is not None:
                param_name = f"{param_prefix}_{param_counter}"
                clauses.append(f"{quoted_field} != :{param_name}")
                params[param_name] = value
                param_counter += 1
            elif cond_type == "gt" and value is not None:
                param_name = f"{param_prefix}_{param_counter}"
                clauses.append(f"{quoted_field} > :{param_name}")
                params[param_name] = value
                param_counter += 1
            elif cond_type == "gte" and value is not None:
                param_name = f"{param_prefix}_{param_counter}"
                clauses.append(f"{quoted_field} >= :{param_name}")
                params[param_name] = value
                param_counter += 1
            elif cond_type == "lt" and value is not None:
                param_name = f"{param_prefix}_{param_counter}"
                clauses.append(f"{quoted_field} < :{param_name}")
                params[param_name] = value
                param_counter += 1
            elif cond_type == "lte" and value is not None:
                param_name = f"{param_prefix}_{param_counter}"
                clauses.append(f"{quoted_field} <= :{param_name}")
                params[param_name] = value
                param_counter += 1
            elif (
                cond_type == "range"
                and value
                and isinstance(value, list)
                and len(value) == 2
            ):
                param_name_start = f"{param_prefix}_{param_counter}"
                param_name_end = f"{param_prefix}_{param_counter + 1}"
                clauses.append(
                    f"{quoted_field} BETWEEN :{param_name_start} AND :{param_name_end}"
                )
                params[param_name_start] = value[0]
                params[param_name_end] = value[1]
                param_counter += 2
            elif cond_type == "in" and value:
                if isinstance(value, list) and len(value) > 0:
                    placeholders = []
                    for v in value:
                        param_name = f"{param_prefix}_{param_counter}"
                        placeholders.append(f":{param_name}")
                        params[param_name] = v
                        param_counter += 1
                    clauses.append(
                        f"{quoted_field} IN ({', '.join(placeholders)})"
                    )
            elif cond_type == "eq_or_null" and value is not None:
                param_name = f"{param_prefix}_{param_counter}"
                clauses.append(
                    f"({quoted_field} = :{param_name} OR {quoted_field} IS NULL)"
                )
                params[param_name] = value
                param_counter += 1
            elif cond_type == "in_or_null" and value:
                if isinstance(value, list) and len(value) > 0:
                    placeholders = []
                    for v in value:
                        param_name = f"{param_prefix}_{param_counter}"
                        placeholders.append(f":{param_name}")
                        params[param_name] = v
                        param_counter += 1
                    clauses.append(
                        f"({quoted_field} IN ({', '.join(placeholders)}) "
                        f"OR {quoted_field} IS NULL)"
                    )
            elif cond_type == "space_like_and" and value:
                case_sensitive = condition.get("case_sensitive", True)
                keywords = str(value).split()
                if keywords:
                    keyword_clauses: List[str] = []
                    for keyword in keywords:
                        param_name = f"{param_prefix}_{param_counter}"
                        like_expr = build_like_filter_expr(
                            quoted_field, case_sensitive, normalized_db
                        )
                        keyword_clauses.append(like_expr.format(param_name))
                        params[param_name] = f"%{keyword}%"
                        param_counter += 1
                    clauses.append(f"({' AND '.join(keyword_clauses)})")
            elif cond_type == "space_like_or" and value:
                case_sensitive = condition.get("case_sensitive", True)
                keywords = str(value).split()
                if keywords:
                    keyword_clauses = []
                    for keyword in keywords:
                        param_name = f"{param_prefix}_{param_counter}"
                        like_expr = build_like_filter_expr(
                            quoted_field, case_sensitive, normalized_db
                        )
                        keyword_clauses.append(like_expr.format(param_name))
                        params[param_name] = f"%{keyword}%"
                        param_counter += 1
                    clauses.append(f"({' OR '.join(keyword_clauses)})")
            elif cond_type == "space_eq_and" and value:
                case_sensitive = condition.get("case_sensitive", True)
                keywords = str(value).split()
                if keywords:
                    keyword_clauses = []
                    for keyword in keywords:
                        param_name = f"{param_prefix}_{param_counter}"
                        if case_sensitive:
                            keyword_clauses.append(
                                f"{quoted_field} = :{param_name}"
                            )
                        else:
                            keyword_clauses.append(
                                f"LOWER({quoted_field}) = LOWER(:{param_name})"
                            )
                        params[param_name] = keyword
                        param_counter += 1
                    clauses.append(f"({' AND '.join(keyword_clauses)})")
            elif cond_type == "space_eq_or" and value:
                case_sensitive = condition.get("case_sensitive", True)
                keywords = str(value).split()
                if keywords:
                    keyword_clauses = []
                    for keyword in keywords:
                        param_name = f"{param_prefix}_{param_counter}"
                        if case_sensitive:
                            keyword_clauses.append(
                                f"{quoted_field} = :{param_name}"
                            )
                        else:
                            keyword_clauses.append(
                                f"LOWER({quoted_field}) = LOWER(:{param_name})"
                            )
                        params[param_name] = keyword
                        param_counter += 1
                    clauses.append(f"({' OR '.join(keyword_clauses)})")
            elif cond_type == "null":
                clauses.append(f"{quoted_field} IS NULL")
            elif cond_type == "not_null":
                clauses.append(f"{quoted_field} IS NOT NULL")
        else:
            if condition is not None and condition != "":
                param_name = f"{param_prefix}_{param_counter}"
                clauses.append(f"{quoted_field} = :{param_name}")
                params[param_name] = condition
                param_counter += 1

    return " AND ".join(clauses), params
