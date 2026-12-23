"""docxtpl 模板填充单元测试"""
import io
import unittest

from docx import Document

from utils.word_generate.template_fill import render_template_docx


def _make_template_bytes() -> bytes:
    doc = Document()
    doc.add_paragraph("Hello {{ name }}")
    doc.add_paragraph("{% for item in items %}- {{ item }}{% endfor %}")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


class TestTemplateFill(unittest.TestCase):
    def test_render_variables(self):
        tpl = _make_template_bytes()
        out = render_template_docx(
            tpl,
            {"name": "Alice", "items": ["a", "b"]},
        )
        self.assertTrue(out.startswith(b"PK\x03\x04"))
        doc = Document(io.BytesIO(out))
        texts = "\n".join(p.text for p in doc.paragraphs)
        self.assertIn("Hello Alice", texts)
        self.assertIn("- a", texts)
        self.assertIn("- b", texts)

    def test_invalid_template(self):
        with self.assertRaises(ValueError):
            render_template_docx(b"not-a-docx", {})

    def test_validate_rejects_non_zip_named_docx(self):
        from utils.word_generate.content_loader import _validate_docx

        self.assertIsNotNone(_validate_docx(b"plain-text", "fake.docx"))


if __name__ == "__main__":
    unittest.main()
