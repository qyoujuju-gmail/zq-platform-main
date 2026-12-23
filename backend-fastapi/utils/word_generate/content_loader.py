"""
Word 模板文件加载
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

from utils.excel_parse_content import resolve_config_value

from .config import MAX_TEMPLATE_SIZE

logger = logging.getLogger(__name__)


@dataclass
class DocxFileContent:
    content: bytes
    file_name: str = "template.docx"
    file_id: Optional[str] = None
    file_size: int = 0


def _validate_docx(content: bytes, file_name: str = "") -> Optional[str]:
    if not content:
        return "模板内容为空"
    if len(content) > MAX_TEMPLATE_SIZE:
        return f"模板大小超过限制 ({MAX_TEMPLATE_SIZE // 1024 // 1024}MB)"
    # .docx 为 ZIP 包，必须以 PK 魔数开头；仅靠扩展名不足以判断
    if not content.startswith(b"PK\x03\x04"):
        return "仅支持有效的 .docx 模板文件"
    if file_name and not file_name.lower().endswith(".docx"):
        return "仅支持 .docx 模板"
    return None


async def load_docx_template(
    db,
    context,
    template_file_id_expr: str,
) -> Tuple[Optional[DocxFileContent], Optional[str]]:
    from core.file_manager.service import FileManagerService

    expr = (template_file_id_expr or "").strip()
    if not expr:
        return None, "请配置模板文件 ID"

    file_id = resolve_config_value(context, expr)
    if not file_id:
        return None, "模板文件 ID 为空"

    file_obj = await FileManagerService.get_by_id(db, file_id)
    if not file_obj or file_obj.type != "file":
        return None, f"模板文件不存在: {file_id}"

    file_name = file_obj.name or "template.docx"
    file_ext = (file_obj.file_ext or "").lower().lstrip(".")
    if not file_name.lower().endswith(".docx") and file_ext != "docx":
        return None, "仅支持 .docx 模板"

    content = await FileManagerService.get_file_content(
        db, file_id, max_size=MAX_TEMPLATE_SIZE
    )
    if not content:
        return None, "无法读取模板文件内容"

    err = _validate_docx(content, file_name)
    if err:
        return None, err

    return DocxFileContent(
        content=content,
        file_name=file_name,
        file_id=file_id,
        file_size=len(content),
    ), None


def resolve_context_dict(
    context,
    *,
    context_source: str,
    context_variable: str,
    inline_context: str,
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    import json

    if context_source == "inline_json":
        text = (inline_context or "").strip()
        if not text:
            return {}, None
        resolved = context.resolve_template(text) if hasattr(context, "resolve_template") else text
        try:
            data = json.loads(resolved)
        except Exception as exc:
            return None, f"内联上下文 JSON 解析失败: {exc}"
        if not isinstance(data, dict):
            return None, "内联上下文必须是 JSON 对象"
        return data, None

    # variable
    expr = (context_variable or "").strip()
    if not expr:
        # 默认使用全部变量（过滤内部键）
        variables = getattr(context, "variables", {}) or {}
        return {
            k: v
            for k, v in variables.items()
            if not str(k).startswith("_")
        }, None

    # 已显式配置上下文变量时，缺失应报错，避免静默用 {} 渲染出空白文档
    raw = None
    if hasattr(context, "get_variable_raw"):
        raw = context.get_variable_raw(expr)

    if raw is None:
        return None, "上下文变量为空或未找到"
    if isinstance(raw, dict):
        return raw, None
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return None, "上下文变量为空或未找到"
        try:
            data = json.loads(text)
        except Exception as exc:
            return None, f"上下文变量不是合法 JSON: {exc}"
        if not isinstance(data, dict):
            return None, "上下文变量必须是对象"
        return data, None
    return None, f"不支持的上下文类型: {type(raw).__name__}"


def resolve_markdown_content(
    context,
    *,
    content_source: str,
    content_variable: str,
    content_template: str,
) -> Tuple[Optional[str], Optional[str]]:
    if content_source == "template_string":
        text = content_template or ""
        if not text.strip():
            return None, "请配置 Markdown 内容模板"
        if hasattr(context, "resolve_template"):
            text = context.resolve_template(text)
        if not (text or "").strip():
            return None, "Markdown 内容为空"
        return text, None

    expr = (content_variable or "").strip()
    if not expr:
        # 兼容：若填了 content_template 也可用
        if (content_template or "").strip():
            text = content_template
            if hasattr(context, "resolve_template"):
                text = context.resolve_template(content_template)
            if not (text or "").strip():
                return None, "Markdown 内容为空"
            return text, None
        return None, "请配置内容变量或内容模板"

    # 变量模式只用 get_variable_raw，避免 resolve_template 在变量缺失时
    # 原样返回 "{{var}}" 被误当作正文写入 Word
    raw = None
    if hasattr(context, "get_variable_raw"):
        raw = context.get_variable_raw(expr)

    if raw is None:
        return None, "内容变量为空或未找到"

    if isinstance(raw, (dict, list)):
        import json
        return json.dumps(raw, ensure_ascii=False, indent=2), None

    text = str(raw)
    if not text.strip():
        return None, "Markdown 内容为空"
    return text, None
