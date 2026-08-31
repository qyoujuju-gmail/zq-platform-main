#!/usr/bin/env python
# -*- coding: utf-8 -*-
from utils.sql_param_compile import (
    compile_sql_with_named_params,
    extract_sql_param_names,
    filter_params_for_sql,
)


def test_extract_sql_param_names():
    sql = "SELECT * FROM t WHERE id = :id AND created_at >= :startDate"
    assert extract_sql_param_names(sql) == {"id", "startDate"}


def test_filter_params_for_sql_ignores_unused_system_vars():
    sql = "SELECT * FROM t WHERE id = :id"
    params = {
        "id": 1,
        "currentDate": "2026-06-15",
        "currentUserName": "Alice",
    }
    assert filter_params_for_sql(sql, params) == {"id": 1}


def test_compile_sql_with_named_params_ignores_extra_params():
    sql = "SELECT * FROM t WHERE id = :id"
    compiled = compile_sql_with_named_params(
        sql,
        {"id": 42, "currentDate": "2026-06-15"},
        "postgresql",
    )
    assert "42" in compiled
    assert "currentDate" not in compiled


if __name__ == "__main__":
    test_extract_sql_param_names()
    test_filter_params_for_sql_ignores_unused_system_vars()
    test_compile_sql_with_named_params_ignores_extra_params()
    print("ok")
