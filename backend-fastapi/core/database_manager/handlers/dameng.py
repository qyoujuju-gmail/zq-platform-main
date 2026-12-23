#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""达梦 DM8 异步处理器（dmAsync pool，元数据查询与 Oracle 兼容）"""
import logging
from typing import Any, Dict, List, Optional

from core.database_manager.handlers.common import (
    format_connection_error,
    format_size,
    is_user_visible_table,
    log_database_connect_failure,
    normalize_oracle_column_row,
    normalize_oracle_constraint_type,
    build_oracle_foreign_key_definition,
    oracle_dictionary_table_params,
    serialize_row,
)
from core.database_manager.handlers.oracle import OracleHandler, _ORACLE_SYSTEM_SCHEMAS
from core.database_manager.handlers.pools import get_dmasync_pool
from core.database_manager.sql_utils import (
    build_create_dameng_schema_sql,
    build_create_dameng_user_sql,
    build_drop_dameng_schema_sql,
    DAMENG_PWD_MIN_LEN,
    quote_identifier,
    quote_table,
    split_sql_statements,
)
from utils.sql_param_compile import (
    compile_sql_with_named_params,
    extract_sql_param_names,
    filter_params_for_sql,
)

logger = logging.getLogger(__name__)

_DAMENG_SYSTEM_SCHEMAS = _ORACLE_SYSTEM_SCHEMAS + (
    "SYSSSO",
    "SYSAUDITOR",
    "CTISYS",
)


def _literal_in_list(values: tuple) -> str:
    """生成 SQL IN 字面量列表（系统 schema 白名单，避免 dm 绑定参数兼容问题）。"""
    return ", ".join(f"'{value}'" for value in values)


def _table_name_matches(stored: str, requested: str) -> bool:
    return (stored or "").upper() == (requested or "").upper()


class DamengHandler(OracleHandler):
    """达梦 DM8 异步处理器"""

    dialect: str = "dameng"

    @property
    def default_schema(self) -> str:
        schema = (self.extra_options or {}).get("schema") or ""
        if schema:
            return str(schema).strip().upper()
        return (self.user or "").upper()

    def _virtual_database_name(self) -> str:
        configured = (self.database or "").strip()
        if configured:
            return configured
        return "DAMENG"

    async def _release_connection(self) -> None:
        if self.conn and self._pool:
            try:
                await self._pool.release(self.conn)
            except Exception as exc:
                logger.warning("Error releasing Dameng connection: %s", exc)
        self.conn = None
        self._pool = None

    async def connect(self, database: str = None) -> bool:
        _ = database
        try:
            await self._release_connection()
            pool = await get_dmasync_pool(
                self.host,
                self.port,
                self.user,
                self.password,
                self.database,
            )
            self._pool = pool
            self.conn = await pool.acquire()
            self._last_connect_error = None
            return True
        except Exception as e:
            self._last_connect_error = format_connection_error(e)
            log_database_connect_failure(
                db_type="dameng",
                host=self.host,
                port=self.port,
                user=self.user,
                database=self.database,
                detail=self._last_connect_error,
            )
            self.conn = None
            self._pool = None
            return False

    def _prepare_sql(self, query: str, params: dict = None) -> tuple[str, dict]:
        """dmAsync 命名绑定兼容性差，将 :name 参数编译为字面量后执行。"""
        params = params or {}
        if extract_sql_param_names(query):
            query = compile_sql_with_named_params(
                query,
                filter_params_for_sql(query, params),
                "dameng",
            )
            params = {}
        return query, params

    async def _execute_query(self, query: str, params: dict = None) -> List[Dict[str, Any]]:
        query, params = self._prepare_sql(query, params)
        cursor = await self.conn.cursor()
        try:
            await cursor.execute(query, params)
            if not cursor.description:
                return []
            columns = [col[0].lower() for col in cursor.description]
            rows = await cursor.fetchall()
            return [dict(zip(columns, row)) for row in rows]
        finally:
            await cursor.close()

    async def _execute_command(self, command: str, params: dict = None) -> int:
        command, params = self._prepare_sql(command, params)
        cursor = await self.conn.cursor()
        try:
            await cursor.execute(command, params)
            return cursor.rowcount or 0
        finally:
            await cursor.close()

    async def commit_transaction(self) -> None:
        if not self._in_transaction:
            return
        try:
            await self.conn.commit()
        finally:
            self._in_transaction = False
            await self.close()

    async def rollback_transaction(self) -> None:
        if not self._in_transaction:
            return
        try:
            await self.conn.rollback()
        finally:
            self._in_transaction = False
            await self.close()

    async def _current_user_schema_fallback(self) -> List[Dict[str, Any]]:
        owner = self.default_schema
        count_rows = await self._execute_query(
            "SELECT COUNT(*) AS tables_count FROM user_tables"
        )
        tables_count = count_rows[0]["tables_count"] if count_rows else 0
        return [{"name": owner, "owner": owner, "tables_count": tables_count}]

    async def get_databases(self) -> List[Dict[str, Any]]:
        """达梦返回虚拟 database（实例名，不使用登录用户名）。"""
        try:
            if not await self.connect():
                return []
            db_name = self._virtual_database_name()
            count_rows = await self._execute_query(
                "SELECT COUNT(*) AS tables_count FROM user_tables"
            )
            tables_count = count_rows[0]["tables_count"] if count_rows else 0
            return [
                {
                    "name": db_name,
                    "owner": self.user,
                    "encoding": "UTF-8",
                    "collation": None,
                    "size": "0 bytes",
                    "size_bytes": 0,
                    "description": "Dameng database instance",
                    "tables_count": tables_count,
                }
            ]
        except Exception as e:
            logger.error("Failed to get databases: %s", e)
            return []
        finally:
            await self.close()

    async def create_schema(
        self,
        name: str,
        database: str = None,
        owner: str = None,
        password: str = None,
        **kwargs,
    ) -> bool:
        _ = database, kwargs
        try:
            if not await self.connect():
                return False
            if (password or "").strip():
                command = build_create_dameng_user_sql(name, password.strip())
            else:
                command = build_create_dameng_schema_sql(name, owner)
            await self._execute_command(command)
            return True
        except Exception as e:
            err = str(e)
            if "-2124" in err or "已存在" in err or "already exists" in err.lower():
                return True
            if "-2504" in err or "密码长度不符合要求" in err:
                raise ValueError(
                    f"达梦密码不符合服务器口令策略，请使用至少 {DAMENG_PWD_MIN_LEN} 位密码"
                    "（若仍失败，可尝试包含大写字母与数字，如 Dameng123）"
                ) from e
            logger.error("Failed to create schema %s: %s", name, e)
            raise
        finally:
            await self.close()

    async def drop_schema(
        self, name: str, database: str = None, cascade: bool = True, **kwargs
    ) -> bool:
        _ = database, kwargs
        try:
            if not await self.connect():
                return False
            command = build_drop_dameng_schema_sql(name, cascade)
            await self._execute_command(command)
            return True
        except Exception as e:
            logger.error("Failed to drop schema %s: %s", name, e)
            raise
        finally:
            await self.close()

    async def _set_current_schema(self, schema_name: str) -> None:
        schema = (schema_name or "").strip().upper()
        if not schema:
            return
        await self._execute_command(
            f"ALTER SESSION SET CURRENT_SCHEMA = {quote_identifier(schema, 'dameng')}"
        )

    async def _resolve_dictionary_table_name(
        self, schema_name: str, table_name: str
    ) -> Optional[str]:
        """达梦 dmAsync 对多绑定参数兼容较差，仅用 :owner 查询后在 Python 中匹配表名。"""
        params = oracle_dictionary_table_params(
            schema_name or self.default_schema, table_name
        )
        schema = params["owner"]
        requested = params["table_name"]
        if not requested:
            return None

        try:
            if not self.conn and not await self.connect():
                return None

            rows = await self._execute_query(
                "SELECT table_name FROM all_tables WHERE owner = :owner",
                {"owner": schema},
            )
            for row in rows:
                stored = row.get("table_name") or ""
                if _table_name_matches(stored, requested):
                    return stored

            current_schema = (self.default_schema or self.user or "").upper()
            if schema == current_schema:
                rows = await self._execute_query("SELECT table_name FROM user_tables")
                for row in rows:
                    stored = row.get("table_name") or ""
                    if _table_name_matches(stored, requested):
                        return stored
        except Exception as exc:
            logger.warning(
                "Dameng resolve table name failed [%s.%s]: %s",
                schema,
                requested,
                exc,
            )
        return None

    async def _fetch_primary_key_columns(
        self, schema: str, resolved_table: str
    ) -> set:
        pk_names: set = set()
        try:
            rows = await self._execute_query(
                """
                SELECT cons.table_name, cols.column_name
                FROM all_constraints cons
                JOIN all_cons_columns cols
                  ON cons.constraint_name = cols.constraint_name
                 AND cons.owner = cols.owner
                WHERE cons.constraint_type = 'P'
                  AND cons.owner = :owner
                ORDER BY cols.position
                """,
                {"owner": schema},
            )
            for row in rows:
                if _table_name_matches(row.get("table_name", ""), resolved_table):
                    pk_names.add((row.get("column_name") or "").upper())
        except Exception as exc:
            logger.debug("Dameng PK lookup skipped: %s", exc)
        return pk_names

    async def _fetch_json_column_names(
        self, schema: str, resolved_table: str
    ) -> set:
        """识别 JSON 列：ALL_JSON_COLUMNS + IS JSON 检查约束（底层常为 BLOB）。"""
        json_names: set = set()

        view_queries = [
            (
                """
                SELECT table_name, column_name
                FROM all_json_columns
                WHERE owner = :owner
                """,
                {"owner": schema},
            ),
            (
                """
                SELECT table_name, column_name
                FROM user_json_columns
                """,
                None,
            ),
        ]
        for query, params in view_queries:
            try:
                rows = await self._execute_query(query, params)
                for row in rows:
                    if _table_name_matches(row.get("table_name", ""), resolved_table):
                        json_names.add((row.get("column_name") or "").upper())
                if json_names:
                    return json_names
            except Exception as exc:
                logger.debug("Dameng ALL_JSON_COLUMNS lookup skipped: %s", exc)

        try:
            rows = await self._execute_query(
                """
                SELECT cc.table_name, cc.column_name, cons.search_condition
                FROM all_cons_columns cc
                JOIN all_constraints cons
                  ON cons.owner = cc.owner
                 AND cons.constraint_name = cc.constraint_name
                WHERE cons.owner = :owner
                  AND cons.constraint_type = 'C'
                """,
                {"owner": schema},
            )
            for row in rows:
                if not _table_name_matches(row.get("table_name", ""), resolved_table):
                    continue
                condition = (row.get("search_condition") or "").upper()
                if " IS JSON" in condition or condition.endswith("IS JSON"):
                    json_names.add((row.get("column_name") or "").upper())
        except Exception as exc:
            logger.debug("Dameng JSON CHECK constraint lookup skipped: %s", exc)

        return json_names

    async def _fetch_column_comment_map(
        self, schema: str, resolved_table: str
    ) -> Dict[str, str]:
        """读取列注释（大小写不敏感匹配，避免 JOIN 漏掉注释）。"""
        comment_map: Dict[str, str] = {}
        queries = [
            (
                """
                SELECT table_name, column_name, comments
                FROM all_col_comments
                WHERE owner = :owner
                """,
                {"owner": schema},
            ),
            (
                """
                SELECT table_name, column_name, comments
                FROM user_col_comments
                """,
                None,
            ),
        ]
        for query, params in queries:
            try:
                rows = await self._execute_query(query, params)
                for row in rows:
                    if not _table_name_matches(row.get("table_name", ""), resolved_table):
                        continue
                    column_name = (row.get("column_name") or "").strip()
                    comments = row.get("comments")
                    if column_name and comments:
                        comment_map[column_name.upper()] = comments
                if comment_map:
                    return comment_map
            except Exception as exc:
                logger.debug("Dameng column comments lookup skipped: %s", exc)
        return comment_map

    async def execute_ddl(
        self, sql: str, database: str = None, schema_name: str = None
    ) -> Dict[str, Any]:
        """达梦 COMMENT ON 需在 CREATE TABLE 提交后单独执行。"""
        try:
            if not await self.connect(database):
                return {"success": False, "message": "数据库连接失败", "affected_rows": 0}

            schema = (schema_name or self.default_schema or "").strip()
            if schema:
                await self._set_current_schema(schema)

            statements = split_sql_statements(sql)
            if not statements:
                return {"success": False, "message": "无有效SQL语句", "affected_rows": 0}

            for index, statement in enumerate(statements, start=1):
                stmt_key = statement.lstrip().upper()
                try:
                    if index > 1 and (
                        stmt_key.startswith("COMMENT ON")
                        or stmt_key.startswith("CREATE INDEX")
                        or stmt_key.startswith("CREATE UNIQUE INDEX")
                        or stmt_key.startswith("CREATE BITMAP INDEX")
                        or "ADD CONSTRAINT" in stmt_key
                    ):
                        try:
                            await self.conn.commit()
                        except Exception as commit_exc:
                            logger.debug(
                                "Dameng pre-ddl commit skipped: %s", commit_exc
                            )
                    await self._execute_command(statement)
                except Exception as exc:
                    return {
                        "success": False,
                        "message": f"DDL执行失败 (第{index}条): {exc}",
                        "affected_rows": 0,
                    }

            try:
                await self.conn.commit()
            except Exception as commit_exc:
                logger.debug("Dameng post-ddl commit skipped: %s", commit_exc)

            return {"success": True, "message": "DDL执行成功", "affected_rows": 0}
        except Exception as e:
            return {"success": False, "message": f"DDL执行失败: {str(e)}", "affected_rows": 0}
        finally:
            await self.close()

    async def get_table_columns(
        self, table_name: str, schema_name: str = None, database: str = None
    ) -> List[Dict[str, Any]]:
        _ = database
        schema = (schema_name or self.default_schema).strip().upper()
        try:
            if not await self.connect():
                return []
            resolved = await self._resolve_dictionary_table_name(schema, table_name)
            if not resolved:
                logger.warning(
                    "Dameng get_table_columns: table not resolved [%s.%s]",
                    schema,
                    table_name,
                )
                return []

            queries = [
                (
                    """
                    SELECT c.table_name,
                           c.column_name,
                           c.data_type,
                           CASE WHEN c.nullable = 'Y' THEN 1 ELSE 0 END AS is_nullable,
                           c.data_default AS column_default,
                           c.char_length AS character_maximum_length,
                           c.data_precision AS numeric_precision,
                           c.data_scale AS numeric_scale,
                           c.column_id AS ordinal_position,
                           0 AS is_primary_key,
                           0 AS is_unique,
                           cc.comments AS description
                    FROM all_tab_columns c
                    LEFT JOIN all_col_comments cc
                      ON cc.owner = c.owner
                     AND cc.table_name = c.table_name
                     AND cc.column_name = c.column_name
                    WHERE c.owner = :owner
                    ORDER BY c.table_name, c.column_id
                    """,
                    {"owner": schema},
                ),
                (
                    """
                    SELECT c.table_name,
                           c.column_name,
                           c.data_type,
                           CASE WHEN c.nullable = 'Y' THEN 1 ELSE 0 END AS is_nullable,
                           c.data_default AS column_default,
                           c.char_length AS character_maximum_length,
                           c.data_precision AS numeric_precision,
                           c.data_scale AS numeric_scale,
                           c.column_id AS ordinal_position,
                           0 AS is_primary_key,
                           0 AS is_unique,
                           NULL AS description
                    FROM user_tab_columns c
                    ORDER BY c.table_name, c.column_id
                    """,
                    None,
                ),
            ]
            for query, query_params in queries:
                try:
                    rows = await self._execute_query(query, query_params)
                    columns = [
                        row
                        for row in rows
                        if _table_name_matches(row.get("table_name", ""), resolved)
                    ]
                    if not columns:
                        continue
                    pk_names = await self._fetch_primary_key_columns(schema, resolved)
                    comment_map = await self._fetch_column_comment_map(schema, resolved)
                    json_names = await self._fetch_json_column_names(schema, resolved)
                    normalized = []
                    for col in columns:
                        item = normalize_oracle_column_row(col)
                        col_name_upper = (item.get("column_name") or "").upper()
                        raw_type = (item.get("data_type") or "").upper()
                        if col_name_upper in json_names or raw_type == "JSON":
                            item["data_type"] = "JSON"
                        if col_name_upper in pk_names:
                            item["is_primary_key"] = True
                        if not item.get("description"):
                            desc = comment_map.get(col_name_upper)
                            if desc:
                                item["description"] = desc
                        normalized.append(item)
                    return normalized
                except Exception as inner_exc:
                    logger.debug("Dameng get_table_columns query skipped: %s", inner_exc)
            logger.warning(
                "Dameng get_table_columns: no columns for resolved table [%s.%s -> %s]",
                schema,
                table_name,
                resolved,
            )
            return []
        except Exception as e:
            logger.error("Failed to get table columns: %s", e)
            return []
        finally:
            await self.close()

    async def _fetch_primary_key_index_names(
        self, schema: str, resolved_table: str
    ) -> set:
        names: set = set()
        try:
            rows = await self._execute_query(
                """
                SELECT cons.table_name, cons.constraint_name
                FROM all_constraints cons
                WHERE cons.constraint_type = 'P'
                  AND cons.owner = :owner
                """,
                {"owner": schema},
            )
            for row in rows:
                if _table_name_matches(row.get("table_name", ""), resolved_table):
                    names.add(row.get("constraint_name") or "")
        except Exception as exc:
            logger.debug("Dameng PK index lookup skipped: %s", exc)
        return {name for name in names if name}

    async def get_table_indexes(
        self, table_name: str, schema_name: str = None, database: str = None
    ) -> List[Dict[str, Any]]:
        _ = database
        schema = (schema_name or self.default_schema).strip().upper()
        try:
            if not await self.connect():
                return []
            resolved = await self._resolve_dictionary_table_name(schema, table_name)
            if not resolved:
                return []
            pk_index_names = await self._fetch_primary_key_index_names(schema, resolved)
            rows = await self._execute_query(
                """
                SELECT i.table_name,
                       i.index_name,
                       i.index_type,
                       i.uniqueness,
                       c.column_name,
                       c.column_position
                FROM all_indexes i
                JOIN all_ind_columns c
                  ON i.owner = c.index_owner
                 AND i.index_name = c.index_name
                WHERE i.table_owner = :owner
                ORDER BY i.table_name, i.index_name, c.column_position
                """,
                {"owner": schema},
            )
            grouped: Dict[str, Dict[str, Any]] = {}
            for row in rows:
                if not _table_name_matches(row.get("table_name", ""), resolved):
                    continue
                name = row["index_name"]
                if name not in grouped:
                    grouped[name] = {
                        "index_name": name,
                        "index_type": row.get("index_type"),
                        "columns": [],
                        "is_unique": 1 if row.get("uniqueness") == "UNIQUE" else 0,
                        "is_primary": 1 if name in pk_index_names else 0,
                        "definition": "",
                    }
                grouped[name]["columns"].append(row["column_name"])
            indexes = list(grouped.values())
            for idx in indexes:
                cols = ", ".join(idx.pop("columns", []))
                idx["columns"] = cols
                unique = "UNIQUE " if idx.get("is_unique") else ""
                idx["definition"] = (
                    f"CREATE {unique}INDEX {idx['index_name']} "
                    f"ON {quote_table(schema, resolved, 'dameng')} ({cols})"
                )
            return indexes
        except Exception as e:
            logger.error("Failed to get table indexes: %s", e)
            return []
        finally:
            await self.close()

    async def get_table_constraints(
        self, table_name: str, schema_name: str = None, database: str = None
    ) -> List[Dict[str, Any]]:
        _ = database
        schema = (schema_name or self.default_schema).strip().upper()
        try:
            if not await self.connect():
                return []
            resolved = await self._resolve_dictionary_table_name(schema, table_name)
            if not resolved:
                return []
            rows = await self._execute_query(
                """
                SELECT c.table_name,
                       c.constraint_name,
                       c.constraint_type,
                       c.delete_rule,
                       cc.column_name,
                       cc.position,
                       ref.table_name AS referenced_table,
                       ref_cc.column_name AS referenced_column_name,
                       ref_cc.position AS ref_position,
                       c.search_condition AS definition
                FROM all_constraints c
                LEFT JOIN all_cons_columns cc
                  ON c.owner = cc.owner
                 AND c.constraint_name = cc.constraint_name
                LEFT JOIN all_constraints ref
                  ON c.r_owner = ref.owner
                 AND c.r_constraint_name = ref.constraint_name
                LEFT JOIN all_cons_columns ref_cc
                  ON ref.owner = ref_cc.owner
                 AND ref.constraint_name = ref_cc.constraint_name
                WHERE c.owner = :owner
                ORDER BY c.table_name, c.constraint_type, c.constraint_name, cc.position
                """,
                {"owner": schema},
            )
            grouped: Dict[str, Dict[str, Any]] = {}
            for row in rows:
                if not _table_name_matches(row.get("table_name", ""), resolved):
                    continue
                name = row.get("constraint_name") or ""
                if name not in grouped:
                    grouped[name] = {
                        "constraint_name": name,
                        "constraint_type": normalize_oracle_constraint_type(
                            row.get("constraint_type") or ""
                        ),
                        "columns": [],
                        "referenced_table": row.get("referenced_table"),
                        "referenced_columns": [],
                        "definition": row.get("definition"),
                        "delete_rule": row.get("delete_rule") or "",
                    }
                col = row.get("column_name")
                if col and col not in grouped[name]["columns"]:
                    grouped[name]["columns"].append(col)
                ref_col = row.get("referenced_column_name")
                if ref_col and ref_col not in grouped[name]["referenced_columns"]:
                    grouped[name]["referenced_columns"].append(ref_col)
            result = []
            for item in grouped.values():
                item["columns"] = ", ".join(item.pop("columns", []))
                item["referenced_columns"] = ", ".join(item.pop("referenced_columns", []))
                delete_rule = item.pop("delete_rule", "")
                if (
                    item.get("constraint_type") == "FOREIGN KEY"
                    and not (item.get("definition") or "").strip()
                ):
                    item["definition"] = build_oracle_foreign_key_definition(
                        item.get("columns") or "",
                        item.get("referenced_table") or "",
                        item.get("referenced_columns") or "",
                        delete_rule,
                    )
                elif (
                    item.get("constraint_type") == "FOREIGN KEY"
                    and delete_rule
                    and "ON DELETE" not in (item.get("definition") or "").upper()
                ):
                    item["definition"] = build_oracle_foreign_key_definition(
                        item.get("columns") or "",
                        item.get("referenced_table") or "",
                        item.get("referenced_columns") or "",
                        delete_rule,
                    )
                result.append(item)
            return sorted(result, key=lambda x: (x.get("constraint_type") or "", x.get("constraint_name") or ""))
        except Exception as e:
            logger.error("Failed to get table constraints: %s", e)
            return []
        finally:
            await self.close()

    async def get_table_structure(
        self, table_name: str, database: str = None, schema_name: str = None
    ) -> Dict[str, Any]:
        schema = schema_name or self.default_schema
        if not is_user_visible_table(table_name):
            raise ValueError(f"Table {schema}.{table_name} is not accessible")
        columns = await self.get_table_columns(table_name, schema, database)
        if not columns:
            logger.warning(
                "Dameng get_table_structure: table not found [%s.%s]",
                schema,
                table_name,
            )
            raise ValueError(f"Table {schema}.{table_name} not found")
        table_info = {
            "schema_name": schema,
            "table_name": table_name,
            "table_type": "BASE TABLE",
            "row_count": 0,
            "total_size": format_size(0),
            "total_size_bytes": 0,
        }
        indexes = await self.get_table_indexes(table_name, schema, database)
        constraints = await self.get_table_constraints(table_name, schema, database)
        return {
            "table_info": table_info,
            "columns": columns,
            "indexes": indexes,
            "constraints": constraints,
        }

    async def query_data(
        self,
        table_name: str,
        schema_name: str = None,
        page: int = 1,
        page_size: int = 20,
        where: str = None,
        order_by: str = None,
        database: str = None,
    ) -> Dict[str, Any]:
        _ = database
        empty = {"columns": [], "rows": [], "total": 0, "page": page, "page_size": page_size}
        try:
            if not await self.connect():
                return empty
            schema = (schema_name or self.default_schema).strip().upper()
            await self._set_current_schema(schema)
            safe_table = (table_name or "").strip()
            if not safe_table or safe_table.startswith("#"):
                raise ValueError(f"无效的表名: {table_name}")
            resolved = await self._resolve_dictionary_table_name(schema, safe_table)
            if not resolved:
                raise ValueError(f"表 {schema}.{safe_table} 不存在或无访问权限")
            full_table = quote_table(schema, resolved, "dameng")

            col_rows = await self._execute_query(
                """
                SELECT table_name, column_name
                FROM all_tab_columns
                WHERE owner = :owner
                ORDER BY table_name, column_id
                """,
                {"owner": schema},
            )
            col_rows = [
                row
                for row in col_rows
                if _table_name_matches(row.get("table_name", ""), resolved)
            ]
            if not col_rows:
                col_rows = await self._execute_query(
                    """
                    SELECT table_name, column_name
                    FROM user_tab_columns
                    ORDER BY table_name, column_id
                    """
                )
                col_rows = [
                    row
                    for row in col_rows
                    if _table_name_matches(row.get("table_name", ""), resolved)
                ]
            if not col_rows:
                raise ValueError(f"表 {schema}.{safe_table} 不存在或无访问权限")

            select_cols = ", ".join(
                quote_identifier(row["column_name"], "dameng") for row in col_rows
            )
            count_q = f"SELECT COUNT(*) AS total FROM {full_table}"
            if where:
                count_q += f" WHERE {where}"
            count_result = await self._execute_query(count_q)
            total = count_result[0]["total"] if count_result else 0

            offset = (page - 1) * page_size
            data_q = f"SELECT {select_cols} FROM {full_table}"
            if where:
                data_q += f" WHERE {where}"
            if order_by:
                data_q += f" ORDER BY {order_by}"
            data_q += f" OFFSET {offset} ROWS FETCH NEXT {page_size} ROWS ONLY"
            rows = await self._execute_query(data_q)
            rows_list = [serialize_row(row) for row in rows]
            columns = [row["column_name"] for row in col_rows]
            return {
                "columns": columns,
                "rows": rows_list,
                "total": total,
                "page": page,
                "page_size": page_size,
            }
        except Exception as e:
            logger.error(
                "Dameng query_data failed [%s.%s]: %s",
                schema_name or self.default_schema,
                table_name,
                e,
            )
            return empty
        finally:
            await self.close()

    async def get_schemas(self, database: str = None) -> List[Dict[str, Any]]:
        _ = database
        try:
            if not await self.connect():
                return []

            excluded = _literal_in_list(_DAMENG_SYSTEM_SCHEMAS)
            queries = [
                f"""
                SELECT s.name AS name,
                       u.name AS owner,
                       (SELECT COUNT(*)
                        FROM all_tables t
                        WHERE t.owner = s.name) AS tables_count
                FROM sysobjects s
                INNER JOIN sysobjects u ON s.pid = u.id
                WHERE s.type$ = 'SCH'
                  AND s.name NOT IN ({excluded})
                ORDER BY s.name
                """,
                f"""
                SELECT u.username AS name,
                       u.username AS owner,
                       (SELECT COUNT(*)
                        FROM all_tables t
                        WHERE t.owner = u.username) AS tables_count
                FROM all_users u
                WHERE u.username NOT IN ({excluded})
                ORDER BY u.username
                """,
                f"""
                SELECT u.username AS name,
                       u.username AS owner,
                       (SELECT COUNT(*)
                        FROM dba_tables t
                        WHERE t.owner = u.username) AS tables_count
                FROM dba_users u
                WHERE u.username NOT IN ({excluded})
                ORDER BY u.username
                """,
            ]

            for query in queries:
                try:
                    rows = await self._execute_query(query)
                    if rows:
                        return rows
                except Exception as inner_exc:
                    logger.debug("Dameng get_schemas query skipped: %s", inner_exc)

            return await self._current_user_schema_fallback()
        except Exception as e:
            logger.error("Failed to get schemas: %s", e)
            try:
                return await self._current_user_schema_fallback()
            except Exception:
                return []
        finally:
            await self.close()

    async def get_tables(
        self, database: str = None, schema_name: str = None
    ) -> List[Dict[str, Any]]:
        _ = database
        try:
            if not await self.connect():
                return []
            schema = (schema_name or self.default_schema).upper()
            tables: Optional[List[Dict[str, Any]]] = None

            try:
                tables = await self._execute_query(
                    """
                    SELECT owner AS schema_name,
                           table_name,
                           'BASE TABLE' AS table_type,
                           NVL(num_rows, 0) AS row_count,
                           0 AS total_size_bytes
                    FROM all_tables
                    WHERE owner = :owner
                    ORDER BY table_name
                    """,
                    {"owner": schema},
                )
            except Exception as inner_exc:
                logger.debug("Dameng get_tables all_tables failed: %s", inner_exc)
                current_schema = (self.default_schema or self.user or "").upper()
                if schema == current_schema:
                    try:
                        tables = await self._execute_query(
                            """
                            SELECT CAST(NULL AS VARCHAR(128)) AS schema_name,
                                   table_name,
                                   'BASE TABLE' AS table_type,
                                   0 AS row_count,
                                   0 AS total_size_bytes
                            FROM user_tables
                            ORDER BY table_name
                            """,
                            None,
                        )
                    except Exception as fallback_exc:
                        logger.debug(
                            "Dameng get_tables user_tables failed: %s", fallback_exc
                        )
                        tables = []

            if tables is None:
                tables = []

            visible = [
                table
                for table in tables
                if is_user_visible_table(table.get("table_name", ""))
            ]
            for table in visible:
                if not table.get("schema_name"):
                    table["schema_name"] = schema
                table["total_size"] = format_size(0)
            return visible
        except Exception as e:
            logger.error("Failed to get tables: %s", e)
            return []
        finally:
            await self.close()

    async def get_views(
        self, database: str = None, schema_name: str = None
    ) -> List[Dict[str, Any]]:
        _ = database
        try:
            if not await self.connect():
                return []
            schema = (schema_name or self.default_schema).upper()
            views: Optional[List[Dict[str, Any]]] = None

            try:
                views = await self._execute_query(
                    """
                    SELECT view_name,
                           owner AS schema_name,
                           text AS view_definition,
                           'VIEW' AS view_type
                    FROM all_views
                    WHERE owner = :owner
                    ORDER BY view_name
                    """,
                    {"owner": schema},
                )
            except Exception as inner_exc:
                logger.debug("Dameng get_views all_views failed: %s", inner_exc)
                current_schema = (self.default_schema or self.user or "").upper()
                if schema == current_schema:
                    try:
                        views = await self._execute_query(
                            """
                            SELECT view_name,
                                   CAST(NULL AS VARCHAR(128)) AS schema_name,
                                   text AS view_definition,
                                   'VIEW' AS view_type
                            FROM user_views
                            ORDER BY view_name
                            """,
                            None,
                        )
                    except Exception as fallback_exc:
                        logger.debug(
                            "Dameng get_views user_views failed: %s", fallback_exc
                        )
                        views = []

            if views is None:
                views = []

            for view in views:
                if not view.get("schema_name"):
                    view["schema_name"] = schema
            return views
        except Exception as e:
            logger.error("Failed to get views: %s", e)
            return []
        finally:
            await self.close()
