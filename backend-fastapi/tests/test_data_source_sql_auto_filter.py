#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""数据源 SQL 自动筛选注入单元测试"""
import json
import unittest

from core.data_source.sql_auto_filter import (
    AUTO_FILTERS_PARAM_KEY,
    DEFAULT_FILTER_SQL_KEY,
    DEFAULT_FILTERS_CONFIG_KEY,
    build_auto_filter_clause,
    extract_auto_filters,
    extract_default_filter_params,
    inject_all_filters_into_sql,
    inject_auto_filters_into_sql,
)
from core.database_manager.named_where_builder import build_named_where_clause
from core.database_manager.sql_utils import build_like_filter_expr, quote_identifier


class DataSourceSqlAutoFilterTestCase(unittest.TestCase):
    def test_extract_auto_filters_from_json_string(self):
        payload = {
            "page": "1",
            AUTO_FILTERS_PARAM_KEY: json.dumps(
                [{"column": "name", "type": "like", "value": "abc"}]
            ),
        }
        remaining, filters = extract_auto_filters(payload)
        self.assertEqual(remaining, {"page": "1"})
        self.assertEqual(len(filters), 1)
        self.assertEqual(filters[0]["column"], "name")

    def test_extract_auto_filters_null_without_value(self):
        _, filters = extract_auto_filters(
            {
                AUTO_FILTERS_PARAM_KEY: [
                    {"column": "deleted_at", "type": "null"},
                ]
            }
        )
        self.assertEqual(len(filters), 1)
        self.assertEqual(filters[0]["type"], "null")

    def test_build_like_clause(self):
        clause, params = build_auto_filter_clause(
            [{"column": "name", "type": "like", "value": "test"}],
            "postgresql",
        )
        self.assertIn("LIKE", clause.upper())
        self.assertEqual(list(params.values()), ["%test%"])

    def test_build_range_uses_between(self):
        clause, params = build_auto_filter_clause(
            [{"column": "amount", "type": "range", "value": [10, 20]}],
            "postgresql",
        )
        self.assertIn("BETWEEN", clause.upper())
        self.assertEqual(len(params), 2)

    def test_inject_where_when_missing(self):
        sql = "SELECT * FROM orders ORDER BY id LIMIT :limit OFFSET :offset"
        injected, bind = inject_auto_filters_into_sql(
            sql,
            [{"column": "status", "type": "eq", "value": 1}],
            "postgresql",
        )
        self.assertIn("WHERE", injected.upper())
        self.assertIn("status", injected)
        self.assertIn("ORDER BY id", injected)
        self.assertIn("LIMIT :limit", injected)
        self.assertEqual(len(bind), 1)

    def test_inject_and_when_where_exists(self):
        sql = "SELECT * FROM orders WHERE tenant_id = :tenantId ORDER BY id"
        injected, bind = inject_auto_filters_into_sql(
            sql,
            [{"column": "name", "type": "like", "value": "张"}],
            "postgresql",
        )
        self.assertIn("AND (", injected)
        self.assertEqual(len(bind), 1)

    def test_reject_invalid_column(self):
        _, filters = extract_auto_filters(
            {
                AUTO_FILTERS_PARAM_KEY: [
                    {"column": "name; DROP TABLE x", "type": "eq", "value": "1"}
                ]
            }
        )
        self.assertEqual(filters, [])

    def test_extract_default_filters_config(self):
        payload = {
            "page": "1",
            DEFAULT_FILTERS_CONFIG_KEY: json.dumps(
                {
                    "logic": "and",
                    "conditions": [{"field": "status", "operator": "eq", "value": "1"}],
                }
            ),
        }
        remaining, group, sql_fragment, sql_bind = extract_default_filter_params(payload)
        self.assertEqual(remaining, {"page": "1"})
        self.assertIsNotNone(group)
        self.assertIsNone(sql_fragment)
        self.assertEqual(sql_bind, {})

    def test_default_filter_sql_with_user_param(self):
        payload = {
            DEFAULT_FILTER_SQL_KEY: "created_by = :currentUserId",
            "currentUserId": "u-1",
        }
        remaining, group, sql_fragment, sql_bind = extract_default_filter_params(payload)
        # 保留 currentUserId，供主 SQL/API 继续使用
        self.assertEqual(remaining, {"currentUserId": "u-1"})
        self.assertIsNone(group)
        self.assertEqual(sql_fragment, "created_by = :currentUserId")
        self.assertEqual(sql_bind, {"currentUserId": "u-1"})

    def test_inject_default_and_auto_filters(self):
        sql = "SELECT * FROM orders ORDER BY id"
        config = {
            "logic": "or",
            "conditions": [
                {"field": "status", "type": "eq", "value": 1},
                {"field": "status", "type": "eq", "value": 2},
            ],
        }
        injected, bind = inject_all_filters_into_sql(
            sql,
            filter_group=config,
            auto_filters=[{"column": "name", "type": "like", "value": "test"}],
            db_type="postgresql",
        )
        self.assertIn("WHERE", injected.upper())
        self.assertIn("name", injected)
        self.assertIn("status", injected)
        self.assertGreaterEqual(len(bind), 2)

    def test_build_is_null_clause(self):
        clause, params = build_auto_filter_clause(
            [{"column": "deleted_at", "type": "null"}],
            "postgresql",
        )
        self.assertIn("IS NULL", clause.upper())
        self.assertEqual(params, {})

    def test_like_expr_by_db_type(self):
        field = quote_identifier("name", "mysql")
        mysql_cs = build_like_filter_expr(field, True, "mysql")
        self.assertIn("LIKE", mysql_cs.upper())
        self.assertNotIn("LOWER", mysql_cs.upper())

        pg_ci = build_like_filter_expr(
            quote_identifier("name", "postgresql"), False, "postgresql"
        )
        self.assertIn("ILIKE", pg_ci.upper())

    def test_named_where_matches_form_list_ne(self):
        clause, _ = build_named_where_clause(
            {"status": {"type": "ne", "value": 1}},
            "oracle",
        )
        self.assertIn("!=", clause)

    def test_auto_filter_matches_named_where(self):
        auto_clause, auto_params = build_auto_filter_clause(
            [{"column": "name", "type": "eq", "value": "x", "caseSensitive": False}],
            "mysql",
        )
        list_clause, list_params = build_named_where_clause(
            {"name": {"type": "eq", "value": "x", "case_sensitive": False}},
            "mysql",
        )
        self.assertIn("LOWER", auto_clause)
        self.assertIn("LOWER", list_clause)
        self.assertEqual(list(auto_params.values()), list(list_params.values()))


if __name__ == "__main__":
    unittest.main()
