#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""外部数据库连接池（按连接目标复用）"""
import asyncio
import hashlib
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

_POOL_MAX_SIZE = 5
_POOL_ACQUIRE_TIMEOUT = 30.0
_pool_lock = asyncio.Lock()


def _pool_identity(user: str, password: str) -> str:
    """生成连接池身份标识（含密码摘要，避免换密后复用旧池）"""
    digest = hashlib.sha256(f"{user or ''}\0{password or ''}".encode()).hexdigest()[:12]
    return f"{user or '-'}#{digest}"


_pg_pool_cache: Dict[str, Any] = {}
_mysql_pool_cache: Dict[str, Any] = {}
_mssql_pool_cache: Dict[str, Any] = {}
_oracle_pool_cache: Dict[str, Any] = {}
_dameng_pool_cache: Dict[str, Any] = {}


def _dmasync_connect_kwargs(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str = "",
) -> dict:
    """构建 dmAsync.connect 参数。

    database/schema 不可传入 connect（部分驱动版本会 -70028）；
    连接后通过 ALTER SESSION SET CURRENT_SCHEMA 设置。
    """
    _ = database
    return {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "local_code": 1,
        "connection_timeout": 30,
        "login_timeout": 30000,
    }


async def _apply_dmasync_session_schema(conn, schema: str = "") -> None:
    """连接建立后设置达梦 schema（与 SQLAlchemy 路径一致）。"""
    name = (schema or "").strip()
    if not name:
        from app.db_dialect import build_platform_session_schema_sql

        sql = build_platform_session_schema_sql()
        if not sql:
            return
    else:
        from core.database_manager.sql_utils import quote_identifier

        sql = (
            f"ALTER SESSION SET CURRENT_SCHEMA = "
            f"{quote_identifier(name.upper(), 'dameng')}"
        )
    cursor = await conn.cursor()
    try:
        await cursor.execute(sql)
    finally:
        await cursor.close()


class _DmAsyncSimplePool:
    """达梦 dmAsync 简易连接池（按目标复用连接）"""

    def __init__(
        self,
        host: str,
        port: int,
        user: str,
        password: str,
        database: str,
        max_size: int = _POOL_MAX_SIZE,
    ):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database or ""
        self.max_size = max_size
        self._free: asyncio.Queue = asyncio.Queue()
        self._size = 0
        self._closed = False

    async def acquire(self):
        import dmAsync

        if self._closed:
            raise RuntimeError("Dameng pool is closed")
        try:
            return self._free.get_nowait()
        except asyncio.QueueEmpty:
            pass
        if self._size < self.max_size:
            self._size += 1
            try:
                return await dmAsync.connect(
                    **_dmasync_connect_kwargs(
                        self.host,
                        self.port,
                        self.user,
                        self.password,
                        self.database,
                    )
                )
            except Exception:
                self._size -= 1
                raise
        try:
            return await asyncio.wait_for(self._free.get(), timeout=_POOL_ACQUIRE_TIMEOUT)
        except asyncio.TimeoutError as exc:
            raise TimeoutError(
                f"Dameng connection pool exhausted (max={self.max_size}), "
                "please retry later"
            ) from exc

    async def release(self, conn) -> None:
        if self._closed:
            try:
                await conn.close()
            except Exception:
                pass
            return
        await self._free.put(conn)

    async def close(self) -> None:
        self._closed = True
        while not self._free.empty():
            conn = await self._free.get()
            try:
                await conn.close()
            except Exception as exc:
                logger.warning("Failed to close dmAsync connection: %s", exc)
        self._size = 0


async def get_dmasync_pool(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
):
    db_name = database or ""
    key = f"dameng://{_pool_identity(user, password)}@{host}:{port}/{db_name}"
    async with _pool_lock:
        pool = _dameng_pool_cache.get(key)
        if pool is None or getattr(pool, "_closed", False):
            pool = _DmAsyncSimplePool(host, port, user, password, db_name)
            _dameng_pool_cache[key] = pool
            logger.debug("Created dmAsync pool: %s (max=%s)", key, _POOL_MAX_SIZE)
        return pool


async def probe_dmasync_connection(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
) -> None:
    """单次达梦探测"""
    import dmAsync

    conn = await dmAsync.connect(
        **_dmasync_connect_kwargs(host, port, user, password, database)
    )
    try:
        await _apply_dmasync_session_schema(conn, database)
        cursor = await conn.cursor()
        try:
            await cursor.execute("SELECT 1 FROM DUAL")
        finally:
            await cursor.close()
    finally:
        await conn.close()


async def get_asyncpg_pool(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
):
    import asyncpg

    db_name = database or "postgres"
    key = f"pg://{_pool_identity(user, password)}@{host}:{port}/{db_name}"
    async with _pool_lock:
        pool = _pg_pool_cache.get(key)
        if pool is None or getattr(pool, "_closed", False):
            pool = await asyncpg.create_pool(
                host=host,
                port=port,
                user=user,
                password=password,
                database=db_name,
                min_size=0,
                max_size=_POOL_MAX_SIZE,
                timeout=10,
                command_timeout=60,
            )
            _pg_pool_cache[key] = pool
            logger.debug("Created asyncpg pool: %s (max=%s)", key, _POOL_MAX_SIZE)
        return pool


async def get_aiomysql_pool(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
):
    import aiomysql

    db_name = database or ""
    key = f"mysql://{_pool_identity(user, password)}@{host}:{port}/{db_name}"
    async with _pool_lock:
        pool = _mysql_pool_cache.get(key)
        if pool is None or pool.closed:
            pool = await aiomysql.create_pool(
                host=host,
                port=port,
                user=user,
                password=password,
                db=db_name,
                charset="utf8mb4",
                autocommit=True,
                minsize=0,
                maxsize=_POOL_MAX_SIZE,
                connect_timeout=10,
            )
            _mysql_pool_cache[key] = pool
            logger.debug("Created aiomysql pool: %s (max=%s)", key, _POOL_MAX_SIZE)
        return pool


def _odbc_quote_value(value: str) -> str:
    """对含特殊字符的 ODBC 连接串字段值做大括号转义。"""
    text = value or ""
    if any(ch in text for ch in (";", "{", "}", "=")):
        return "{" + text.replace("}", "}}") + "}"
    return text


def build_mssql_dsn(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
    extra_options: Optional[Dict[str, Any]] = None,
) -> str:
    opts = dict(extra_options or {})
    driver = opts.get("odbc_driver", "ODBC Driver 18 for SQL Server")
    db_name = database or "master"
    host_l = (host or "").lower().strip()
    is_azure_host = host_l.endswith(".database.windows.net") or host_l.endswith(
        ".database.secure.windows.net"
    )
    if is_azure_host:
        if "encrypt" not in opts or opts.get("encrypt") in (None, ""):
            opts["encrypt"] = "yes"
        if "trust_server_certificate" not in opts or opts.get("trust_server_certificate") in (None, ""):
            opts["trust_server_certificate"] = "no"

    auth_raw = opts.get("authentication")
    authentication = ""
    if auth_raw not in (None, ""):
        try:
            from core.database_connection.service import normalize_azure_authentication

            authentication = normalize_azure_authentication(auth_raw)
        except ValueError:
            authentication = str(auth_raw).strip()

    encrypt = opts.get("encrypt", "yes")
    trust = opts.get("trust_server_certificate", "yes")
    parts = [
        f"DRIVER={{{driver}}};",
        f"SERVER={host},{port};",
        f"DATABASE={_odbc_quote_value(db_name)};",
        f"UID={_odbc_quote_value(user)};",
        f"PWD={_odbc_quote_value(password)};",
        f"Encrypt={encrypt};",
        f"TrustServerCertificate={trust};",
    ]
    if authentication:
        parts.append(f"Authentication={authentication};")
    return "".join(parts)


async def get_aioodbc_pool(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
    extra_options: Optional[Dict[str, Any]] = None,
):
    import aioodbc

    db_name = database or "master"
    opts = extra_options or {}
    # 加密/认证选项参与池 key，避免不同认证方式复用错误 DSN
    enc = str(opts.get("encrypt", "yes")).lower()
    trust = str(opts.get("trust_server_certificate", "yes")).lower()
    auth = str(opts.get("authentication") or "").strip() or "-"
    key = (
        f"mssql://{_pool_identity(user, password)}@{host}:{port}/{db_name}"
        f"?e={enc}&t={trust}&a={auth}"
    )
    async with _pool_lock:
        pool = _mssql_pool_cache.get(key)
        if pool is None or pool.closed:
            dsn = build_mssql_dsn(host, port, user, password, db_name, extra_options)
            pool = await aioodbc.create_pool(
                dsn=dsn,
                minsize=0,
                maxsize=_POOL_MAX_SIZE,
                autocommit=True,
            )
            _mssql_pool_cache[key] = pool
            logger.debug("Created aioodbc pool: %s (max=%s)", key, _POOL_MAX_SIZE)
        return pool


def build_oracle_dsn(host: str, port: int, service_name: str) -> str:
    import oracledb

    service = service_name or "ORCL"
    return oracledb.make_dsn(host, port, service_name=service)


async def get_oracledb_pool(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
    extra_options: Optional[Dict[str, Any]] = None,
):
    import oracledb

    service = database or (extra_options or {}).get("service_name") or "ORCL"
    key = f"oracle://{_pool_identity(user, password)}@{host}:{port}/{service}"
    async with _pool_lock:
        pool = _oracle_pool_cache.get(key)
        if pool is None or (hasattr(pool, "opened") and not pool.opened):
            dsn = build_oracle_dsn(host, port, service)
            pool = oracledb.create_pool_async(
                user=user,
                password=password,
                dsn=dsn,
                min=0,
                max=_POOL_MAX_SIZE,
            )
            await pool.open()
            _oracle_pool_cache[key] = pool
            logger.debug("Created oracledb pool: %s (max=%s)", key, _POOL_MAX_SIZE)
        return pool


async def probe_asyncpg_connection(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
) -> None:
    """单次 PostgreSQL 探测（不走连接池，避免多 worker 下池缓存导致测试结果抖动）"""
    import asyncpg

    conn = await asyncpg.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database or "postgres",
        timeout=10,
    )
    try:
        await conn.execute("SELECT 1")
    finally:
        await conn.close()


async def probe_aiomysql_connection(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
) -> None:
    """单次 MySQL 探测"""
    import aiomysql

    conn = await aiomysql.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        db=database or "",
        charset="utf8mb4",
        connect_timeout=10,
    )
    try:
        async with conn.cursor() as cursor:
            await cursor.execute("SELECT 1")
    finally:
        conn.close()


async def probe_aioodbc_connection(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
    extra_options: Optional[Dict[str, Any]] = None,
) -> None:
    """单次 SQL Server 探测"""
    import aioodbc

    dsn = build_mssql_dsn(host, port, user, password, database or "master", extra_options)
    conn = await aioodbc.connect(dsn=dsn, timeout=10)
    try:
        async with conn.cursor() as cursor:
            await cursor.execute("SELECT 1")
    finally:
        await conn.close()


async def probe_oracledb_connection(
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
    extra_options: Optional[Dict[str, Any]] = None,
) -> None:
    """单次 Oracle 探测"""
    import oracledb

    service = database or (extra_options or {}).get("service_name") or "ORCL"
    dsn = build_oracle_dsn(host, port, service)
    conn = await oracledb.connect_async(user=user, password=password, dsn=dsn)
    try:
        async with conn.cursor() as cursor:
            await cursor.execute("SELECT 1 FROM DUAL")
    finally:
        await conn.close()


async def close_all_manager_pools() -> None:
    """关闭所有外部数据库连接池（应用 shutdown 时调用）"""
    async with _pool_lock:
        for key, pool in list(_pg_pool_cache.items()):
            try:
                await pool.close()
            except Exception as exc:
                logger.warning("Failed to close asyncpg pool %s: %s", key, exc)
        _pg_pool_cache.clear()

        for key, pool in list(_mysql_pool_cache.items()):
            try:
                pool.close()
                await pool.wait_closed()
            except Exception as exc:
                logger.warning("Failed to close aiomysql pool %s: %s", key, exc)
        _mysql_pool_cache.clear()

        for key, pool in list(_mssql_pool_cache.items()):
            try:
                pool.close()
                await pool.wait_closed()
            except Exception as exc:
                logger.warning("Failed to close aioodbc pool %s: %s", key, exc)
        _mssql_pool_cache.clear()

        for key, pool in list(_oracle_pool_cache.items()):
            try:
                await pool.close()
            except Exception as exc:
                logger.warning("Failed to close oracledb pool %s: %s", key, exc)
        _oracle_pool_cache.clear()

        for key, pool in list(_dameng_pool_cache.items()):
            try:
                await pool.close()
            except Exception as exc:
                logger.warning("Failed to close dmAsync pool %s: %s", key, exc)
        _dameng_pool_cache.clear()
