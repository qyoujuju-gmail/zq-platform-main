"""
Word 生成引擎
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any, Dict, Optional

from .config import DOCX_MIME, WordGenerateConfig
from .markdown_to_docx import extract_text_preview, markdown_to_docx_bytes
from .template_fill import render_template_docx

logger = logging.getLogger(__name__)


@dataclass
class WordGenerateResult:
    success: bool
    content: Optional[bytes] = None
    file_name: str = "document.docx"
    file_size: int = 0
    generate_mode: str = "markdown"
    text_preview: str = ""
    error_message: str = ""


def ensure_docx_filename(name: str) -> str:
    name = (name or "").strip() or "document.docx"
    # 清理不安全字符
    name = re.sub(r'[<>:"/\\|?*]', "_", name)
    if not name.lower().endswith(".docx"):
        name = f"{name}.docx"
    return name


class WordGenerateEngine:
    """同步引擎：输入配置与内容，输出 docx 字节。"""

    def generate(
        self,
        config: WordGenerateConfig,
        *,
        markdown: str = "",
        template_bytes: Optional[bytes] = None,
        context: Optional[Dict[str, Any]] = None,
        filename: Optional[str] = None,
    ) -> WordGenerateResult:
        mode = (config.generate_mode or "markdown").strip()
        file_name = ensure_docx_filename(filename or config.filename)

        try:
            if mode == "template_fill":
                if not template_bytes:
                    return WordGenerateResult(
                        success=False,
                        error_message="模板内容为空",
                        generate_mode=mode,
                        file_name=file_name,
                    )
                content = render_template_docx(template_bytes, context or {})
            elif mode == "markdown":
                content = markdown_to_docx_bytes(
                    markdown or "",
                    title=config.title,
                    font_name=config.font_name,
                    font_size=config.font_size,
                )
            else:
                return WordGenerateResult(
                    success=False,
                    error_message=f"不支持的生成模式: {mode}",
                    generate_mode=mode,
                    file_name=file_name,
                )

            preview = extract_text_preview(content, 500)
            return WordGenerateResult(
                success=True,
                content=content,
                file_name=file_name,
                file_size=len(content),
                generate_mode=mode,
                text_preview=preview,
            )
        except Exception as exc:
            logger.exception("Word 生成失败: %s", exc)
            return WordGenerateResult(
                success=False,
                error_message=str(exc),
                generate_mode=mode,
                file_name=file_name,
            )

    @staticmethod
    def build_output_payload(
        result: WordGenerateResult,
        *,
        file_id: str = "",
        file_url: str = "",
    ) -> Dict[str, Any]:
        return {
            "file_id": file_id,
            "file_url": file_url,
            "file_name": result.file_name,
            "file_size": result.file_size,
            "mime_type": DOCX_MIME,
            "generate_mode": result.generate_mode,
            "text_preview": result.text_preview,
        }
