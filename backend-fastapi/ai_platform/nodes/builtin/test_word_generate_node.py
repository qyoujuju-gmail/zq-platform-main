"""Word 生成节点单元测试"""
import asyncio
import io
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from docx import Document

from ai_platform.nodes.base import NodeContext
from ai_platform.nodes.builtin.word_generate_node import WordGenerateNode


def _make_docx_template() -> bytes:
    doc = Document()
    doc.add_paragraph("Company: {{ company }}")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


class TestWordGenerateNode(unittest.TestCase):
    def test_markdown_mode_success(self):
        db = AsyncMock()
        context = NodeContext(
            variables={"llm_report": "# Report\n\nHello **world**"},
            user_id="user-1",
            db_session=db,
        )
        node = WordGenerateNode(
            config={
                "generate_mode": "markdown",
                "content_source": "variable",
                "content_variable": "{{llm_report}}",
                "filename": "report.docx",
                "output_variable": "word_out",
            }
        )

        uploaded = MagicMock()
        uploaded.id = "file-abc"
        uploaded.url = "/files/file-abc"

        with patch(
            "core.file_manager.service.FileManagerService.upload_file",
            new=AsyncMock(return_value=uploaded),
        ):
            result = asyncio.run(node.execute_async(context))

        self.assertTrue(result.success, result.error)
        self.assertIn("word_out", result.output_variables)
        payload = result.output_variables["word_out"]
        self.assertEqual(payload["file_id"], "file-abc")
        self.assertEqual(payload["file_name"], "report.docx")
        self.assertEqual(payload["generate_mode"], "markdown")

    def test_template_fill_success(self):
        tpl_bytes = _make_docx_template()
        file_obj = MagicMock()
        file_obj.type = "file"
        file_obj.name = "tpl.docx"
        file_obj.file_ext = "docx"

        db = AsyncMock()
        context = NodeContext(
            variables={
                "tpl_id": "tpl-1",
                "form_data": {"company": "ZQ"},
            },
            user_id="user-1",
            db_session=db,
        )
        node = WordGenerateNode(
            config={
                "generate_mode": "template_fill",
                "template_file_id": "{{tpl_id}}",
                "context_source": "variable",
                "context_variable": "{{form_data}}",
                "filename": "contract.docx",
            }
        )

        uploaded = MagicMock()
        uploaded.id = "file-xyz"
        uploaded.url = "/files/file-xyz"

        with patch(
            "core.file_manager.service.FileManagerService.get_by_id",
            new=AsyncMock(return_value=file_obj),
        ), patch(
            "core.file_manager.service.FileManagerService.get_file_content",
            new=AsyncMock(return_value=tpl_bytes),
        ), patch(
            "core.file_manager.service.FileManagerService.upload_file",
            new=AsyncMock(return_value=uploaded),
        ):
            result = asyncio.run(node.execute_async(context))

        self.assertTrue(result.success, result.error)
        payload = result.output_variables["word_generate_result"]
        self.assertEqual(payload["file_id"], "file-xyz")
        self.assertEqual(payload["generate_mode"], "template_fill")

    def test_markdown_missing_content(self):
        node = WordGenerateNode(
            config={
                "generate_mode": "markdown",
                "content_source": "variable",
                "content_variable": "",
            }
        )
        context = NodeContext(variables={}, user_id="u1", db_session=AsyncMock())
        result = asyncio.run(node.execute_async(context))
        self.assertFalse(result.success)

    def test_markdown_unresolved_variable_not_used_as_content(self):
        """缺失变量时不应把 '{{var}}' 字面量写入 Word"""
        node = WordGenerateNode(
            config={
                "generate_mode": "markdown",
                "content_source": "variable",
                "content_variable": "{{missing_report}}",
                "filename": "x.docx",
            }
        )
        context = NodeContext(variables={}, user_id="u1", db_session=AsyncMock())
        result = asyncio.run(node.execute_async(context))
        self.assertFalse(result.success)
        self.assertIn("未找到", result.error or "")

    def test_no_db_session(self):
        node = WordGenerateNode(config={"generate_mode": "markdown"})
        context = NodeContext(variables={}, user_id="u1", db_session=None)
        result = asyncio.run(node.execute_async(context))
        self.assertFalse(result.success)

    def test_template_fill_missing_context_variable(self):
        tpl_bytes = _make_docx_template()
        file_obj = MagicMock()
        file_obj.type = "file"
        file_obj.name = "tpl.docx"
        file_obj.file_ext = "docx"

        node = WordGenerateNode(
            config={
                "generate_mode": "template_fill",
                "template_file_id": "tpl-1",
                "context_source": "variable",
                "context_variable": "{{form_data}}",
                "filename": "contract.docx",
            }
        )
        context = NodeContext(variables={}, user_id="u1", db_session=AsyncMock())
        with patch(
            "core.file_manager.service.FileManagerService.get_by_id",
            new=AsyncMock(return_value=file_obj),
        ), patch(
            "core.file_manager.service.FileManagerService.get_file_content",
            new=AsyncMock(return_value=tpl_bytes),
        ):
            result = asyncio.run(node.execute_async(context))
        self.assertFalse(result.success)
        self.assertIn("上下文", result.error or "")


if __name__ == "__main__":
    unittest.main()
