#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Markdown 编辑器 PDF 导出（对齐 zq-md Electron printToPDF 的纸张/边距语义）。

前端传入已用 buildExportFullHTML(..., pdfSettings) 构建的完整 HTML
（内容区样式不含页边距，页边距由本模块 @page / 引擎边距控制）。
"""
from __future__ import annotations

import ipaddress
import logging
import re
from typing import Any, Dict, Optional
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

try:
    from weasyprint import HTML, URLFetcher
    from weasyprint.text.fonts import FontConfiguration
    WEASYPRINT_AVAILABLE = True
except (ImportError, OSError) as e:
    HTML = None  # type: ignore
    URLFetcher = None  # type: ignore
    FontConfiguration = None  # type: ignore
    WEASYPRINT_AVAILABLE = False
    logger.warning("WeasyPrint unavailable for mark PDF export: %s", e)

# 与 web/packages/zq-mark-editor/src/shared/pdf-export.ts 保持一致（英寸）
PAPER_INCHES = {
    "A3": (11.69, 16.54),
    "A4": (8.27, 11.69),
    "A5": (5.83, 8.27),
    "Letter": (8.5, 11.0),
    "Legal": (8.5, 14.0),
}

ALLOWED_PAPER = set(PAPER_INCHES.keys())
ALLOWED_ORIENTATION = {"portrait", "landscape"}
MARGIN_MIN = 0.0
MARGIN_MAX = 2.0
MAX_HTML_CHARS = 15_000_000
_LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}


def normalize_pdf_settings(raw: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    data = raw or {}
    paper = str(data.get("paperSize") or data.get("paper_size") or "A4")
    if paper not in ALLOWED_PAPER:
        paper = "A4"
    orientation = str(data.get("orientation") or "portrait").lower()
    if orientation not in ALLOWED_ORIENTATION:
        orientation = "portrait"

    def _margin(key_camel: str, key_snake: str, default: float) -> float:
        val = data.get(key_camel, data.get(key_snake, default))
        try:
            n = float(val)
        except (TypeError, ValueError):
            n = default
        return max(MARGIN_MIN, min(MARGIN_MAX, n))

    def _bool(key_camel: str, key_snake: str, default: bool = True) -> bool:
        val = data.get(key_camel, data.get(key_snake, default))
        if isinstance(val, str):
            return val.strip().lower() not in ("0", "false", "no", "off")
        if val is None:
            return default
        return bool(val)

    return {
        "paperSize": paper,
        "orientation": orientation,
        "marginTop": _margin("marginTop", "margin_top", 0.75),
        "marginBottom": _margin("marginBottom", "margin_bottom", 0.75),
        "marginLeft": _margin("marginLeft", "margin_left", 0.75),
        "marginRight": _margin("marginRight", "margin_right", 0.75),
        "tableSplitAcrossPages": _bool(
            "tableSplitAcrossPages", "table_split_across_pages", True
        ),
        "tableRepeatHeader": _bool("tableRepeatHeader", "table_repeat_header", True),
    }


def _page_size_css(settings: Dict[str, Any]) -> str:
    w, h = PAPER_INCHES[settings["paperSize"]]
    if settings["orientation"] == "landscape":
        w, h = h, w
    return f"{w}in {h}in"


def _page_css(settings: Dict[str, Any]) -> str:
    """对齐 Electron printToPDF：页边距由引擎控制，不依赖 body padding。"""
    split = settings.get("tableSplitAcrossPages", True)
    repeat = bool(settings.get("tableRepeatHeader", True) and split)
    table_break = "auto" if split else "avoid"
    thead_display = "table-header-group" if repeat else "table-row-group"
    return f"""
@page {{
  size: {_page_size_css(settings)};
  margin: {settings['marginTop']}in {settings['marginRight']}in {settings['marginBottom']}in {settings['marginLeft']}in;
}}
table {{
  page-break-inside: {table_break};
  break-inside: {table_break};
}}
thead {{
  display: {thead_display};
}}
tfoot {{
  display: table-footer-group;
}}
tr {{
  page-break-inside: avoid;
  break-inside: avoid;
  page-break-after: auto;
}}
"""


_TABLE_FIRST_BODY_ROW = re.compile(
    r"(<table\b[^>]*>)(\s*)(<tbody\b[^>]*>)(\s*)(<tr\b[^>]*>[\s\S]*?</tr>)",
    re.IGNORECASE,
)


def promote_table_headers(html: str) -> str:
    """把 tbody 首行 th 提升为 thead，供 WeasyPrint 续页重复表头。"""

    def repl(match: re.Match) -> str:
        table_open, sp1, tbody_open, sp2, first_tr = match.groups()
        if not re.search(r"<th\b", first_tr, flags=re.IGNORECASE):
            return match.group(0)
        return f"{table_open}{sp1}<thead>{first_tr}</thead>{sp1}{tbody_open}{sp2}"

    return _TABLE_FIRST_BODY_ROW.sub(repl, html)


def inject_page_css(html: str, settings: Dict[str, Any]) -> str:
    style = f'<style id="zq-mark-pdf-page">{_page_css(settings)}</style>'
    if re.search(r"</head\s*>", html, flags=re.IGNORECASE):
        return re.sub(r"</head\s*>", style + "</head>", html, count=1, flags=re.IGNORECASE)
    return style + html


def _default_port(scheme: str) -> int:
    return 443 if (scheme or "").lower() == "https" else 80


def _origin_key(parsed) -> tuple:
    host = (parsed.hostname or "").lower().strip("[]")
    port = parsed.port or _default_port(parsed.scheme)
    return host, port


def _host_is_private(host: str) -> bool:
    host = (host or "").lower().strip("[]")
    if not host or host in _LOOPBACK_HOSTS:
        return True
    try:
        ip = ipaddress.ip_address(host)
        return bool(
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
        )
    except ValueError:
        return False


def _is_allowed_fetch_url(url: str, internal_base: str) -> bool:
    parsed = urlparse(url)
    scheme = (parsed.scheme or "").lower()
    if scheme == "data":
        return True
    if scheme not in ("http", "https"):
        return False
    if internal_base and _origin_key(parsed) == _origin_key(urlparse(internal_base)):
        return True
    return not _host_is_private(parsed.hostname or "")


def _rewrite_asset_url(url: str, internal_base: str) -> str:
    """把前端 /basic-api 代理路径改写为后端可访问的绝对地址。"""
    if not url or url.startswith("data:") or url.startswith("blob:"):
        return url
    parsed = urlparse(url)
    path = parsed.path or ""
    # Vite/nginx 前端代理前缀，后端实际路由无此前缀
    if path.startswith("/basic-api"):
        path = path[len("/basic-api") :] or "/"
    if parsed.scheme in ("http", "https"):
        if path != (parsed.path or ""):
            abs_url = (internal_base or f"{parsed.scheme}://{parsed.netloc}").rstrip("/") + path
            if parsed.query:
                abs_url = f"{abs_url}?{parsed.query}"
            return abs_url
        return url
    if not path.startswith("/"):
        path = "/" + path
    abs_url = (internal_base or "").rstrip("/") + path
    if parsed.query:
        abs_url = f"{abs_url}?{parsed.query}"
    return abs_url


if URLFetcher is not None:
    class _MarkPdfUrlFetcher(URLFetcher):  # type: ignore[misc]
        """只允许 data/http(s)；内网仅放行本服务，避免 file:// 与 SSRF。"""

        def __init__(self, internal_base: str):
            super().__init__(
                timeout=15,
                allowed_protocols={"http", "https", "data"},
                allow_redirects=False,
            )
            self._internal_base = internal_base or ""

        def fetch(self, url, headers=None):
            rewritten = _rewrite_asset_url(url, self._internal_base)
            if not _is_allowed_fetch_url(rewritten, self._internal_base):
                raise ValueError(f"blocked URL: {url}")
            return super().fetch(rewritten, headers=headers)
else:
    _MarkPdfUrlFetcher = None  # type: ignore[misc,assignment]


def html_to_pdf_bytes(
    html: str,
    *,
    settings: Optional[Dict[str, Any]] = None,
    internal_base: str = "",
) -> bytes:
    if not WEASYPRINT_AVAILABLE or HTML is None:
        raise RuntimeError(
            "WeasyPrint 不可用，无法生成 PDF。"
            "请安装系统依赖: brew install pango gdk-pixbuf libffi"
        )
    if not html or not str(html).strip():
        raise ValueError("导出内容不能为空")
    if len(html) > MAX_HTML_CHARS:
        raise ValueError("导出内容过大")

    normalized = normalize_pdf_settings(settings)
    html_out = html
    if normalized.get("tableRepeatHeader", True) and normalized.get(
        "tableSplitAcrossPages", True
    ):
        html_out = promote_table_headers(html_out)
    full_html = inject_page_css(html_out, normalized)
    font_config = FontConfiguration() if FontConfiguration is not None else None
    kwargs: Dict[str, Any] = {"string": full_html}
    if internal_base:
        kwargs["base_url"] = internal_base.rstrip("/") + "/"
    if _MarkPdfUrlFetcher is not None:
        kwargs["url_fetcher"] = _MarkPdfUrlFetcher(internal_base)
    doc = HTML(**kwargs)
    return doc.write_pdf(font_config=font_config)
