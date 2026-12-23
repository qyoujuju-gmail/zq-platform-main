#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""应用级联删除单元测试（无 DB 依赖的结构/辅助逻辑）"""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch


def test_fetch_ids_include_deleted_skips_soft_filter():
    from core.application import cascade_delete as cd
    from online_dev.page_manager.model import PageMeta

    captured = {}

    async def fake_execute(stmt):
        captured["stmt"] = stmt
        result = MagicMock()
        result.scalars.return_value.all.return_value = ["p1"]
        return result

    db = AsyncMock()
    db.execute = fake_execute

    asyncio.run(cd._fetch_ids(db, PageMeta, "app1", include_deleted=False))
    soft_sql = str(captured["stmt"]).lower()
    assert "is_deleted" in soft_sql

    asyncio.run(cd._fetch_ids(db, PageMeta, "app1", include_deleted=True))
    hard_sql = str(captured["stmt"]).lower()
    assert "is_deleted" not in hard_sql


def test_delete_knowledge_bases_skips_external_on_soft():
    from core.application import cascade_delete as cd

    with (
        patch.object(cd, "_fetch_ids", AsyncMock(return_value=["kb1"])),
        patch.object(cd, "_delete_by_field", AsyncMock(return_value=1)),
        patch.object(cd, "_delete_by_ids", AsyncMock(return_value=1)),
        patch(
            "ai_platform.knowledge.services.fulltext_sync_service.delete_by_knowledge_base",
            new_callable=AsyncMock,
        ) as mock_es,
        patch(
            "ai_platform.knowledge.vector_store.get_vector_store",
        ) as mock_vs,
    ):
        mock_vs.return_value.delete_collection = AsyncMock()
        db = AsyncMock()
        count = asyncio.run(cd._delete_knowledge_bases(db, "app1", hard=False))
        assert count == 1
        mock_es.assert_not_called()
        mock_vs.assert_not_called()


def test_park_overwrite_code_prefix():
    from core.application.import_export import _park_application_for_overwrite

    existing = SimpleNamespace(
        id="012345678901234567890",
        name="Old",
        code="crm",
        is_deleted=False,
    )
    db = AsyncMock()
    db.execute = AsyncMock(
        return_value=MagicMock(scalar_one_or_none=MagicMock(return_value=None))
    )
    db.flush = AsyncMock()

    parked = asyncio.run(_park_application_for_overwrite(db, existing))
    assert parked["original_code"] == "crm"
    assert parked["id"] == existing.id
    assert existing.code.startswith("__ovw_")
    assert existing.is_deleted is True


def test_delete_menus_soft_detaches_system_and_soft_deletes_app_menus():
    """软删应用时：系统菜单解绑 application_id，仅软删应用菜单。"""
    from core.application import cascade_delete as cd

    execute_calls = []

    async def fake_execute(stmt):
        sql = str(stmt).lower()
        execute_calls.append(sql)
        result = MagicMock()
        result.scalars.return_value.all.return_value = []
        result.rowcount = 2
        return result

    db = AsyncMock()
    db.execute = fake_execute

    count = asyncio.run(cd._delete_menus(db, "app1", hard=False))

    assert count == 2
    assert len(execute_calls) == 2
    # 第 1 次：解绑系统菜单 application_id
    assert "update" in execute_calls[0]
    assert "application_id" in execute_calls[0]
    # 第 2 次：软删非系统应用菜单
    assert "update" in execute_calls[1]
    assert "is_deleted" in execute_calls[1]
