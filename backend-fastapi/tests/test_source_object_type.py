#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""表单主表对象类型识别与只读判定测试"""
import asyncio

import pytest

from core.database_manager import object_type as object_type_module


class _FakeService:
    views = []
    create_calls = 0

    @classmethod
    async def create(cls, db_config):
        cls.create_calls += 1
        return cls()

    async def get_views(self, database=None, schema_name=None):
        return self.views


@pytest.fixture(autouse=True)
def _reset_cache():
    object_type_module.clear_object_type_cache()
    _FakeService.create_calls = 0
    yield
    object_type_module.clear_object_type_cache()


def test_resolve_view(monkeypatch):
    _FakeService.views = [{"view_name": "V_WELD_PICK", "schema_name": "weld_manager"}]
    monkeypatch.setattr(
        "core.database_manager.service.AsyncDatabaseManagerService", _FakeService
    )

    result = asyncio.run(
        object_type_module.resolve_object_type(
            "default", "v_weld_pick", schema="weld_manager"
        )
    )

    assert result == object_type_module.OBJECT_TYPE_VIEW


def test_resolve_table_when_view_missing(monkeypatch):
    _FakeService.views = [{"view_name": "other_view"}]
    monkeypatch.setattr(
        "core.database_manager.service.AsyncDatabaseManagerService", _FakeService
    )

    result = asyncio.run(
        object_type_module.resolve_object_type("default", "weld_joint")
    )

    assert result == object_type_module.OBJECT_TYPE_TABLE


def test_resolve_caches_result(monkeypatch):
    _FakeService.views = [{"view_name": "v_a"}]
    monkeypatch.setattr(
        "core.database_manager.service.AsyncDatabaseManagerService", _FakeService
    )

    asyncio.run(object_type_module.resolve_object_type("default", "v_a"))
    asyncio.run(object_type_module.resolve_object_type("default", "v_a"))

    assert _FakeService.create_calls == 1


def test_resolve_empty_table_returns_missing():
    assert (
        asyncio.run(object_type_module.resolve_object_type("default", ""))
        == object_type_module.OBJECT_TYPE_MISSING
    )


def test_is_view_source_reads_form_fields(monkeypatch):
    class _Form:
        db_config = "default"
        main_table = "v_a"
        main_table_schema = "public"
        main_table_database = ""

    _FakeService.views = [{"view_name": "v_a"}]
    monkeypatch.setattr(
        "core.database_manager.service.AsyncDatabaseManagerService", _FakeService
    )

    assert asyncio.run(object_type_module.is_view_source(_Form())) is True
