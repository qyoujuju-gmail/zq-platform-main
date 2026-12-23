#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""pk_resolve 单测"""
from online_dev.form_data_manager.pk_resolve import (
    DEFAULT_PK_FIELD,
    PK_STRATEGY_AUTO_UUID,
    PK_STRATEGY_DB_DEFAULT,
    PK_STRATEGY_FORM_FIELD,
    db_supports_db_default_strategy,
    resolve_main_pk,
    resolve_sub_pk_map,
    resolve_table_pk,
    validate_table_pk_config,
)


def test_default_fallback():
    assert resolve_table_pk(None) == (DEFAULT_PK_FIELD, PK_STRATEGY_AUTO_UUID)
    assert resolve_table_pk({}) == (DEFAULT_PK_FIELD, PK_STRATEGY_AUTO_UUID)


def test_resolve_non_id_pk_default_form_field():
    cfg = {
        "type": "main",
        "tableName": "orders",
        "fields": [
            {"name": "order_id", "isPrimaryKey": True},
            {"name": "name", "isPrimaryKey": False},
        ],
    }
    assert resolve_table_pk(cfg) == ("order_id", PK_STRATEGY_FORM_FIELD)


def test_explicit_strategy():
    cfg = {
        "fields": [{"name": "order_id", "isPrimaryKey": True}],
        "pkStrategy": PK_STRATEGY_DB_DEFAULT,
    }
    assert resolve_table_pk(cfg) == ("order_id", PK_STRATEGY_DB_DEFAULT)


def test_id_pk_default_auto_uuid():
    cfg = {
        "fields": [{"name": "id", "isPrimaryKey": True}],
    }
    assert resolve_table_pk(cfg) == ("id", PK_STRATEGY_AUTO_UUID)


def test_resolve_main_from_form_config():
    form_config = {
        "tableConfigs": [
            {
                "type": "main",
                "tableName": "t1",
                "fields": [{"name": "code", "isPrimaryKey": True}],
                "pkStrategy": "auto_uuid",
            }
        ]
    }
    assert resolve_main_pk(form_config) == ("code", PK_STRATEGY_AUTO_UUID)


def test_resolve_sub_pk_map():
    form_config = {
        "tableConfigs": [
            {
                "type": "main",
                "tableName": "main",
                "fields": [{"name": "id", "isPrimaryKey": True}],
            },
            {
                "type": "sub",
                "tableName": "lines",
                "fields": [{"name": "line_id", "isPrimaryKey": True}],
            },
        ]
    }
    m = resolve_sub_pk_map(form_config, ["lines", "missing"])
    assert m["lines"] == ("line_id", PK_STRATEGY_FORM_FIELD)
    assert m["missing"] == (DEFAULT_PK_FIELD, PK_STRATEGY_AUTO_UUID)


def test_validate_exactly_one_pk():
    assert validate_table_pk_config(
        {"tableName": "t", "fields": [{"name": "id", "isPrimaryKey": True}]}
    ) == []
    # 未标记但有 id → 兼容通过
    assert validate_table_pk_config(
        {"tableName": "t", "fields": [{"name": "id", "isPrimaryKey": False}]}
    ) == []
    # 未标记且无 id → 报错
    errs0 = validate_table_pk_config(
        {"tableName": "t", "fields": [{"name": "code", "isPrimaryKey": False}]}
    )
    assert len(errs0) == 1
    errs = validate_table_pk_config(
        {
            "tableName": "t",
            "fields": [
                {"name": "a", "isPrimaryKey": True},
                {"name": "b", "isPrimaryKey": True},
            ],
        }
    )
    assert len(errs) == 1
    assert "复合主键" in errs[0]


def test_db_default_support():
    assert db_supports_db_default_strategy("postgresql")
    assert db_supports_db_default_strategy("mysql")
    assert db_supports_db_default_strategy("sqlserver")
    assert not db_supports_db_default_strategy("oracle")
    assert not db_supports_db_default_strategy("dameng")
