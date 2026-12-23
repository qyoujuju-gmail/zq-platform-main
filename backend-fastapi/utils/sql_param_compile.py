#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""将 :name 命名参数 SQL 编译为带字面量的方言 SQL，供外部库驱动执行"""
import re
from typing import Any, Dict, Set

from sqlalchemy import bindparam, text
from sqlalchemy.dialects import mysql, mssql, oracle, postgresql

from app.db_dialect import normalize_db_type

_SQL_PARAM_PATTERN = re.compile(r":(\w+)")

_DIALECTS = {
    "postgresql": postgresql.dialect(),
    "postgres": postgresql.dialect(),
    "mysql": mysql.dialect(),
    "sqlserver": mssql.dialect(),
    "mssql": mssql.dialect(),
    "oracle": oracle.dialect(),
    "dameng": oracle.dialect(),
    "dm": oracle.dialect(),
}


def extract_sql_param_names(sql: str) -> Set[str]:
    """从 SQL 中提取 :name 命名参数名。"""
    return set(_SQL_PARAM_PATTERN.findall(sql or ""))


def filter_params_for_sql(sql: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """仅保留 SQL 中实际引用的命名参数。

    报表预览等场景会注入 currentDate 等系统变量，但单条 SQL 未必使用全部参数；
    若将全部 params 传给 SQLAlchemy bindparams 会触发 ArgumentError。
    """
    if not params:
        return {}
    names = extract_sql_param_names(sql)
    if not names:
        return {}
    return {key: value for key, value in params.items() if key in names}


def compile_sql_with_named_params(
    sql: str,
    params: Dict[str, Any],
    db_type: str,
) -> str:
    """
    将 :param 绑定为字面量后返回可执行 SQL 字符串。

    注意：仅用于已校验过的参数（表单/数据源内部使用），勿用于未过滤的用户原始 SQL。
    """
    dialect = _DIALECTS.get(normalize_db_type(db_type), postgresql.dialect())
    stmt = text(sql)
    if params:
        stmt = stmt.bindparams(
            *[bindparam(key, value=value) for key, value in params.items()]
        )
    return str(
        stmt.compile(dialect=dialect, compile_kwargs={"literal_binds": True})
    )
