"""Excel 解析节点单元测试"""
import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from ai_platform.nodes.base import NodeContext
from ai_platform.nodes.builtin.excel_parse_node import ExcelParseNode


class TestExcelParseNode(unittest.TestCase):
    def _make_xlsx_bytes(self):
        import io

        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        ws.append(["name", "value"])
        ws.append(["foo", "bar"])
        buf = io.BytesIO()
        wb.save(buf)
        wb.close()
        return buf.getvalue()

    def test_execute_async_success(self):
        content = self._make_xlsx_bytes()
        file_obj = MagicMock()
        file_obj.type = "file"
        file_obj.name = "test.xlsx"

        db = AsyncMock()
        context = NodeContext(
            variables={"upload_id": "file-123"},
            user_id="user-1",
            db_session=db,
        )
        node = ExcelParseNode(
            config={
                "file_id": "{{upload_id}}",
                "parse_mode": "table",
                "output_mode": "rows",
                "output_variable": "excel_data",
            }
        )

        with patch(
            "core.file_manager.service.FileManagerService.get_by_id",
            new=AsyncMock(return_value=file_obj),
        ), patch(
            "core.file_manager.service.FileManagerService.get_file_content",
            new=AsyncMock(return_value=content),
        ):
            result = asyncio.run(node.execute_async(context))

        self.assertTrue(result.success)
        self.assertIn("excel_data", result.output_variables)
        payload = result.output_variables["excel_data"]
        self.assertIn("rows", payload)
        self.assertGreaterEqual(len(payload["rows"]), 1)

    def test_missing_file_id(self):
        node = ExcelParseNode(config={"file_id": ""})
        context = NodeContext(variables={}, user_id="u1", db_session=AsyncMock())
        result = asyncio.run(node.execute_async(context))
        self.assertFalse(result.success)

    def test_file_id_from_plain_variable(self):
        content = self._make_xlsx_bytes()
        file_obj = MagicMock()
        file_obj.type = "file"
        file_obj.name = "test.xlsx"
        file_obj.file_ext = "xlsx"

        db = AsyncMock()
        context = NodeContext(
            variables={"upload_id": "file-456"},
            user_id="user-1",
            db_session=db,
        )
        node = ExcelParseNode(
            config={
                "file_id": "upload_id",
                "parse_mode": "table",
            }
        )

        with patch(
            "core.file_manager.service.FileManagerService.get_by_id",
            new=AsyncMock(return_value=file_obj),
        ), patch(
            "core.file_manager.service.FileManagerService.get_file_content",
            new=AsyncMock(return_value=content),
        ):
            result = asyncio.run(node.execute_async(context))

        self.assertTrue(result.success)


if __name__ == "__main__":
    unittest.main()
