"""
Excel 解析文件内容加载

支持 file_id / file_url / bytes(base64) 三种来源，供节点与预览 API 复用。
"""
from __future__ import annotations

import base64
import logging
import re
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple
from urllib.parse import parse_qs, urlparse

logger = logging.getLogger(__name__)

MAX_FILE_SIZE = 50 * 1024 * 1024
XLSX_MAGIC = b"PK\x03\x04"

_PLATFORM_FILE_PATTERNS = (
    re.compile(r"/api/core/file_manager/stream/([A-Za-z0-9_-]+)"),
    re.compile(r"/api/core/file_manager/download/([A-Za-z0-9_-]+)"),
    re.compile(r"/api/file_manager/file/download"),
)


@dataclass
class ExcelFileContent:
    content: bytes
    file_name: str = "upload.xlsx"
    file_id: Optional[str] = None
    file_size: int = 0
    source: str = "file_id"


def _extract_scalar_from_object(value: Any, keys: tuple) -> Optional[str]:
    if isinstance(value, dict):
        for key in keys:
            if value.get(key) is not None:
                return str(value[key]).strip()
    return None


def resolve_config_value(context, expr: str) -> str:
    """从节点上下文解析配置表达式（变量名或 {{var}}）。"""
    expr = (expr or "").strip()
    if not expr:
        return ""

    raw = context.get_variable_raw(expr)
    if raw is not None:
        extracted = _extract_scalar_from_object(
            raw, ("id", "file_id", "fileId", "url", "file_url", "fileUrl")
        )
        if extracted:
            return extracted
        if not isinstance(raw, (list, dict)):
            return str(raw).strip()

    resolved = context.resolve_template(expr)
    return resolved.strip() if resolved else ""


def _extract_platform_file_id(url: str) -> Optional[str]:
    for pattern in _PLATFORM_FILE_PATTERNS:
        if pattern.pattern.endswith("download"):
            if pattern.search(url):
                parsed = urlparse(url)
                qs = parse_qs(parsed.query)
                for key in ("file_id", "fileId", "id"):
                    if qs.get(key):
                        return qs[key][0]
            continue
        match = pattern.search(url)
        if match:
            return match.group(1)
    return None


def _decode_bytes_value(raw: Any) -> Tuple[Optional[bytes], Optional[str]]:
    if raw is None:
        return None, "字节内容为空"

    if isinstance(raw, (bytes, bytearray)):
        data = bytes(raw)
        return data, None

    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return None, "字节内容为空"
        if text.startswith("data:"):
            if ";base64," in text:
                text = text.split(";base64,", 1)[1]
            else:
                return None, "无效的 Data URL 格式"
        try:
            return base64.b64decode(text, validate=False), None
        except Exception as exc:
            return None, f"Base64 解码失败: {exc}"

    if isinstance(raw, dict):
        for key in ("content", "base64", "data", "bytes", "file_content", "body"):
            if key in raw and raw[key] is not None:
                return _decode_bytes_value(raw[key])
        return None, "字节变量对象中未找到 content/base64 字段"

    return None, f"不支持的字节变量类型: {type(raw).__name__}"


def _validate_xlsx_content(content: bytes, file_name: str = "") -> Optional[str]:
    if not content:
        return "文件内容为空"
    if len(content) > MAX_FILE_SIZE:
        return f"文件大小超过限制 ({MAX_FILE_SIZE // 1024 // 1024}MB)"
    if not content.startswith(XLSX_MAGIC):
        if not (file_name or "").lower().endswith(".xlsx"):
            return "仅支持 .xlsx 格式"
    return None


async def _load_from_file_id(db, file_id: str) -> Tuple[Optional[ExcelFileContent], Optional[str]]:
    from core.file_manager.service import FileManagerService

    file_obj = await FileManagerService.get_by_id(db, file_id)
    if not file_obj or file_obj.type != "file":
        return None, f"文件不存在: {file_id}"

    file_name = file_obj.name or "upload.xlsx"
    file_ext = (file_obj.file_ext or "").lower().lstrip(".")
    if not file_name.lower().endswith(".xlsx") and file_ext != "xlsx":
        return None, "仅支持 .xlsx 格式"

    content = await FileManagerService.get_file_content(db, file_id, max_size=MAX_FILE_SIZE)
    if not content:
        return None, "无法读取文件内容"

    err = _validate_xlsx_content(content, file_name)
    if err:
        return None, err

    return ExcelFileContent(
        content=content,
        file_name=file_name,
        file_id=file_id,
        file_size=len(content),
        source="file_id",
    ), None


async def _download_url(url: str) -> Tuple[Optional[bytes], Optional[str], str]:
    import httpx

    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return None, "仅支持 http/https URL", "download.xlsx"

    file_name = parsed.path.rsplit("/", 1)[-1] or "download.xlsx"
    try:
        async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
            async with client.stream("GET", url) as resp:
                if resp.status_code != 200:
                    return None, f"下载失败: HTTP {resp.status_code}", file_name
                chunks = []
                total = 0
                async for chunk in resp.aiter_bytes():
                    total += len(chunk)
                    if total > MAX_FILE_SIZE:
                        return None, f"文件大小超过限制 ({MAX_FILE_SIZE // 1024 // 1024}MB)", file_name
                    chunks.append(chunk)
                content = b"".join(chunks)
    except Exception as exc:
        logger.exception("下载 Excel URL 失败: %s", url)
        return None, f"下载失败: {exc}", file_name

    err = _validate_xlsx_content(content, file_name)
    if err:
        return None, err, file_name
    return content, None, file_name


async def load_excel_content(
    db,
    context,
    config: Dict[str, Any],
    *,
    inline_bytes: Optional[str] = None,
) -> Tuple[Optional[ExcelFileContent], Optional[str]]:
    """
    按 config.file_source 加载 Excel 字节。

    inline_bytes: 预览 API 直接传入的 base64（可选）
    """
    file_source = config.get("file_source", "file_id")

    if file_source == "file_id":
        file_id_expr = (config.get("file_id") or "").strip()
        if not file_id_expr:
            return None, "请配置文件 ID"
        file_id = resolve_config_value(context, file_id_expr)
        if not file_id:
            return None, "文件 ID 为空"
        return await _load_from_file_id(db, file_id)

    if file_source == "file_url":
        url_expr = (config.get("file_url") or "").strip()
        if not url_expr:
            return None, "请配置文件 URL"
        url = resolve_config_value(context, url_expr)
        if not url:
            return None, "文件 URL 为空"

        platform_file_id = _extract_platform_file_id(url)
        if platform_file_id and db:
            return await _load_from_file_id(db, platform_file_id)

        # 无 scheme 的相对路径无法直接下载
        parsed = urlparse(url)
        if not parsed.scheme and not parsed.netloc:
            return None, "相对路径 URL 请使用平台 /api/core/file_manager/stream/{id} 格式，或填写完整 http(s) URL"

        content, err, file_name = await _download_url(url)
        if content is None:
            return None, err or "下载失败"
        return ExcelFileContent(
            content=content,
            file_name=file_name,
            file_size=len(content),
            source="file_url",
        ), None

    if file_source == "bytes":
        if inline_bytes:
            try:
                content = base64.b64decode(inline_bytes, validate=False)
            except Exception as exc:
                return None, f"Base64 解码失败: {exc}"
            err = _validate_xlsx_content(content)
            if err:
                return None, err
            return ExcelFileContent(
                content=content,
                file_name="variable.xlsx",
                file_size=len(content),
                source="bytes",
            ), None

        var_expr = (config.get("file_variable") or "").strip()
        if not var_expr:
            return None, "请配置文件字节变量"
        raw = context.get_variable_raw(var_expr)
        if raw is None:
            resolved = resolve_config_value(context, var_expr)
            if resolved and resolved != var_expr:
                raw = resolved
        content, err = _decode_bytes_value(raw)
        if err:
            return None, err
        err = _validate_xlsx_content(content or b"")
        if err:
            return None, err
        return ExcelFileContent(
            content=content or b"",
            file_name="variable.xlsx",
            file_size=len(content or b""),
            source="bytes",
        ), None

    return None, f"不支持的文件来源: {file_source}"


class PreviewContext:
    """预览 API 使用的简易上下文（无工作流变量）。"""

    def __init__(self, variables: Optional[Dict[str, Any]] = None):
        self.variables = variables or {}

    def get_variable_raw(self, expr: str) -> Any:
        expr = (expr or "").strip()
        if not expr:
            return None
        import re

        match = re.match(r"^\{\{\s*(.+?)\s*\}\}$", expr)
        key = match.group(1).strip() if match else expr
        return self.variables.get(key)

    def resolve_template(self, template: str) -> str:
        import re

        result = template or ""
        for match in re.finditer(r"\{\{\s*(.+?)\s*\}\}", result):
            key = match.group(1).strip()
            val = self.variables.get(key)
            if val is not None:
                result = result.replace(match.group(0), str(val))
        return result
