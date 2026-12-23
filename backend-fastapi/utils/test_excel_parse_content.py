"""Excel 解析内容加载单元测试"""
import asyncio
import base64
import io
import os
import tempfile
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from openpyxl import Workbook

from ai_platform.nodes.base import NodeContext
from utils.excel_parse_content import (
    PreviewContext,
    _decode_bytes_value,
    _extract_platform_file_id,
    load_excel_content,
    resolve_config_value,
)


def _make_xlsx_bytes():
    wb = Workbook()
    ws = wb.active
    ws.append(["a", "b"])
    ws.append([1, 2])
    buf = io.BytesIO()
    wb.save(buf)
    wb.close()
    return buf.getvalue()


class TestExcelParseContentHelpers(unittest.TestCase):
    def test_extract_platform_file_id(self):
        url = "/api/core/file_manager/stream/abc123xyz"
        self.assertEqual(_extract_platform_file_id(url), "abc123xyz")

    def test_decode_base64_string(self):
        raw = base64.b64encode(b"hello").decode()
        content, err = _decode_bytes_value(raw)
        self.assertIsNone(err)
        self.assertEqual(content, b"hello")

    def test_decode_dict_bytes(self):
        raw = {"content": base64.b64encode(_make_xlsx_bytes()).decode()}
        content, err = _decode_bytes_value(raw)
        self.assertIsNone(err)
        self.assertTrue(content.startswith(b"PK"))

    def test_resolve_file_id_from_dict(self):
        ctx = NodeContext(variables={"uploaded": {"id": "file-xyz", "name": "a.xlsx"}})
        self.assertEqual(
            resolve_config_value(ctx, "{{uploaded}}"),
            "file-xyz",
        )


class TestLoadExcelContent(unittest.IsolatedAsyncioTestCase):
    async def test_load_from_file_id(self):
        content_bytes = _make_xlsx_bytes()
        file_obj = MagicMock()
        file_obj.type = "file"
        file_obj.name = "test.xlsx"
        file_obj.file_ext = "xlsx"
        db = AsyncMock()
        ctx = NodeContext(variables={"fid": "file-1"}, db_session=db)

        with patch(
            "core.file_manager.service.FileManagerService.get_by_id",
            new=AsyncMock(return_value=file_obj),
        ), patch(
            "core.file_manager.service.FileManagerService.get_file_content",
            new=AsyncMock(return_value=content_bytes),
        ):
            result, err = await load_excel_content(
                db,
                ctx,
                {"file_source": "file_id", "file_id": "{{fid}}"},
            )

        self.assertIsNone(err)
        self.assertIsNotNone(result)
        self.assertEqual(result.file_id, "file-1")

    async def test_load_from_bytes_variable(self):
        b64 = base64.b64encode(_make_xlsx_bytes()).decode()
        ctx = NodeContext(variables={"excel_b64": b64})
        result, err = await load_excel_content(
            None,
            ctx,
            {"file_source": "bytes", "file_variable": "excel_b64"},
        )
        self.assertIsNone(err)
        self.assertEqual(result.source, "bytes")

    async def test_load_from_inline_bytes(self):
        b64 = base64.b64encode(_make_xlsx_bytes()).decode()
        ctx = PreviewContext()
        result, err = await load_excel_content(
            None,
            ctx,
            {"file_source": "bytes"},
            inline_bytes=b64,
        )
        self.assertIsNone(err)
        self.assertIsNotNone(result)

    async def test_platform_url_resolves_to_file_id(self):
        content_bytes = _make_xlsx_bytes()
        file_obj = MagicMock()
        file_obj.type = "file"
        file_obj.name = "remote.xlsx"
        file_obj.file_ext = "xlsx"
        db = AsyncMock()
        ctx = PreviewContext()

        with patch(
            "core.file_manager.service.FileManagerService.get_by_id",
            new=AsyncMock(return_value=file_obj),
        ), patch(
            "core.file_manager.service.FileManagerService.get_file_content",
            new=AsyncMock(return_value=content_bytes),
        ):
            result, err = await load_excel_content(
                db,
                ctx,
                {
                    "file_source": "file_url",
                    "file_url": "/api/core/file_manager/stream/file-99",
                },
            )

        self.assertIsNone(err)
        self.assertEqual(result.file_id, "file-99")

    async def test_relative_url_rejected(self):
        ctx = PreviewContext()
        result, err = await load_excel_content(
            None,
            ctx,
            {"file_source": "file_url", "file_url": "/some/random/path.xlsx"},
        )
        self.assertIsNone(result)
        self.assertIn("相对路径", err or "")


if __name__ == "__main__":
    unittest.main()
