#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""唯一约束元数据：区分单列 UNIQUE 与复合 UNIQUE。"""
from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple


def parse_constraint_columns(columns: Optional[str]) -> List[str]:
    """解析 'A, B' / 'A,B' 形式的列清单。"""
    if not columns:
        return []
    return [part.strip().strip('"').strip("`").strip("[]") for part in columns.split(",") if part.strip()]


def resolve_unique_check_plan(
    configured_unique_fields: Sequence[str],
    unique_groups: Sequence[Sequence[str]],
) -> Tuple[List[str], List[List[str]]]:
    """
    根据配置的 uniqueCheck 字段与库中 UNIQUE 约束分组，算出校验计划。

    - 仅出现在复合 UNIQUE 中的列：不做单字段唯一拦截
    - 复合 UNIQUE 组：按完整列组合校验
    - 配置了 uniqueCheck 且非「仅复合」的列：仍做单字段校验（含无库约束的应用层唯一）
    """
    normalized_groups: List[List[str]] = []
    for group in unique_groups:
        cols = [str(c).strip() for c in group if c and str(c).strip()]
        if cols:
            normalized_groups.append(cols)

    single_from_db: Set[str] = {g[0] for g in normalized_groups if len(g) == 1}
    composite_groups = [g for g in normalized_groups if len(g) > 1]

    composite_only: Set[str] = set()
    for group in composite_groups:
        for col in group:
            if col not in single_from_db:
                composite_only.add(col)

    single_to_check = [
        field for field in configured_unique_fields if field and field not in composite_only
    ]
    return single_to_check, composite_groups


def build_unique_groups_sql(db_type: str) -> Optional[Tuple[str, Dict[str, str]]]:
    """
    返回查询 UNIQUE 约束列分组的 SQL 与参数名映射。

    调用方需自行填入 schema / table / database 参数值。
    返回 (sql, {"schema"|"database"|"table": param_name})；不支持的库返回 None。
    """
    normalized = (db_type or "").lower().strip()
    if normalized in ("postgresql", "postgres"):
        sql = """
            SELECT tc.constraint_name AS constraint_name,
                   string_agg(kcu.column_name, ',' ORDER BY kcu.ordinal_position) AS columns
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_schema = kcu.constraint_schema
             AND tc.constraint_name = kcu.constraint_name
             AND tc.table_schema = kcu.table_schema
             AND tc.table_name = kcu.table_name
            WHERE tc.table_schema = :schema
              AND tc.table_name = :table
              AND tc.constraint_type = 'UNIQUE'
            GROUP BY tc.constraint_name
        """
        return sql, {"schema": "schema", "table": "table"}

    if normalized == "mysql":
        sql = """
            SELECT INDEX_NAME AS constraint_name,
                   GROUP_CONCAT(COLUMN_NAME ORDER BY SEQ_IN_INDEX) AS columns
            FROM information_schema.STATISTICS
            WHERE TABLE_SCHEMA = :database
              AND TABLE_NAME = :table
              AND NON_UNIQUE = 0
              AND INDEX_NAME != 'PRIMARY'
            GROUP BY INDEX_NAME
        """
        return sql, {"database": "database", "table": "table"}

    if normalized in ("sqlserver", "mssql", "azure_sql", "azuresql", "azure sql"):
        sql = """
            SELECT tc.CONSTRAINT_NAME AS constraint_name,
                   STRING_AGG(kcu.COLUMN_NAME, ',')
                       WITHIN GROUP (ORDER BY kcu.ORDINAL_POSITION) AS columns
            FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS tc
            JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE kcu
              ON tc.CONSTRAINT_NAME = kcu.CONSTRAINT_NAME
             AND tc.TABLE_SCHEMA = kcu.TABLE_SCHEMA
             AND tc.TABLE_NAME = kcu.TABLE_NAME
            WHERE tc.TABLE_SCHEMA = :schema
              AND tc.TABLE_NAME = :table
              AND tc.CONSTRAINT_TYPE = 'UNIQUE'
            GROUP BY tc.CONSTRAINT_NAME
        """
        return sql, {"schema": "schema", "table": "table"}

    if normalized in ("oracle", "dameng", "dm", "dm8"):
        sql = """
            SELECT cons.constraint_name AS constraint_name,
                   LISTAGG(cols.column_name, ',')
                       WITHIN GROUP (ORDER BY cols.position) AS columns
            FROM all_constraints cons
            JOIN all_cons_columns cols
              ON cons.owner = cols.owner
             AND cons.constraint_name = cols.constraint_name
            WHERE cons.owner = :schema
              AND cons.table_name = :table
              AND cons.constraint_type = 'U'
            GROUP BY cons.constraint_name
        """
        return sql, {"schema": "schema", "table": "table"}

    return None


def rows_to_unique_groups(rows: Iterable[Dict]) -> List[List[str]]:
    """将查询结果行转为列分组列表。"""
    groups: List[List[str]] = []
    for row in rows or []:
        cols = parse_constraint_columns(row.get("columns") if isinstance(row, dict) else None)
        if cols:
            groups.append(cols)
    return groups
