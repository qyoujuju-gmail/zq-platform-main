"""Tests for AsyncDatabaseManagerService CRUD database routing."""
import unittest
from unittest.mock import AsyncMock, MagicMock

from core.database_manager.service import AsyncDatabaseManagerService


class DatabaseManagerCrudTestCase(unittest.TestCase):
    def _make_service(self, db_type: str = "postgresql") -> AsyncDatabaseManagerService:
        handler = MagicMock()
        handler.insert_data = AsyncMock(
            return_value={"success": True, "message": "ok", "affected_rows": 1}
        )
        handler.update_data = AsyncMock(
            return_value={"success": True, "message": "ok", "affected_rows": 1}
        )
        handler.delete_data = AsyncMock(
            return_value={"success": True, "message": "ok", "affected_rows": 1}
        )
        handler._in_transaction = False
        service = AsyncDatabaseManagerService.__new__(AsyncDatabaseManagerService)
        service.db_type = db_type
        service.database = "platform_db"
        service._handler = handler
        service.ensure_write_allowed = MagicMock()
        return service

    async def _run_insert(self, service, **kwargs):
        return await service.insert_data("users", {"name": "a"}, **kwargs)

    def test_insert_data_connects_target_database(self):
        async def run():
            service = self._make_service()
            service._connect_for_execute = AsyncMock(return_value=True)
            service._apply_session_schema = AsyncMock()

            result = await self._run_insert(
                service, schema_name="app", database="sales_db"
            )

            self.assertTrue(result["success"])
            service._connect_for_execute.assert_awaited_once_with("sales_db")
            service._apply_session_schema.assert_awaited_once_with("app")
            service._handler.insert_data.assert_awaited_once_with(
                "users", {"name": "a"}, "app"
            )

        import asyncio

        asyncio.run(run())

    def test_insert_data_skips_connect_in_transaction(self):
        async def run():
            service = self._make_service()
            service._handler._in_transaction = True
            service._connect_for_execute = AsyncMock(return_value=True)
            service._apply_session_schema = AsyncMock()

            await self._run_insert(service, schema_name="app", database="sales_db")

            service._connect_for_execute.assert_not_awaited()
            service._apply_session_schema.assert_not_awaited()

        import asyncio

        asyncio.run(run())

    def test_update_delete_forward_to_handler(self):
        async def run():
            service = self._make_service()
            service._connect_for_execute = AsyncMock(return_value=True)
            service._apply_session_schema = AsyncMock()

            await service.update_data(
                "users", {"name": "b"}, "id = 1", schema_name="app", database="sales_db"
            )
            await service.delete_data(
                "users", "id = 1", schema_name="app", database="sales_db"
            )

            self.assertEqual(service._connect_for_execute.await_count, 2)
            service._handler.update_data.assert_awaited_once()
            service._handler.delete_data.assert_awaited_once()

        import asyncio

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
