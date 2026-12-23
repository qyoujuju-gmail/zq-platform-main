#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""SQL 工具：标识符转义、语句拆分、系统对象黑名单"""
from typing import List

PROTECTED_DATABASES = frozenset({
    "postgres",
    "template0",
    "template1",
    "mysql",
    "information_schema",
    "performance_schema",
    "sys",
    "master",
    "tempdb",
    "model",
    "msdb",
})

PROTECTED_SCHEMAS = frozenset({
    "pg_catalog",
    "information_schema",
    "pg_toast",
    "sys",
    "guest",
    "db_owner",
    "db_accessadmin",
    "db_securityadmin",
    "db_ddladmin",
    "db_backupoperator",
    "db_datareader",
    "db_datawriter",
    "db_denydatareader",
    "db_denydatawriter",
})

ORACLE_PROTECTED_SCHEMAS = frozenset({
    "sys",
    "system",
    "outln",
    "xdb",
    "ctxsys",
    "mdsys",
    "orddata",
    "ordsys",
    "lbacsys",
    "dbsnmp",
    "appqossys",
    "audsys",
    "gsmadmin_internal",
    "oav",
    "ordplugins",
    "si_informtn_schema",
    "wmsys",
})

DAMENG_PROTECTED_SCHEMAS = ORACLE_PROTECTED_SCHEMAS | frozenset({
    "syssso",
    "sysauditor",
    "ctisys",
})


def is_protected_database(name: str, db_type: str = "") -> bool:
    lower = name.lower()
    if lower in PROTECTED_DATABASES:
        return True
    if (db_type or "").lower() in ("oracle", "dameng"):
        return False
    return False


def is_protected_schema(name: str, db_type: str = "") -> bool:
    lower = name.lower()
    if lower in PROTECTED_SCHEMAS:
        return True
    if lower.startswith("db_"):
        return True
    if (db_type or "").lower() in ("oracle", "dameng") and lower in ORACLE_PROTECTED_SCHEMAS:
        return True
    if (db_type or "").lower() == "dameng" and lower in DAMENG_PROTECTED_SCHEMAS:
        return True
    return False


def _normalize_db_type(db_type: str) -> str:
    db = (db_type or "postgresql").lower().strip()
    if db in ("mssql", "sql server", "azure_sql", "azuresql", "azure sql"):
        return "sqlserver"
    if db in ("postgres", "psql"):
        return "postgresql"
    if db in ("dm", "dameng", "dm8"):
        return "dameng"
    return db


def normalize_db_type(db_type: str) -> str:
    """规范化数据库类型标识（postgresql / mysql / sqlserver / oracle / dameng）。"""
    return _normalize_db_type(db_type)


def build_like_filter_expr(
    quoted_field: str,
    case_sensitive: bool,
    db_type: str,
) -> str:
    """
    构建 LIKE/ILIKE 表达式，与 form_data_manager.DynamicSqlBuilder._build_like_expr 保持一致。

    Returns:
        含 ``:{}`` 占位符的表达式，如 ``CAST("name" AS TEXT) ILIKE :{}``
    """
    db = _normalize_db_type(db_type)
    if db == "postgresql":
        if case_sensitive:
            return f"CAST({quoted_field} AS TEXT) LIKE :{{}}"
        return f"CAST({quoted_field} AS TEXT) ILIKE :{{}}"
    if case_sensitive:
        return f"CAST({quoted_field} AS VARCHAR(4000)) LIKE :{{}}"
    return (
        f"LOWER(CAST({quoted_field} AS VARCHAR(4000))) "
        f"LIKE LOWER(:{{}})"
    )


def quote_identifier(name: str, db_type: str) -> str:
    """按数据库类型转义标识符"""
    db = _normalize_db_type(db_type)
    if db == "mysql":
        return f"`{name.replace('`', '``')}`"
    if db in ("sqlserver", "mssql"):
        return f"[{name.replace(']', ']]')}]"
    if db in ("oracle", "dameng"):
        return f'"{name.replace(chr(34), chr(34) + chr(34))}"'
    return f'"{name.replace(chr(34), chr(34) + chr(34))}"'


def quote_dameng_password(password: str) -> str:
    """达梦 IDENTIFIED BY 口令须用双引号，单引号会导致语法错误"""
    return f'"{password.replace(chr(34), chr(34) + chr(34))}"'


DAMENG_PWD_MIN_LEN = 9
DAMENG_PWD_MAX_LEN = 48


def validate_dameng_user_password(user_name: str, password: str) -> None:
    """校验达梦 CREATE USER 口令（默认 PWD_POLICY=2，长度不少于 9）"""
    pwd = (password or "").strip()
    if not pwd:
        raise ValueError("达梦创建用户需要提供密码")
    if len(pwd) < DAMENG_PWD_MIN_LEN:
        raise ValueError(
            f"达梦密码长度不能少于 {DAMENG_PWD_MIN_LEN} 个字符（服务器默认口令策略要求）"
        )
    if len(pwd) > DAMENG_PWD_MAX_LEN:
        raise ValueError(f"达梦密码长度不能超过 {DAMENG_PWD_MAX_LEN} 个字符")
    if pwd.upper() == (user_name or "").strip().upper():
        raise ValueError("达梦密码不能与用户名相同")


def build_create_dameng_schema_sql(schema_name: str, owner: str = None) -> str:
    """构建达梦 CREATE SCHEMA 语句（不创建新用户，无需密码）"""
    qname = quote_identifier(schema_name.strip().upper(), "dameng")
    if (owner or "").strip():
        qowner = quote_identifier(owner.strip().upper(), "dameng")
        return f"CREATE SCHEMA {qname} AUTHORIZATION {qowner}"
    return f"CREATE SCHEMA {qname}"


def build_create_dameng_user_sql(user_name: str, password: str) -> str:
    """构建达梦 CREATE USER 语句（创建可登录用户及同名 Schema，需密码）"""
    validate_dameng_user_password(user_name, password)
    qname = quote_identifier(user_name.strip().upper(), "dameng")
    pwd = quote_dameng_password(password)
    return f"CREATE USER {qname} IDENTIFIED BY {pwd} DEFAULT TABLESPACE MAIN"


def build_drop_dameng_schema_sql(schema_name: str, cascade: bool = True) -> str:
    """构建达梦 DROP SCHEMA 语句"""
    qname = quote_identifier(schema_name.strip().upper(), "dameng")
    mode = "CASCADE" if cascade else "RESTRICT"
    return f"DROP SCHEMA {qname} {mode}"


def quote_table(schema: str | None, table: str, db_type: str) -> str:
    if schema:
        return f"{quote_identifier(schema, db_type)}.{quote_identifier(table, db_type)}"
    return quote_identifier(table, db_type)


def _match_sql_word(sql: str, index: int, word: str) -> bool:
    """判断 index 处是否为独立 SQL 关键字（忽略大小写）。"""
    length = len(word)
    if index + length > len(sql):
        return False
    if sql[index : index + length].upper() != word.upper():
        return False
    before_ok = index == 0 or not (sql[index - 1].isalnum() or sql[index - 1] == "_")
    after_index = index + length
    after_ok = after_index >= len(sql) or not (
        sql[after_index].isalnum() or sql[after_index] == "_"
    )
    return before_ok and after_ok


def split_sql_statements(sql: str) -> List[str]:
    """按分号拆分 SQL，忽略字符串、dollar-quote 与 BEGIN/END/DECLARE 块内的分号"""
    if not sql or not sql.strip():
        return []

    statements: List[str] = []
    current: List[str] = []
    i = 0
    n = len(sql)
    in_single = False
    in_double = False
    in_backtick = False
    dollar_tag: str | None = None
    block_depth = 0
    in_declare_section = False

    while i < n:
        if dollar_tag is None and not in_single and not in_double and not in_backtick:
            if _match_sql_word(sql, i, "DECLARE") and block_depth == 0:
                in_declare_section = True
            elif _match_sql_word(sql, i, "BEGIN"):
                in_declare_section = False
                block_depth += 1
            elif _match_sql_word(sql, i, "END"):
                after_end = sql[i + 3 :].lstrip()
                after_upper = after_end.upper()
                is_nested_end = after_upper.startswith(
                    ("IF", "LOOP", "CASE", "WHILE", "REPEAT")
                )
                if not is_nested_end and block_depth > 0:
                    block_depth -= 1

            if sql[i] == "$":
                j = i + 1
                while j < n and sql[j] != "$" and (sql[j].isalnum() or sql[j] == "_"):
                    j += 1
                if j < n and sql[j] == "$":
                    dollar_tag = sql[i : j + 1]
                    current.append(dollar_tag)
                    i = j + 1
                    continue
            if sql[i] == "'":
                in_single = True
                current.append(sql[i])
                i += 1
                continue
            if sql[i] == '"':
                in_double = True
                current.append(sql[i])
                i += 1
                continue
            if sql[i] == "`":
                in_backtick = True
                current.append(sql[i])
                i += 1
                continue
            if sql[i] == ";" and block_depth == 0 and not in_declare_section:
                stmt = "".join(current).strip()
                if stmt:
                    statements.append(stmt)
                current = []
                i += 1
                continue
        elif dollar_tag is not None:
            if sql.startswith(dollar_tag, i):
                current.append(dollar_tag)
                i += len(dollar_tag)
                dollar_tag = None
                continue
        elif in_single:
            if sql[i] == "'" and i + 1 < n and sql[i + 1] == "'":
                current.append("''")
                i += 2
                continue
            if sql[i] == "'":
                in_single = False
            current.append(sql[i])
            i += 1
            continue
        elif in_double:
            if sql[i] == '"' and i + 1 < n and sql[i + 1] == '"':
                current.append('""')
                i += 2
                continue
            if sql[i] == '"':
                in_double = False
            current.append(sql[i])
            i += 1
            continue
        elif in_backtick:
            if sql[i] == "`" and i + 1 < n and sql[i + 1] == "`":
                current.append("``")
                i += 2
                continue
            if sql[i] == "`":
                in_backtick = False
            current.append(sql[i])
            i += 1
            continue

        current.append(sql[i])
        i += 1

    stmt = "".join(current).strip()
    if stmt:
        statements.append(stmt)
    return statements


def qualify_sqlserver_schema_tables(sql: str, schema: str) -> str:
    """
    为 SQL Server 中未带 schema 的 FROM/JOIN 表名补上 [schema].[table]。
    仅作 best-effort，复杂 SQL 仍建议在语句中写全限定名。
    """
    import re

    schema = (schema or "").strip()
    if not schema or schema.lower() == "dbo":
        return sql

    sch = schema.replace("]", "]]")

    def repl(match: re.Match) -> str:
        keyword = match.group(1)
        table = match.group(2)
        if "." in table or table.startswith("["):
            return match.group(0)
        return f"{keyword} [{sch}].[{table.replace(']', ']]')}]"

    return re.sub(
        r"(?i)\b(FROM|JOIN)\s+([a-zA-Z_][\w]*)\b(?!\s*\.|\s*\[)",
        repl,
        sql,
    )
