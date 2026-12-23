#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""database_manager.get_tables(include_views=True) 的视图合并逻辑测试"""
import asyncio

from core.database_manager.service import AsyncDatabaseManagerService


class _FakeHandler:
    def __init__(self, views):
        self._views = views

    async def get_views(self, database=None, schema=None):
        return self._views


def _service(views):
    service = AsyncDatabaseManagerService.__new__(AsyncDatabaseManagerService)
    service._handler = _FakeHandler(views)
    return service


def test_merge_views_marks_view_type():
    service = _service(
        [{"view_name": "v_weld", "schema_name": "weld", "view_type": "VIEW"}]
    )

    merged = asyncio.run(
        service._merge_views([{"table_name": "weld_joint", "table_type": "BASE TABLE"}], None, "weld")
    )

    by_name = {row["table_name"]: row for row in merged}
    assert by_name["weld_joint"]["table_type"] == "BASE TABLE"
    assert by_name["v_weld"]["table_type"] == "VIEW"
    assert by_name["v_weld"]["schema_name"] == "weld"


def test_merge_views_dedupes_same_name_and_sorts():
    service = _service([{"view_name": "alpha"}, {"view_name": "zeta"}])

    merged = asyncio.run(
        service._merge_views([{"table_name": "alpha", "table_type": "BASE TABLE"}], None, "public")
    )

    assert [row["table_name"] for row in merged] == ["alpha", "zeta"]
    assert merged[0]["table_type"] == "BASE TABLE"


def test_merge_views_tolerates_handler_error():
    class _BrokenHandler:
        async def get_views(self, database=None, schema=None):
            raise RuntimeError("boom")

    service = AsyncDatabaseManagerService.__new__(AsyncDatabaseManagerService)
    service._handler = _BrokenHandler()

    merged = asyncio.run(
        service._merge_views([{"table_name": "only_table"}], None, "public")
    )

    assert merged == [{"table_name": "only_table"}]
