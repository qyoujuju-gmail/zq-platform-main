#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""嵌套孙表外键（与主表 FK 同列）相关单测"""
from types import SimpleNamespace

from online_dev.form_data_manager.service import FormDataService


def _make_service(form_config, sub_tables=None):
    svc = object.__new__(FormDataService)
    svc._form_config = form_config or {}
    svc.sub_pk_map = {}
    svc.sub_tables = sub_tables or []
    return svc


NESTED_FORM_CONFIG = {
    "items": [
        {
            "type": "sub-table",
            "field": "eq_inspection_record",
            "props": {
                "nestedChildTables": [
                    {
                        "childTable": "eq_inspection_record_detail",
                        "parentFkField": "record_id",
                    }
                ]
            },
        },
        {
            "type": "sub-table",
            "field": "eq_inspection_record_detail",
            "props": {"nestHostOnly": True},
        },
    ]
}


def test_collect_nested_edges_and_fk_fields():
    svc = _make_service(NESTED_FORM_CONFIG)
    edges = svc._collect_nested_edges_for_child("eq_inspection_record_detail")
    assert edges == [
        {
            "parentTable": "eq_inspection_record",
            "parentFkField": "record_id",
        }
    ]
    assert svc._collect_nested_parent_fk_fields("eq_inspection_record_detail") == {
        "record_id"
    }
    assert svc._collect_nested_parent_fk_fields("eq_inspection_record") == set()


def test_uses_nested_parent_fk_as_main_fk():
    svc = _make_service(NESTED_FORM_CONFIG)
    same = SimpleNamespace(
        table_name="eq_inspection_record_detail", foreign_key="record_id"
    )
    other = SimpleNamespace(
        table_name="eq_inspection_record_detail", foreign_key="equipment_id"
    )
    assert svc._uses_nested_parent_fk_as_main_fk(same) is True
    assert svc._uses_nested_parent_fk_as_main_fk(other) is False


def test_apply_sub_row_main_link_preserves_parent_id():
    svc = _make_service(NESTED_FORM_CONFIG)
    sub = SimpleNamespace(
        table_name="eq_inspection_record_detail", foreign_key="record_id"
    )
    filtered = {"record_id": "parent-row-1", "item_id": "11"}
    svc._apply_sub_row_main_link(filtered, sub, "main-pk", source_row=filtered)
    assert filtered["record_id"] == "parent-row-1"

    normal = SimpleNamespace(
        table_name="eq_inspection_record", foreign_key="equipment_id"
    )
    row = {"inspector_id": "x"}
    svc._apply_sub_row_main_link(row, normal, "main-pk")
    assert row["equipment_id"] == "main-pk"


def test_heal_nested_child_rows_when_single_parent():
    svc = _make_service(NESTED_FORM_CONFIG)
    sub = SimpleNamespace(
        table_name="eq_inspection_record_detail", foreign_key="record_id"
    )
    loaded = {
        "eq_inspection_record": [{"id": "parent-a"}],
    }
    rows = [
        {"id": "d1", "record_id": "main-pk"},
        {"id": "d2", "record_id": "parent-a"},
    ]
    healed = svc._heal_nested_child_rows_stamped_with_main_pk(
        sub, rows, "main-pk", loaded
    )
    assert healed[0]["record_id"] == "parent-a"
    assert healed[1]["record_id"] == "parent-a"


def test_heal_skips_when_multiple_parents():
    svc = _make_service(NESTED_FORM_CONFIG)
    sub = SimpleNamespace(
        table_name="eq_inspection_record_detail", foreign_key="record_id"
    )
    loaded = {
        "eq_inspection_record": [{"id": "p1"}, {"id": "p2"}],
    }
    rows = [{"id": "d1", "record_id": "main-pk"}]
    healed = svc._heal_nested_child_rows_stamped_with_main_pk(
        sub, rows, "main-pk", loaded
    )
    assert healed[0]["record_id"] == "main-pk"


def test_auto_uuid_keeps_client_provided_pk():
    from online_dev.form_data_manager.pk_resolve import PK_STRATEGY_AUTO_UUID

    svc = _make_service(NESTED_FORM_CONFIG)
    data = {"id": "client-parent-1", "name": "x"}
    out, known, need_db = svc._apply_pk_for_create(
        dict(data),
        pk_field="id",
        strategy=PK_STRATEGY_AUTO_UUID,
        source_row=data,
    )
    assert need_db is False
    assert known == "client-parent-1"
    assert out["id"] == "client-parent-1"


def test_auto_uuid_generates_when_missing():
    from online_dev.form_data_manager.pk_resolve import PK_STRATEGY_AUTO_UUID

    svc = _make_service(NESTED_FORM_CONFIG)
    out, known, need_db = svc._apply_pk_for_create(
        {},
        pk_field="id",
        strategy=PK_STRATEGY_AUTO_UUID,
        source_row={},
    )
    assert need_db is False
    assert known
    assert out["id"] == known


def test_remap_nested_parent_fks_in_row():
    svc = _make_service(NESTED_FORM_CONFIG)
    row = {"id": "d1", "record_id": "old-parent"}
    svc._remap_nested_parent_fks_in_row(
        "eq_inspection_record_detail",
        row,
        {"eq_inspection_record": {"old-parent": "new-parent"}},
    )
    assert row["record_id"] == "new-parent"
