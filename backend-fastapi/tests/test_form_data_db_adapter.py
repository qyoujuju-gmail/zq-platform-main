#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""表单数据 Adapter 单元测试（无需真实数据库连接）"""
import unittest
from unittest.mock import AsyncMock, MagicMock

from online_dev.form_data_manager.db_adapter import (
    ExternalConnectionAdapter,
    ManagerConnectionAdapter,
    PlatformSessionAdapter,
)
from online_dev.form_data_manager.exceptions import QueryError
from online_dev.form_data_manager.service import FormDataService


class _ExecDatabaseProbe:
    """最小探针：绑定 FormDataService 的数据库解析方法"""

    _exec_database_for = FormDataService._exec_database_for
    _resolve_exec_database = FormDataService._resolve_exec_database


class ExecDatabaseForTestCase(unittest.TestCase):
    def test_pg_uses_table_database_first(self):
        probe = _ExecDatabaseProbe()
        adapter = ManagerConnectionAdapter(
            MagicMock(), "biz", "postgresql", default_database="conn_default"
        )
        self.assertEqual(
            probe._exec_database_for(adapter, "form_db"),
            "form_db",
        )

    def test_pg_falls_back_to_adapter_default_database(self):
        probe = _ExecDatabaseProbe()
        adapter = ManagerConnectionAdapter(
            MagicMock(), "default", "postgresql", default_database="conn_default"
        )
        self.assertEqual(probe._exec_database_for(adapter, None), "conn_default")
        self.assertEqual(probe._exec_database_for(adapter, ""), "conn_default")

    def test_non_pg_returns_none(self):
        probe = _ExecDatabaseProbe()
        adapter = ManagerConnectionAdapter(
            MagicMock(), "biz", "mysql", default_database="biz_db"
        )
        self.assertIsNone(probe._exec_database_for(adapter, "any_db"))

    def test_resolve_exec_database_falls_back_to_main_table_database(self):
        probe = _ExecDatabaseProbe()
        probe.form_meta = MagicMock()
        probe.form_meta.main_table_database = "form_catalog"
        probe.db_adapter = ManagerConnectionAdapter(
            MagicMock(), "default", "postgresql", default_database="conn_default"
        )
        self.assertEqual(
            FormDataService._resolve_exec_database(probe, None),
            "form_catalog",
        )
        self.assertEqual(
            FormDataService._resolve_exec_database(probe, ""),
            "form_catalog",
        )
        self.assertEqual(
            FormDataService._resolve_exec_database(probe, "explicit_db"),
            "explicit_db",
        )


class FormDataDbAdapterTestCase(unittest.IsolatedAsyncioTestCase):
    def test_manager_connection_adapter_business_kind(self):
        platform_db = MagicMock()
        adapter = ManagerConnectionAdapter(
            platform_db, "default", "postgresql", default_database="zq_platform"
        )
        self.assertEqual(adapter.adapter_kind, "business")
        self.assertEqual(adapter.db_config, "default")
        adapter.ensure_write_allowed()

    def test_platform_session_adapter_platform_kind(self):
        platform_db = MagicMock()
        adapter = PlatformSessionAdapter(
            platform_db, "postgresql", "default", default_database="zq_platform"
        )
        self.assertEqual(adapter.adapter_kind, "platform")
        self.assertIs(platform_db, adapter._db)

    async def test_manager_execute_query_delegates_to_database_manager(self):
        platform_db = MagicMock()
        adapter = ManagerConnectionAdapter(
            platform_db, "default", "postgresql", default_database="zq_platform"
        )
        mock_service = MagicMock()
        mock_service.execute_sql = AsyncMock(
            return_value={"success": True, "rows": [{"id": "1"}]}
        )
        adapter._manager_service = mock_service

        rows = await adapter.execute_query(
            "SELECT :id AS id", {"id": "1"}, database="other_db"
        )

        self.assertEqual(rows, [{"id": "1"}])
        mock_service.execute_sql.assert_awaited_once()
        call_kwargs = mock_service.execute_sql.await_args.kwargs
        self.assertTrue(call_kwargs["is_query"])
        self.assertEqual(call_kwargs["database"], "other_db")

    async def test_manager_execute_command_returns_affected_rows(self):
        platform_db = MagicMock()
        adapter = ManagerConnectionAdapter(platform_db, "biz", "postgresql")
        mock_service = MagicMock()
        mock_service.execute_sql = AsyncMock(
            return_value={"success": True, "affected_rows": 3}
        )
        adapter._manager_service = mock_service

        affected = await adapter.execute_command(
            "UPDATE t SET x = :x", {"x": 1}
        )

        self.assertEqual(affected, 3)
        mock_service.execute_sql.assert_awaited_once()
        self.assertFalse(mock_service.execute_sql.await_args.kwargs["is_query"])

    async def test_manager_execute_query_raises_on_failure(self):
        platform_db = MagicMock()
        adapter = ManagerConnectionAdapter(platform_db, "default", "postgresql")
        mock_service = MagicMock()
        mock_service.execute_sql = AsyncMock(
            return_value={"success": False, "message": "syntax error"}
        )
        adapter._manager_service = mock_service

        with self.assertRaises(Exception):
            await adapter.execute_query("SELECT 1")

    async def test_manager_transaction_commits_on_success(self):
        platform_db = MagicMock()
        adapter = ManagerConnectionAdapter(platform_db, "default", "postgresql")
        mock_service = MagicMock()
        mock_service.begin_transaction = AsyncMock(return_value=True)
        mock_service.commit_transaction = AsyncMock()
        mock_service.rollback_transaction = AsyncMock()
        adapter._manager_service = mock_service

        async with adapter.transaction(database="db1"):
            pass

        mock_service.begin_transaction.assert_awaited_once_with(database="db1")
        mock_service.commit_transaction.assert_awaited_once()
        mock_service.rollback_transaction.assert_not_awaited()

    async def test_manager_transaction_rolls_back_on_error(self):
        platform_db = MagicMock()
        adapter = ManagerConnectionAdapter(platform_db, "default", "postgresql")
        mock_service = MagicMock()
        mock_service.begin_transaction = AsyncMock(return_value=True)
        mock_service.commit_transaction = AsyncMock()
        mock_service.rollback_transaction = AsyncMock()
        adapter._manager_service = mock_service

        with self.assertRaises(RuntimeError):
            async with adapter.transaction():
                raise RuntimeError("boom")

        mock_service.rollback_transaction.assert_awaited_once()
        mock_service.commit_transaction.assert_not_awaited()

    async def test_manager_transaction_raises_when_begin_fails(self):
        platform_db = MagicMock()
        adapter = ManagerConnectionAdapter(platform_db, "default", "postgresql")
        mock_service = MagicMock()
        mock_service.begin_transaction = AsyncMock(return_value=False)
        adapter._manager_service = mock_service

        with self.assertRaises(QueryError):
            async with adapter.transaction():
                pass

    def test_external_connection_adapter_alias(self):
        self.assertIs(ExternalConnectionAdapter, ManagerConnectionAdapter)


class SubTableSchemaTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_resolve_sub_table_schema_expands_application_code(self):
        service = FormDataService.__new__(FormDataService)
        service.form_meta = MagicMock(application_id="app-1")
        sub_table = MagicMock(table_schema="{{application_code}}")
        db = MagicMock()
        db.execute = AsyncMock(
            return_value=MagicMock(scalar_one_or_none=MagicMock(return_value="sales"))
        )

        schema = await FormDataService._resolve_sub_table_schema(service, db, sub_table)

        self.assertEqual(schema, "sales")

    async def test_resolve_sub_table_schema_empty_returns_none(self):
        service = FormDataService.__new__(FormDataService)
        sub_table = MagicMock(table_schema="")

        schema = await FormDataService._resolve_sub_table_schema(
            service, MagicMock(), sub_table
        )

        self.assertIsNone(schema)


class BatchDeleteTransactionTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_batch_delete_opens_transaction_on_main_pg_database(self):
        from contextlib import asynccontextmanager

        service = FormDataService.__new__(FormDataService)
        service.form_meta = MagicMock(main_table_database="sales_db")
        service._form_code = "demo"
        service.db_adapter = ManagerConnectionAdapter(
            MagicMock(), "default", "postgresql", default_database="platform_db"
        )
        tx_databases = []

        @asynccontextmanager
        async def capture_tx(database=None):
            tx_databases.append(database)
            yield

        service._business_transaction = capture_tx
        service._batch_delete_in_transaction = AsyncMock(return_value=2)

        count = await service.batch_delete(MagicMock(), ["a", "b"])

        self.assertEqual(count, 2)
        self.assertEqual(tx_databases, ["sales_db"])


class MySqlTableColumnsTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_get_table_columns_uses_adapter_default_database(self):
        service = FormDataService.__new__(FormDataService)
        service.form_meta = MagicMock(main_table_database="")
        service.db_adapter = ManagerConnectionAdapter(
            MagicMock(), "biz", "mysql", default_database="biz_catalog"
        )
        service.sql_builder = MagicMock()
        service.sql_builder.db_type = "mysql"
        service._exec_database_for = FormDataService._exec_database_for.__get__(
            service, FormDataService
        )

        captured = {}

        async def fake_query(sql, params, database=None):
            captured["params"] = params
            captured["database"] = database
            return [{"column_name": "id"}]

        service.db_adapter.execute_query = fake_query

        columns = await FormDataService._get_table_columns(
            service, MagicMock(), "orders", None, None
        )

        self.assertEqual(columns, ["id"])
        self.assertEqual(captured["params"]["database"], "biz_catalog")

    async def test_get_table_columns_mysql_missing_database_returns_empty(self):
        service = FormDataService.__new__(FormDataService)
        service.form_meta = MagicMock(main_table_database="")
        service.db_adapter = ManagerConnectionAdapter(
            MagicMock(), "biz", "mysql", default_database=""
        )
        service.sql_builder = MagicMock()
        service.sql_builder.db_type = "mysql"

        columns = await FormDataService._get_table_columns(
            service, MagicMock(), "orders", None, None
        )

        self.assertEqual(columns, [])


if __name__ == "__main__":
    unittest.main()
