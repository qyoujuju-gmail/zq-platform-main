"""
docxtpl 模板填充
"""
from __future__ import annotations

import io
from typing import Any, Dict

from docxtpl import DocxTemplate

from .config import MAX_TEMPLATE_SIZE


def render_template_docx(template_bytes: bytes, context: Dict[str, Any]) -> bytes:
    if not template_bytes:
        raise ValueError("模板内容为空")
    if len(template_bytes) > MAX_TEMPLATE_SIZE:
        raise ValueError(
            f"模板大小超过限制 ({MAX_TEMPLATE_SIZE // 1024 // 1024}MB)"
        )
    if not template_bytes.startswith(b"PK\x03\x04"):
        raise ValueError("仅支持 .docx 模板文件")

    tpl = DocxTemplate(io.BytesIO(template_bytes))
    tpl.render(context or {})
    out = io.BytesIO()
    tpl.save(out)
    return out.getvalue()
