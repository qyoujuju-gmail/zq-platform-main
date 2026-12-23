#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""数据源 SQL 执行路径单元测试"""
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from core.data_source.service import DataSourceService


class DataSourceSqlPathTestCase(unittest.TestCase):
    def test_execute_sql_internal_uses_sql_runtime(self):
        async def run():
            platform_db = MagicMock()
            with patch(
                "core.database_manager.sql_runtime.execute_named_sql",
                new=AsyncMock(return_value=([{"n": 1}], "postgresql")),
            ) as mock_exec:
                rows = await DataSourceService._execute_sql_internal(
                    platform_db,
                    "SELECT :n AS n",
                    {"n": 1},
                    db_connection="default",
                )

            self.assertEqual(rows, [{"n": 1}])
            mock_exec.assert_awaited_once()
            self.assertEqual(mock_exec.await_args.args[1], "default")

        import asyncio
        asyncio.run(run())

    def test_rejects_non_select_sql(self):
        async def run():
            platform_db = MagicMock()
            with self.assertRaises(ValueError):
                await DataSourceService._execute_sql_internal(
                    platform_db,
                    "DELETE FROM t",
                    {},
                    db_connection="default",
                )

        import asyncio
        asyncio.run(run())

    def test_ai_generate_sql_empty_schema_not_public(self):
        async def run():
            platform_db = MagicMock()
            captured_config = {}

            class FakeNode:
                config = {}

                async def execute_async(self, context):
                    captured_config.update(self.config)
                    from ai_platform.nodes.base import NodeResult
                    return NodeResult(
                        success=True,
                        output={"sql": "SELECT 1", "thought": ""},
                    )

            with patch(
                "ai_platform.nodes.builtin.text_to_sql_node.TextToSqlNode",
                return_value=FakeNode(),
            ):
                await DataSourceService.ai_generate_sql(
                    platform_db,
                    user_question="查订单",
                    db_connection="erp_dm",
                    database="",
                    schema_name="",
                    model_id="model-1",
                )

            self.assertEqual(captured_config["db_config"]["schema"], "")
            self.assertEqual(captured_config["db_config"]["database"], "")

        import asyncio
        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
