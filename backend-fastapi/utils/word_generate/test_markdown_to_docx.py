"""Markdown → docx 单元测试"""
import unittest

from docx import Document
from io import BytesIO

from utils.word_generate.markdown_to_docx import (
    extract_text_preview,
    markdown_to_docx_bytes,
)


class TestMarkdownToDocx(unittest.TestCase):
    def test_headings_lists_and_inline(self):
        md = """# Title One

## Section

- item **bold**
- item *italic*

1. first
2. second

```
code line
```

---

Normal paragraph with `code`.
"""
        content = markdown_to_docx_bytes(md, title="Doc Title", font_name="Arial", font_size=11)
        self.assertTrue(content.startswith(b"PK\x03\x04"))
        doc = Document(BytesIO(content))
        texts = [p.text for p in doc.paragraphs if p.text.strip()]
        joined = "\n".join(texts)
        self.assertIn("Doc Title", joined)
        self.assertIn("Title One", joined)
        self.assertIn("item bold", joined)
        self.assertIn("code line", joined)

    def test_extract_preview(self):
        content = markdown_to_docx_bytes("# Hello\n\nWorld")
        preview = extract_text_preview(content, 50)
        self.assertIn("Hello", preview)

    def test_inline_styles_do_not_crash(self):
        content = markdown_to_docx_bytes("**bold** and *italic* and `code`")
        self.assertTrue(content.startswith(b"PK\x03\x04"))

    def test_markdown_table_renders_as_word_table(self):
        md = """介绍文字

| 策略类型 | 核心逻辑 | 适用人群 |
| :--- | :---: | ---: |
| **数字极简主义** | 减少干扰<br>聚焦深度 | 易分心者 |
| 知识管理系统 | 结构化沉淀 | 研究者 |

结尾。
"""
        content = markdown_to_docx_bytes(md, font_name="Arial", font_size=11)
        doc = Document(BytesIO(content))
        self.assertEqual(len(doc.tables), 1)
        table = doc.tables[0]
        self.assertEqual(len(table.rows), 3)  # header + 2 data rows
        self.assertEqual(len(table.columns), 3)
        self.assertEqual(table.cell(0, 0).text.strip(), "策略类型")
        self.assertIn("数字极简主义", table.cell(1, 0).text)
        self.assertIn("减少干扰", table.cell(1, 1).text)
        self.assertIn("聚焦深度", table.cell(1, 1).text)
        # 预览应包含表格文本
        preview = extract_text_preview(content, 500)
        self.assertIn("策略类型", preview)
        self.assertIn("知识管理系统", preview)


if __name__ == "__main__":
    unittest.main()
