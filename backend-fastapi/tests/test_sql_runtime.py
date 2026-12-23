#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""sql_runtime 单元测试"""
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from core.database_manager.sql_runtime import (
    execute_named_sql,
    normalize_sql_target,
    resolve_effective_schema_name,
)


class NormalizeSqlTargetTestCase(unittest.TestCase):
    def test_postgresql_uses_connection_default_database(self):
        database, schema = normalize_sql_target("postgresql", "", "public", "app_db")
        self.assertEqual(database, "app_db")
        self.assertEqual(schema, "public")

    def test_mysql_schema_becomes_database(self):
        database, schema = normalize_sql_target("mysql", "", "sales", "default_db")
        self.assertEqual(database, "sales")
        self.assertEqual(schema, "")

    def test_sqlserver_default_master(self):
        database, schema = normalize_sql_target("sqlserver", "", "dbo", "")
        self.assertEqual(database, "master")
        self.assertEqual(schema, "dbo")

    def test_dameng_uses_connection_default(self):
        database, schema = normalize_sql_target("dameng", "", "", "ZQ_PLATFORM")
        self.assertEqual(database, "ZQ_PLATFORM")
        self.assertEqual(schema, "")


class ExecuteNamedSqlTestCase(unittest.TestCase):
    def test_default_connection_uses_manager(self):
        async def run():
            platform_db = MagicMock()
            info = MagicMock()
            info.db_type = "dameng"
            info.database = "ZQ_PLATFORM"

            service = AsyncMock()
            service._default_schema = MagicMock(return_value="TEST_USER")
            service.execute_sql = AsyncMock(
                return_value={"success": True, "rows": [{"id": 1}]}
            )

            with patch(
                "core.database_manager.sql_runtime.ConnectionResolver.resolve",
                new=AsyncMock(return_value=info),
            ), patch(
                "core.database_manager.sql_runtime.AsyncDatabaseManagerService.create",
                new=AsyncMock(return_value=service),
            ), patch(
                "core.database_manager.sql_runtime.compile_sql_with_named_params",
                return_value="SELECT 1",
            ):
                rows, db_type = await execute_named_sql(
                    platform_db,
                    "default",
                    "SELECT :id FROM t",
                    {"id": 1},
                    is_query=True,
                )

            self.assertEqual(rows, [{"id": 1}])
            self.assertEqual(db_type, "dameng")
            service.execute_sql.assert_awaited_once()

        import asyncio
        asyncio.run(run())

    def test_execute_command_returns_affected_rows(self):
        async def run():
            platform_db = MagicMock()
            info = MagicMock()
            info.db_type = "postgresql"
            info.database = "app"

            service = AsyncMock()
            service._default_schema = MagicMock(return_value="")
            service.execute_sql = AsyncMock(
                return_value={"success": True, "affected_rows": 3}
            )

            with patch(
                "core.database_manager.sql_runtime.ConnectionResolver.resolve",
                new=AsyncMock(return_value=info),
            ), patch(
                "core.database_manager.sql_runtime.AsyncDatabaseManagerService.create",
                new=AsyncMock(return_value=service),
            ), patch(
                "core.database_manager.sql_runtime.compile_sql_with_named_params",
                return_value="UPDATE t SET x=1",
            ):
                affected, db_type = await execute_named_sql(
                    platform_db,
                    "erp_pg",
                    "UPDATE t SET x = :v",
                    {"v": 1},
                    is_query=False,
                )

            self.assertEqual(affected, 3)
            self.assertEqual(db_type, "postgresql")
            service.execute_sql.assert_awaited_once_with(
                "UPDATE t SET x=1",
                is_query=False,
                database="app",
                schema_name=None,
            )

        import asyncio
        asyncio.run(run())

    def test_resolve_effective_schema_name_dameng_default(self):
        self.assertEqual(
            resolve_effective_schema_name("dameng", "", "TEST_USER"),
            "TEST_USER",
        )
        self.assertEqual(
            resolve_effective_schema_name("dameng", "public", "TEST_USER"),
            "TEST_USER",
        )

    def test_execute_named_sql_applies_default_schema(self):
        async def run():
            platform_db = MagicMock()
            info = MagicMock()
            info.db_type = "dameng"
            info.database = "ZQ_PLATFORM"

            service = MagicMock()
            service._default_schema = MagicMock(return_value="TEST_USER")
            service.execute_sql = AsyncMock(
                return_value={"success": True, "rows": [{"id": 1}]}
            )

            with patch(
                "core.database_manager.sql_runtime.ConnectionResolver.resolve",
                new=AsyncMock(return_value=info),
            ), patch(
                "core.database_manager.sql_runtime.AsyncDatabaseManagerService.create",
                new=AsyncMock(return_value=service),
            ), patch(
                "core.database_manager.sql_runtime.compile_sql_with_named_params",
                return_value="SELECT 1",
            ):
                await execute_named_sql(
                    platform_db,
                    "default",
                    "SELECT 1",
                    {},
                    is_query=True,
                )

            self.assertEqual(
                service.execute_sql.await_args.kwargs.get("schema_name"),
                "TEST_USER",
            )

        import asyncio
        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
