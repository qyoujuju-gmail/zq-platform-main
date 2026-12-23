"""
Word 生成工具包

供 AI 工作流 word_generate 节点与预览 API 复用。
"""
from .config import DOCX_MIME, MAX_TEMPLATE_SIZE, WordGenerateConfig
from .content_loader import (
    DocxFileContent,
    load_docx_template,
    resolve_context_dict,
    resolve_markdown_content,
)
from .engine import WordGenerateEngine, WordGenerateResult, ensure_docx_filename
from .markdown_to_docx import extract_text_preview, markdown_to_docx_bytes
from .template_fill import render_template_docx

__all__ = [
    "DOCX_MIME",
    "MAX_TEMPLATE_SIZE",
    "WordGenerateConfig",
    "WordGenerateEngine",
    "WordGenerateResult",
    "DocxFileContent",
    "ensure_docx_filename",
    "extract_text_preview",
    "load_docx_template",
    "markdown_to_docx_bytes",
    "render_template_docx",
    "resolve_context_dict",
    "resolve_markdown_content",
]
