"""Excel 解析引擎单元测试"""
import io
import os
import tempfile
import unittest

from openpyxl import Workbook

from utils.excel_parse import (
    CellCoercer,
    ExcelParseConfig,
    ExcelParseEngine,
    TextFormatter,
)


def _make_table_xlsx(path: str, rows=None):
    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    ws.append(["product_code", "product_name", "qty", "price"])
    for row in rows or [
        ["P001", "商品A", 10, 99.5],
        ["P002", "商品B", "abc", 50],
        ["", "", "", ""],
        ["P003", "商品C", 5, 20],
    ]:
        ws.append(row)
    wb.save(path)
    wb.close()


def _make_kv_xlsx(path: str):
    wb = Workbook()
    ws = wb.active
    ws.append(["参数名", "值"])
    ws.append(["order_no", "ORD-001"])
    ws.append(["amount", 1000])
    wb.save(path)
    wb.close()


class TestCellCoercer(unittest.TestCase):
    def test_integer(self):
        val, err = CellCoercer.coerce("10", "integer")
        self.assertIsNone(err)
        self.assertEqual(val, 10)

    def test_boolean_cn(self):
        val, err = CellCoercer.coerce("是", "boolean")
        self.assertIsNone(err)
        self.assertTrue(val)

    def test_invalid_integer(self):
        val, err = CellCoercer.coerce("abc", "integer")
        self.assertIsNotNone(err)
        self.assertIsNone(val)


class TestExcelParseEngine(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False)
        self.tmp.close()
        _make_table_xlsx(self.tmp.name)

    def tearDown(self):
        os.unlink(self.tmp.name)

    def _read(self):
        with open(self.tmp.name, "rb") as f:
            return f.read()

    def test_table_mode(self):
        config = ExcelParseConfig.from_dict({"parse_mode": "table", "header_row": 1})
        result = ExcelParseEngine().parse(self._read(), config)
        self.assertTrue(result.success)
        self.assertEqual(len(result.rows), 3)
        self.assertIn("product_code", result.headers)

    def test_column_mapping(self):
        config = ExcelParseConfig.from_dict(
            {
                "parse_mode": "column_mapping",
                "column_mappings": [
                    {"source": "A", "target": "code", "type": "string"},
                    {"source": "C", "target": "qty", "type": "integer"},
                ],
            }
        )
        result = ExcelParseEngine().parse(self._read(), config)
        self.assertTrue(result.success)
        self.assertEqual(result.headers, ["code", "qty"])
        self.assertEqual(result.rows[0]["code"], "P001")
        self.assertGreater(len(result.errors), 0)

    def test_grid_mode(self):
        config = ExcelParseConfig.from_dict({"parse_mode": "grid"})
        result = ExcelParseEngine().parse(self._read(), config)
        self.assertTrue(result.success)
        self.assertIsNotNone(result.grid)
        self.assertGreater(result.grid["rowsCount"], 0)

    def test_key_value_mode(self):
        kv_path = self.tmp.name + ".kv.xlsx"
        _make_kv_xlsx(kv_path)
        try:
            with open(kv_path, "rb") as f:
                content = f.read()
            config = ExcelParseConfig.from_dict(
                {"parse_mode": "key_value", "key_column": 0, "value_column": 1}
            )
            result = ExcelParseEngine().parse(content, config)
            self.assertTrue(result.success)
            self.assertEqual(result.scalar.get("order_no"), "ORD-001")
        finally:
            os.unlink(kv_path)

    def test_column_mapping_source_index_string(self):
        config = ExcelParseConfig.from_dict(
            {
                "parse_mode": "column_mapping",
                "column_mappings": [
                    {"source": "0", "target": "code", "type": "string"},
                    {"source": "2", "target": "qty", "type": "integer"},
                ],
            }
        )
        result = ExcelParseEngine().parse(self._read(), config)
        self.assertTrue(result.success)
        self.assertEqual(result.rows[0]["code"], "P001")
        self.assertEqual(result.rows[0]["qty"], 10)

    def test_multi_sheet_separate_not_fail_on_empty(self):
        wb_path = self.tmp.name + ".multi.xlsx"
        wb = Workbook()
        ws1 = wb.active
        ws1.title = "Sheet1"
        ws1.append(["a", "b"])
        ws1.append([1, 2])
        ws2 = wb.create_sheet("Sheet2")
        ws2.append(["a", "b"])
        ws2.append([3, 4])
        wb.save(wb_path)
        wb.close()
        try:
            with open(wb_path, "rb") as f:
                content = f.read()
            config = ExcelParseConfig.from_dict(
                {
                    "parse_mode": "table",
                    "sheet": "all",
                    "multi_sheet_strategy": "separate",
                    "validate": {"fail_on_empty": True},
                }
            )
            result = ExcelParseEngine().parse(content, config)
            self.assertTrue(result.success)
            self.assertIsNotNone(result.sheets)
        finally:
            os.unlink(wb_path)

    def test_validate_fail_on_empty(self):
        empty_path = self.tmp.name + ".empty.xlsx"
        wb = Workbook()
        ws = wb.active
        ws.append(["a", "b"])
        wb.save(empty_path)
        wb.close()
        try:
            with open(empty_path, "rb") as f:
                content = f.read()
            config = ExcelParseConfig.from_dict(
                {
                    "parse_mode": "table",
                    "validate": {"fail_on_empty": True},
                }
            )
            result = ExcelParseEngine().parse(content, config)
            self.assertFalse(result.success)
        finally:
            os.unlink(empty_path)

    def test_text_formatter_markdown(self):
        text = TextFormatter.format_rows(
            ["a", "b"],
            [{"a": 1, "b": 2}],
            "markdown",
        )
        self.assertIn("| a | b |", text)


if __name__ == "__main__":
    unittest.main()
