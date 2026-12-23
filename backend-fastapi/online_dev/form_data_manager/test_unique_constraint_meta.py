#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""复合唯一约束校验计划单测。"""
import unittest

from online_dev.form_data_manager.unique_constraint_meta import (
    parse_constraint_columns,
    resolve_unique_check_plan,
    rows_to_unique_groups,
)


class UniqueConstraintMetaTestCase(unittest.TestCase):
    def test_parse_constraint_columns(self):
        self.assertEqual(parse_constraint_columns('A, B'), ["A", "B"])
        self.assertEqual(parse_constraint_columns('"A", "B"'), ["A", "B"])
        self.assertEqual(parse_constraint_columns(""), [])

    def test_rows_to_unique_groups(self):
        rows = [
            {"constraint_name": "uq_ab", "columns": "A,B"},
            {"constraint_name": "uq_c", "columns": "C"},
        ]
        self.assertEqual(rows_to_unique_groups(rows), [["A", "B"], ["C"]])

    def test_composite_only_fields_skipped_for_single_check(self):
        # 配置了 A uniqueCheck，但库上只有 UNIQUE(A,B)
        single, composites = resolve_unique_check_plan(["A"], [["A", "B"]])
        self.assertEqual(single, [])
        self.assertEqual(composites, [["A", "B"]])

    def test_single_column_unique_still_checked(self):
        single, composites = resolve_unique_check_plan(["A", "B"], [["A"], ["B", "C"]])
        self.assertEqual(single, ["A"])
        self.assertEqual(composites, [["B", "C"]])

    def test_manual_unique_check_without_db_constraint(self):
        # 无库约束时，配置的 uniqueCheck 仍按单字段校验
        single, composites = resolve_unique_check_plan(["code"], [])
        self.assertEqual(single, ["code"])
        self.assertEqual(composites, [])

    def test_field_in_both_single_and_composite(self):
        # A 既有单列 UNIQUE 又参与复合：仍做单字段校验
        single, composites = resolve_unique_check_plan(["A", "B"], [["A"], ["A", "B"]])
        self.assertEqual(single, ["A"])
        self.assertEqual(composites, [["A", "B"]])


if __name__ == "__main__":
    unittest.main()
