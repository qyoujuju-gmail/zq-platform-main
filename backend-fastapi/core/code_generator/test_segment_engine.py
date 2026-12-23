#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""段式编码引擎单元测试"""
import unittest
from datetime import datetime

from core.code_generator.segment_engine import SegmentCodeEngine
from core.code_generator.sequence_utils import pick_canonical_sequence


class TestSegmentCodeEngine(unittest.TestCase):
    def test_parse_reserved_ranges(self):
        result = SegmentCodeEngine.parse_reserved_ranges("5,6-10,23,34")
        self.assertEqual(result, {5, 6, 7, 8, 9, 10, 23, 34})

    def test_validate_reserved_format(self):
        self.assertTrue(SegmentCodeEngine.validate_reserved_format("5,6-10,23"))
        self.assertFalse(SegmentCodeEngine.validate_reserved_format("abc"))

    def test_resolve_string_and_year(self):
        segments = [
            {"id": "1", "type": "string", "value": "ORD"},
            {"id": "2", "type": "year", "yearFormat": "YYYY"},
            {"id": "3", "type": "serial", "seqLength": 4},
        ]
        result = SegmentCodeEngine.resolve_segments(
            segments,
            separator="-",
            now=datetime(2026, 6, 28),
        )
        self.assertFalse(result.incomplete)
        self.assertEqual(result.composition_key, "ORD-2026")
        self.assertEqual(result.parts, ["ORD", "2026"])

    def test_resolve_field_with_alias(self):
        segments = [
            {
                "id": "1",
                "type": "field",
                "sourceField": "project_type",
                "valueSource": "alias",
                "aliasMap": {"1": "HW", "2": "FW"},
            },
            {"id": "2", "type": "serial", "seqLength": 3},
        ]
        result = SegmentCodeEngine.resolve_segments(
            segments,
            form_context={"project_type": "1"},
        )
        self.assertFalse(result.incomplete)
        self.assertEqual(result.composition_key, "HW")

    def test_resolve_field_multi_select_alias(self):
        segments = [
            {
                "id": "1",
                "type": "field",
                "sourceField": "tags",
                "valueSource": "alias",
                "aliasMap": {"1": "HW", "2": "FW", "3": "SV"},
            },
            {"id": "2", "type": "serial", "seqLength": 3},
        ]
        result = SegmentCodeEngine.resolve_segments(
            segments,
            form_context={"tags": ["1", "2"]},
        )
        self.assertFalse(result.incomplete)
        self.assertEqual(result.composition_key, "HW,FW")

    def test_resolve_field_multi_select_label_alias(self):
        segments = [
            {
                "id": "1",
                "type": "field",
                "sourceField": "tags",
                "valueSource": "label",
                "aliasMap": {"硬件": "HW", "软件": "FW"},
            },
            {"id": "2", "type": "serial", "seqLength": 3},
        ]
        result = SegmentCodeEngine.resolve_segments(
            segments,
            form_context={"tags": ["1", "2"]},
            field_labels={"tags": "硬件,软件"},
        )
        self.assertFalse(result.incomplete)
        self.assertEqual(result.composition_key, "HW,FW")

    def test_incomplete_when_field_missing(self):
        segments = [
            {"id": "1", "type": "field", "sourceField": "project_type"},
            {"id": "2", "type": "serial", "seqLength": 3},
        ]
        result = SegmentCodeEngine.resolve_segments(segments, form_context={})
        self.assertTrue(result.incomplete)
        self.assertIn("project_type", result.missing_fields)

    def test_preview_serial_before_trailing_string(self):
        segments = [
            {"id": "1", "type": "string", "value": "EQw"},
            {"id": "2", "type": "serial", "seqLength": 4},
            {"id": "3", "type": "string", "value": "qqq"},
        ]
        result = SegmentCodeEngine.build_preview_code(segments, separator="-")
        self.assertEqual(result.segment_values, ["EQw", "0001", "qqq"])
        self.assertEqual("-".join(result.parts), "EQw-0001-qqq")

    def test_pick_canonical_sequence_merges_max_seq(self):
        class Row:
            def __init__(self, row_id: str, current_seq: int):
                self.id = row_id
                self.current_seq = current_seq
                self.sys_create_datetime = None
                self.sys_update_datetime = None

        rows = [Row("a", 2), Row("b", 5)]
        canonical = pick_canonical_sequence(rows)
        self.assertIsNotNone(canonical)
        self.assertEqual(canonical.id, "b")
        self.assertEqual(canonical.current_seq, 5)


if __name__ == "__main__":
    unittest.main()
