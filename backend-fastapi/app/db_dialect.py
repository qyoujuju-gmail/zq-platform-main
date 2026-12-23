#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库方言工具

集中管理平台库与 SQL 构建中的跨方言差异（含达梦 DM8）。

Alembic 迁移规范
----------------
新增 ``alembic/versions/*.py`` 时必须使用本模块的跨方言 helper，禁止硬编码
``now()``、``false``/``true``、``::text`` 等 PostgreSQL 专用语法。
详见 ``backend-fastapi/README.md`` 中「跨方言迁移规范（必读）」章节。

常用 helper：``server_default_now``、``server_default_bool``、
``sql_bool_literal``、``sql_now_expr``、``sql_json_text_cast``、
``is_sqlserver``、``is_dameng``。
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any, List, Optional

from sqlalchemy import func, text
from sqlalchemy.sql import ColumnElement


def parse_json_value(value: Any, default: Any = None) -> Any:
    """解析 ORM JSON 字段（达梦等库可能返回 str 而非 dict/list）。"""
    if value is None:
        return default
    if isinstance(value, (dict, list)):
        return value
    if isinstance(value, str):
        text_value = value.strip()
        if not text_value:
            return default
        try:
            return json.loads(text_value)
        except json.JSONDecodeError:
            return default
    return value


def format_datetime_value(
    value: Any,
    fmt: str = "%Y-%m-%d %H:%M:%S",
    empty: str = "",
) -> str:
    """格式化 ORM 日期时间（达梦等库可能返回 str 而非 datetime）。"""
    if value is None:
        return empty
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return empty
        if len(text) >= 19 and text[4] == "-" and text[10] in (" ", "T"):
            return text[:19].replace("T", " ")
        try:
            parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
            return parsed.strftime(fmt)
        except ValueError:
            return text
    if isinstance(value, datetime):
        return value.strftime(fmt)
    if hasattr(value, "strftime"):
        return value.strftime(fmt)
    return str(value)


def normalize_db_type(db_type: Optional[str]) -> str:
    """将 db_type 别名归一化为标准引擎值。"""
    normalized = (db_type or "postgresql").lower().strip()
    if normalized in ("mssql", "sql server", "azure_sql", "azuresql", "azure sql"):
        return "sqlserver"
    if normalized in ("postgres", "psql"):
        return "postgresql"
    if normalized in ("dm", "dameng", "dm8"):
        return "dameng"
    return normalized


def is_azure_sql_product_type(db_type: Optional[str]) -> bool:
    """是否为产品层 Azure SQL 类型（存储值，执行前会归一化为 sqlserver）。"""
    raw = (db_type or "").lower().strip()
    return raw in ("azure_sql", "azuresql", "azure sql")


def canonicalize_stored_db_type(db_type: str) -> str:
    """校验并返回可写入库的产品层 db_type（保留 azure_sql 与引擎类型区分）。"""
    raw = (db_type or "").lower().strip()
    if is_azure_sql_product_type(raw):
        return "azure_sql"
    engine = normalize_db_type(db_type)
    if engine not in {"postgresql", "mysql", "sqlserver", "oracle", "dameng"}:
        raise ValueError(f"Unsupported db_type: {db_type}")
    return engine


def normalize_platform_db_type(db_type: Optional[str] = None) -> str:
    """平台主库 db_type（默认读取 settings）。"""
    if db_type is not None:
        return normalize_db_type(db_type)
    from app.config import settings

    return normalize_db_type(settings.DB_TYPE)


def is_dameng(db_type: Optional[str] = None) -> bool:
    return normalize_platform_db_type(db_type) == "dameng"


def is_sqlserver(db_type: Optional[str] = None) -> bool:
    return normalize_platform_db_type(db_type) == "sqlserver"


def escape_like(value: str) -> str:
    """转义 LIKE 通配符（%、_、\\），供跨方言模糊匹配使用。"""
    return (
        (value or "")
        .replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )


def case_insensitive_like(
    column: ColumnElement,
    keyword: str,
    *,
    already_escaped: bool = False,
) -> ColumnElement:
    """跨方言大小写不敏感模糊匹配（func.lower + LIKE ESCAPE）。

    Oracle / 达梦默认 LIKE 大小写敏感；统一 lower() 保证各库行为一致。
    keyword 默认会自动 escape；若已转义请传 already_escaped=True。
    """
    escaped = keyword if already_escaped else escape_like(keyword)
    pattern = f"%{escaped.lower()}%"
    return func.lower(column).like(pattern, escape="\\")


def case_insensitive_prefix_like(
    column: ColumnElement,
    keyword: str,
    *,
    already_escaped: bool = False,
) -> ColumnElement:
    """跨方言大小写不敏感前缀匹配（用于相关度排序等）。"""
    escaped = keyword if already_escaped else escape_like(keyword)
    pattern = f"{escaped.lower()}%"
    return func.lower(column).like(pattern, escape="\\")


def is_oracle_like(db_type: Optional[str] = None) -> bool:
    """达梦与 Oracle 在 DML/标识符/分页上行为接近。"""
    normalized = normalize_db_type(db_type) if db_type else normalize_platform_db_type()
    return normalized in ("oracle", "dameng")


def get_platform_schema() -> Optional[str]:
    """平台库默认 schema。

    - PostgreSQL：未配置 DB_SCHEMA 时为 public
    - SQL Server：未配置时为 dbo
    - 达梦：未配置 DB_SCHEMA 时回退为 DB_USER（大写）
    """
    from app.config import settings

    configured = (settings.DB_SCHEMA or "").strip()
    if configured:
        return configured

    db = normalize_platform_db_type()
    if db == "postgresql":
        return "public"
    if db == "sqlserver":
        return "dbo"
    if db == "dameng":
        user = (settings.DB_USER or "").strip()
        return user.upper() if user else None
    return None


def build_platform_session_schema_sql(db_type: Optional[str] = None) -> Optional[str]:
    """生成连接后设置会话 schema 的 SQL（达梦 CURRENT_SCHEMA / PG search_path）。"""
    from app.config import settings

    db = normalize_db_type(db_type) if db_type else normalize_platform_db_type()
    schema = get_platform_schema()
    if not schema:
        return None

    if db == "dameng":
        from core.database_manager.sql_utils import quote_identifier

        return (
            f"ALTER SESSION SET CURRENT_SCHEMA = "
            f"{quote_identifier(schema, 'dameng')}"
        )

    if db == "postgresql" and (settings.DB_SCHEMA or "").strip():
        from core.database_manager.sql_utils import quote_identifier

        return (
            f"SET search_path TO {quote_identifier(schema, 'postgresql')}, public"
        )

    return None


def apply_platform_session_schema_sync(dbapi_conn) -> None:
    """在 DBAPI 连接上同步执行 schema 会话设置（用于 SQLAlchemy connect 事件）。"""
    import inspect

    sql = build_platform_session_schema_sql()
    if not sql:
        return
    cursor = dbapi_conn.cursor()
    try:
        result = cursor.execute(sql)
        if inspect.isawaitable(result):
            from sqlalchemy.util._concurrency_py3k import await_only

            await_only(result)
    finally:
        close_fn = getattr(cursor, "close", None)
        if close_fn is not None:
            close_result = close_fn()
            if inspect.isawaitable(close_result):
                from sqlalchemy.util._concurrency_py3k import await_only

                await_only(close_result)


async def apply_platform_session_schema_async(conn) -> None:
    """在异步连接上执行 schema 会话设置（用于 bootstrap 等）。"""
    sql = build_platform_session_schema_sql()
    if not sql:
        return
    await conn.execute(text(sql))


async def dameng_table_exists_async(conn, table_name: str) -> bool:
    """达梦 ALL_TABLES 按 owner+表名判断对象是否存在（user_tables 在 SYSDBA 下不可靠）。"""
    schema = get_platform_schema()
    if not schema:
        return False
    result = await conn.execute(
        text(
            "SELECT COUNT(*) FROM ALL_TABLES "
            "WHERE UPPER(OWNER) = UPPER(:owner) "
            "AND UPPER(TABLE_NAME) = UPPER(:table)"
        ),
        {"owner": schema, "table": table_name},
    )
    return (result.scalar() or 0) > 0


async def dameng_is_alembic_stamped_async(conn) -> bool:
    """alembic_version 是否已有版本号（表不存在或为空视为未 stamp）。"""
    try:
        result = await conn.execute(
            text(
                "SELECT COUNT(*) FROM alembic_version "
                "WHERE version_num IS NOT NULL"
            )
        )
        return (result.scalar() or 0) > 0
    except Exception:
        return False


def server_default_now():
    """跨方言时间戳列默认值（用于 Alembic migration / ORM）。

    禁止在迁移中写 ``sa.text('now()')`` — PostgreSQL 的 ``now()`` 在 SQL Server 上
    会报错：``'now' is not a recognized built-in function``。

    用法（migration）::

        from app.db_dialect import server_default_now

        sa.Column('sys_create_datetime', sa.DateTime(), server_default=server_default_now())

    各库实际 DDL：统一为 ``DEFAULT CURRENT_TIMESTAMP``（PG / MySQL / SQL Server 均支持）。
    详见 backend-fastapi/README.md「跨方言迁移规范」。
    """
    return text("CURRENT_TIMESTAMP")


def server_default_bool(value: bool = False):
    """跨方言布尔列 server_default（用于 Alembic migration / ORM）。

    禁止写 ``server_default=sa.text('false')`` 或 ``server_default='true'`` 字符串。

    - SQL Server (BIT)：``0`` / ``1``
    - PostgreSQL / MySQL：``false`` / ``true``

    用法::

        from app.db_dialect import server_default_bool

        sa.Column('enabled', sa.Boolean(), server_default=server_default_bool(True))
    """
    if is_sqlserver():
        return text("1" if value else "0")
    return text("true" if value else "false")


def sql_bool_literal(value: bool, db_type: Optional[str] = None) -> str:
    """原始 SQL 中的布尔字面量（用于 ``op.execute()`` 数据回填）。

    禁止在 SQL 字符串中直接写 ``false`` / ``true``，SQL Server 会将其解析为列名。

    用法::

        from app.db_dialect import sql_bool_literal

        false_lit = sql_bool_literal(False)
        op.execute(f"UPDATE t SET enabled = {false_lit} WHERE enabled IS NULL")
        op.execute(f"SELECT id FROM t WHERE is_deleted = {false_lit}")
    """
    if normalize_platform_db_type(db_type) == "sqlserver":
        return "1" if value else "0"
    return "true" if value else "false"


def sql_now_expr(db_type: Optional[str] = None) -> str:
    """原始 SQL 中的当前时间表达式（用于 ``op.execute()`` 回填）。

    禁止在 SQL 字符串中直接写 ``now()``。

    - SQL Server：``GETDATE()``
    - PostgreSQL / MySQL：``now()``

    用法::

        from app.db_dialect import sql_now_expr

        now_expr = sql_now_expr()
        op.execute(f"INSERT INTO t (created_at) SELECT COALESCE(old_at, {now_expr}) FROM src")
    """
    if normalize_platform_db_type(db_type) == "sqlserver":
        return "GETDATE()"
    return "now()"


def sql_json_text_cast(column: str, db_type: Optional[str] = None) -> str:
    """将 JSON 列转为文本用于比较（用于 ``op.execute()`` 原始 SQL）。

    禁止写 PostgreSQL 专用的 ``column::text``。

    - SQL Server：``CAST(column AS NVARCHAR(MAX))``
    - PostgreSQL：``column::text``

    用法::

        from app.db_dialect import sql_json_text_cast

        json_text = sql_json_text_cast('config')
        op.execute(f"SELECT id FROM t WHERE {json_text} = '{{}}' OR {json_text} IS NULL")
    """
    if normalize_platform_db_type(db_type) == "sqlserver":
        return f"CAST({column} AS NVARCHAR(MAX))"
    return f"{column}::text"


def patch_mssql_unicode_compiler() -> None:
    """SQL Server Unicode 补丁：DDL 编译 + ORM 参数绑定。

    1. DDL：``String``/``Text`` 建表时编译为 ``NVARCHAR``（Alembic）
    2. 绑定：pyodbc 参数使用 ``SQL_WVARCHAR`` 而非 ``SQL_VARCHAR``（ORM 写入）

    仅改列类型不够；ORM 仍按窄字符绑定时中文会变成 ``?``。
    """
    from sqlalchemy.sql import sqltypes
    from sqlalchemy import util
    from sqlalchemy.dialects.mssql.base import MSTypeCompiler
    from sqlalchemy.dialects.mssql.pyodbc import (
        MSDialect_pyodbc,
        _UnicodeText_pyodbc,
        _Unicode_pyodbc,
    )

    if getattr(MSTypeCompiler, "_zq_unicode_patched", False):
        return

    def visit_VARCHAR(self, type_, **kw):
        return self.visit_NVARCHAR(type_, **kw)

    def visit_TEXT(self, type_, **kw):
        return self.visit_NVARCHAR(type_, **kw)

    def visit_CHAR(self, type_, **kw):
        return self.visit_NCHAR(type_, **kw)

    MSTypeCompiler.visit_VARCHAR = visit_VARCHAR
    MSTypeCompiler.visit_TEXT = visit_TEXT
    MSTypeCompiler.visit_CHAR = visit_CHAR

    # ORM insert/update：String/Text 走 Unicode 宽字符绑定
    MSDialect_pyodbc.colspecs = util.update_copy(
        MSDialect_pyodbc.colspecs,
        {
            sqltypes.String: _Unicode_pyodbc,
            sqltypes.Text: _UnicodeText_pyodbc,
            sqltypes.VARCHAR: _Unicode_pyodbc,
        },
    )

    MSTypeCompiler._zq_unicode_patched = True


def dameng_schema_name() -> str:
    """达梦平台 schema（与 URL 路径段 / 外部连接池 schema 一致）。"""
    from app.config import settings

    return (settings.DB_SCHEMA or settings.DB_USER or "").strip()


def sanitize_database_url(url: Optional[str]) -> str:
    """隐藏 DATABASE_URL 中的密码（日志 / 诊断用）。"""
    if not url:
        return ""
    try:
        from urllib.parse import urlsplit, urlunsplit

        parts = urlsplit(url)
        if parts.username is None:
            return url
        host = parts.hostname or ""
        if parts.port:
            host = f"{host}:{parts.port}"
        userinfo = parts.username
        if parts.password:
            userinfo = f"{userinfo}:***"
        netloc = f"{userinfo}@{host}" if userinfo else host
        return urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))
    except Exception:
        return "<invalid url>"


def dameng_connect_args(extra: Optional[dict] = None) -> dict:
    """达梦 dmAsync 连接参数（与 pools._dmasync_connect_kwargs 对齐）。"""
    from app.config import settings

    args = {
        "host": settings.DB_HOST,
        "port": settings.DB_PORT,
        "local_code": 1,
        "connection_timeout": 30,
        "login_timeout": 30000,
    }
    if extra:
        args.update(extra)
    return args


def create_platform_async_engine(**overrides):
    """创建平台库 AsyncEngine（bootstrap / entrypoint 与 database.py 对齐）。"""
    from sqlalchemy.ext.asyncio import create_async_engine

    from app.config import settings

    kwargs = {"echo": settings.DEBUG}
    if is_dameng():
        kwargs["connect_args"] = dameng_connect_args()
    kwargs.update(overrides)
    return create_async_engine(settings.DATABASE_URL, **kwargs)


def ensure_dameng_driver_available() -> None:
    """启动前检测达梦驱动是否已安装。"""
    try:
        import dmAsync  # noqa: F401
    except ImportError as exc:
        raise RuntimeError(
            "DB_TYPE=dameng 需要安装 dmPython、dmAsync 与 dmSQLAlchemy。"
            "请参考 backend-fastapi/docs/dameng-setup.md"
        ) from exc
    patch_dameng_sqlalchemy_dialect()


def patch_dameng_sqlalchemy_dialect() -> None:
    """修复社区版 dmPython 返回非数值 server_version 导致 dmSQLAlchemy 初始化失败。"""
    import re

    try:
        from dmSQLAlchemy import dmasync, dmpython
    except ImportError:
        return

    dialect_classes = [
        getattr(dmasync, "DMDialectAsync_dmasync", None),
        getattr(dmasync, "DMDialect_dmAsync", None),
        getattr(dmpython, "DMDialect_dmPython", None),
    ]

    for dialect_cls in dialect_classes:
        if dialect_cls is None or getattr(dialect_cls, "_zq_version_patched", False):
            continue

        original = dialect_cls._get_server_version_info

        def _make_patched(orig):
            def _patched_get_server_version_info(self, connection):
                try:
                    info = orig(self, connection)
                    if info and isinstance(info[0], int):
                        return info
                except Exception:
                    pass

                dbapi_conn = getattr(connection.connection, "dbapi_connection", None)
                if dbapi_conn is None:
                    dbapi_conn = connection.connection
                ver = getattr(dbapi_conn, "version", None) or getattr(
                    dbapi_conn, "server_version", ""
                )
                match = re.search(r"V(\d+)", str(ver), re.IGNORECASE)
                if match:
                    major = int(match.group(1))
                    return (major, 0, 0)
                return (8, 0, 0)

            return _patched_get_server_version_info

        dialect_cls._get_server_version_info = _make_patched(original)
        dialect_cls._zq_version_patched = True

    for dialect_cls in dialect_classes:
        if dialect_cls is None or getattr(dialect_cls, "_zq_connect_patched", False):
            continue
        original_create = dialect_cls.create_connect_args

        def _make_connect_patch(orig):
            def _patched_create_connect_args(self, url):
                from app.config import settings

                cargs, cparams = orig(self, url)
                # schema/database 不可传入 connect（部分驱动版本会 -70028）；
                # 连接后由 database.py connect 事件 ALTER SESSION 设置。
                cparams.pop("database", None)
                cparams.pop("schema", None)
                cparams.setdefault("host", settings.DB_HOST)
                cparams.setdefault("port", settings.DB_PORT)
                cparams.setdefault("local_code", 1)
                cparams.setdefault("connection_timeout", 30)
                cparams.setdefault("login_timeout", 30000)
                return cargs, cparams

            return _patched_create_connect_args

        dialect_cls.create_connect_args = _make_connect_patch(original_create)
        dialect_cls._zq_connect_patched = True


async def wait_dameng_connection(timeout: int = 60, interval: float = 2.0) -> None:
    """等待达梦 dmPython 连接可用（TCP 通不代表 dmPython 握手成功）。"""
    import asyncio
    import time

    from core.database_manager.handlers.pools import probe_dmasync_connection

    from app.config import settings

    ensure_dameng_driver_available()
    schema = dameng_schema_name()
    deadline = time.monotonic() + timeout
    attempt = 0
    last_error: Optional[Exception] = None
    while time.monotonic() < deadline:
        attempt += 1
        try:
            await probe_dmasync_connection(
                settings.DB_HOST,
                settings.DB_PORT,
                settings.DB_USER,
                settings.DB_PASSWORD,
                schema,
            )
            return
        except Exception as exc:
            last_error = exc
            remaining = max(0, int(deadline - time.monotonic()))
            print(
                f"  达梦 dmPython 探测 #{attempt} 失败 ({remaining}s 剩余): {exc}",
                flush=True,
            )
            await asyncio.sleep(interval)
    raise TimeoutError(
        f"达梦 dmPython 在 {timeout}s 内不可用: {last_error}"
    ) from last_error


def json_contains_expr(column: ColumnElement, value: Any, db_type: Optional[str] = None) -> ColumnElement:
    """JSON 数组/文档包含检查。"""
    db = normalize_db_type(db_type) if db_type else normalize_platform_db_type()
    target = [value] if not isinstance(value, list) else value

    if db == "mysql":
        json_value = json.dumps(target)
        return func.json_contains(column, json_value)
    if db == "sqlserver":
        search_value = json.dumps(value)
        return column.like(f"%{search_value}%")
    if db == "dameng":
        json_value = json.dumps(target)
        return func.json_contains(column, json_value)
    if db == "oracle":
        search_value = json.dumps(value)
        return column.like(f"%{search_value}%")

    from sqlalchemy import cast
    from sqlalchemy.dialects.postgresql import JSONB

    return cast(column, JSONB).contains(cast(target, JSONB))


def json_extract_expr(column: ColumnElement, key: str, db_type: Optional[str] = None) -> ColumnElement:
    """从 JSON 对象提取标量值。"""
    db = normalize_db_type(db_type) if db_type else normalize_platform_db_type()

    if db == "mysql":
        return func.json_unquote(func.json_extract(column, f"$.{key}"))
    if db in ("sqlserver", "dameng"):
        return func.json_value(column, f"$.{key}")
    if db == "oracle":
        return func.json_value(column, f"$.{key}")

    from sqlalchemy import cast
    from sqlalchemy.dialects.postgresql import JSONB

    return cast(column, JSONB)[key].astext


def json_has_key_expr(column: ColumnElement, key: str, db_type: Optional[str] = None) -> ColumnElement:
    """检查 JSON 对象是否包含指定键。"""
    db = normalize_db_type(db_type) if db_type else normalize_platform_db_type()

    if db == "mysql":
        return func.json_contains_path(column, "one", f"$.{key}")
    if db in ("sqlserver", "dameng", "oracle"):
        return func.json_value(column, f"$.{key}").isnot(None)

    from sqlalchemy import cast
    from sqlalchemy.dialects.postgresql import JSONB

    return cast(column, JSONB).has_key(key)


def json_remove_field_sql(
    column_sql: str,
    field_id: str,
    db_type: Optional[str] = None,
) -> str:
    """生成 JSON 字段删除片段（用于 raw SQL）。"""
    db = normalize_db_type(db_type) if db_type else normalize_platform_db_type()

    if db == "postgresql":
        return f'{column_sql} = {column_sql} - :field_id'
    if db == "dameng":
        return (
            f"{column_sql} = JSON_REMOVE({column_sql}, CONCAT('$.', :field_id))"
        )
    if db == "mysql":
        return (
            f"`values` = JSON_REMOVE(`values`, CONCAT('$.', :field_id))"
        )
    return (
        f"{column_sql} = JSON_REMOVE({column_sql}, CONCAT('$.', :field_id))"
    )


def json_has_field_condition(
    column_sql: str,
    db_type: Optional[str] = None,
) -> str:
    """生成 JSON 是否包含某键的条件片段（配合 :field_id 参数）。"""
    db = normalize_db_type(db_type) if db_type else normalize_platform_db_type()

    if db == "postgresql":
        return f'{column_sql} \\? :field_id'
    if db in ("mysql", "dameng"):
        return (
            f"JSON_CONTAINS_PATH({column_sql}, 'one', CONCAT('$.', :field_id))"
        )
    return f"JSON_VALUE({column_sql}, CONCAT('$.', :field_id)) IS NOT NULL"


def json_array_contains_any(column: ColumnElement, values: List[Any], db_type: Optional[str] = None) -> List[ColumnElement]:
    return [json_contains_expr(column, value, db_type=db_type) for value in values]


def coerce_datetime_result(value: Any) -> Any:
    """将达梦等库返回的时间字符串转为 datetime。"""
    if value is None or isinstance(value, datetime):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            return datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            pass
        if len(text) >= 19 and text[4] == "-" and text[10] in (" ", "T"):
            try:
                return datetime.strptime(text[:19].replace("T", " "), "%Y-%m-%d %H:%M:%S")
            except ValueError:
                pass
    return value


def _resolve_column_default(col) -> Any:
    """读取 SQLAlchemy Column 的 Python 侧默认值（用于 NULL JSON 回退）。"""
    default = col.default
    if default is None:
        return None
    arg = getattr(default, "arg", None)
    if arg is list or getattr(arg, "__name__", None) == "list":
        return []
    if arg is dict or getattr(arg, "__name__", None) == "dict":
        return {}
    if callable(arg):
        try:
            return arg()
        except TypeError:
            return None
    return arg if arg is not None else None


def coerce_json_column_value(value: Any, default: Any = None) -> Any:
    """规范 JSON 列：解析字符串，NULL 时使用默认值。"""
    if value is None:
        return default
    if isinstance(value, (dict, list)):
        return value
    if isinstance(value, str):
        parsed = parse_json_value(value, default)
        return default if parsed is None else parsed
    return value


def _column_value_kind(col_type) -> Optional[str]:
    from sqlalchemy.types import JSON, Date, DateTime

    seen = set()
    while col_type is not None and id(col_type) not in seen:
        seen.add(id(col_type))
        if isinstance(col_type, JSON):
            return "json"
        if isinstance(col_type, (DateTime, Date)):
            return "datetime"
        col_type = getattr(col_type, "impl", None)
    return None


def _coerce_dameng_orm_instance(target) -> None:
    """修正单条 ORM 实例上的 JSON / DateTime 列（达梦 refresh 后常为 str）。"""
    from sqlalchemy import inspect as sa_inspect

    try:
        insp = sa_inspect(target)
    except Exception:
        return
    mapper = getattr(insp, "mapper", None)
    if mapper is None:
        return
    for attr in mapper.column_attrs:
        key = attr.key
        val = getattr(target, key, None)
        col = attr.columns[0]
        kind = _column_value_kind(col.type)
        if kind == "json":
            fallback = _resolve_column_default(col)
            if val is None:
                if fallback is not None:
                    setattr(target, key, fallback)
            elif isinstance(val, str):
                parsed = parse_json_value(val, None)
                if parsed is None:
                    if fallback is not None:
                        setattr(target, key, fallback)
                else:
                    setattr(target, key, parsed)
        elif kind == "datetime" and isinstance(val, str):
            coerced = coerce_datetime_result(val)
            if isinstance(coerced, datetime):
                setattr(target, key, coerced)


def register_dameng_orm_result_coercion(base) -> None:
    """达梦 ORM 加载/刷新后统一修正 JSON / DateTime 字段类型。"""
    if not is_dameng():
        return

    from sqlalchemy import event

    @event.listens_for(base, "load", propagate=True)
    def _coerce_dameng_orm_on_load(target, context):
        _coerce_dameng_orm_instance(target)

    @event.listens_for(base, "refresh", propagate=True)
    def _coerce_dameng_orm_on_refresh(target, context, attrs):
        _coerce_dameng_orm_instance(target)
