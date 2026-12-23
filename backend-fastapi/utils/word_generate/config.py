"""
Word 生成配置
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


DOCX_MIME = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
)
MAX_TEMPLATE_SIZE = 20 * 1024 * 1024


@dataclass
class WordGenerateConfig:
    generate_mode: str = "markdown"  # markdown | template_fill
    filename: str = "document.docx"
    output_variable: str = "word_generate_result"
    timeout: int = 60

    # template_fill
    template_file_id: str = ""
    context_source: str = "variable"  # variable | inline_json
    context_variable: str = ""
    inline_context: str = ""

    # markdown
    content_source: str = "variable"  # variable | template_string
    content_variable: str = ""
    content_template: str = ""
    title: str = ""
    font_name: str = "Microsoft YaHei"
    font_size: int = 11

    @classmethod
    def from_dict(cls, data: Dict[str, Any] | None) -> "WordGenerateConfig":
        if not data:
            return cls()
        return cls(
            generate_mode=(data.get("generate_mode") or "markdown").strip(),
            filename=(data.get("filename") or "document.docx").strip()
            or "document.docx",
            output_variable=(
                data.get("output_variable") or "word_generate_result"
            ).strip()
            or "word_generate_result",
            timeout=int(data.get("timeout") or 60),
            template_file_id=(data.get("template_file_id") or "").strip(),
            context_source=(data.get("context_source") or "variable").strip(),
            context_variable=(data.get("context_variable") or "").strip(),
            inline_context=data.get("inline_context") or "",
            content_source=(data.get("content_source") or "variable").strip(),
            content_variable=(data.get("content_variable") or "").strip(),
            content_template=data.get("content_template") or "",
            title=(data.get("title") or "").strip(),
            font_name=(data.get("font_name") or "Microsoft YaHei").strip()
            or "Microsoft YaHei",
            font_size=int(data.get("font_size") or 11),
        )
