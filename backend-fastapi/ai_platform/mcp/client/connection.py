"""从 McpServer 行构建远端连接参数。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from ai_platform.mcp.protocol import McpToolError
from app.db_dialect import parse_json_value

CONNECT_TIMEOUT_SEC = 10.0
CALL_TIMEOUT_SEC = 60.0


@dataclass
class RemoteConnection:
    server_id: str
    code: str
    endpoint_url: str
    headers: Dict[str, str]
    allow_write: bool
    enabled_tool_names: Optional[list]
    status: str


def _auth_headers(auth_type: str, auth_config: Any) -> Dict[str, str]:
    config = parse_json_value(auth_config, {}) or {}
    if not isinstance(config, dict):
        config = {}
    auth = (auth_type or "none").strip().lower()
    if auth in ("", "none"):
        return {}
    if auth == "bearer":
        token = str(config.get("token") or config.get("api_key") or "").strip()
        if not token:
            raise McpToolError("invalid_auth", "Bearer Token 未配置")
        return {"Authorization": f"Bearer {token}"}
    raise McpToolError("invalid_auth", f"不支持的鉴权类型: {auth_type}")


def build_connection(server, *, require_enabled: bool = True) -> RemoteConnection:
    """从 ORM / 类对象构建连接参数。"""
    status = (getattr(server, "status", None) or "disabled").strip().lower()
    if require_enabled and status != "enabled":
        raise McpToolError("server_disabled", "外部 MCP 服务未启用")

    url = str(getattr(server, "endpoint_url", "") or "").strip()
    if not url:
        raise McpToolError("invalid_url", "endpoint_url 不能为空")
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise McpToolError("invalid_url", f"无效的 MCP URL: {url}")

    transport = (getattr(server, "transport", None) or "http").strip().lower()
    if transport not in ("http", "streamable_http", "streamable-http"):
        raise McpToolError(
            "unsupported_transport",
            f"仅支持 Streamable HTTP，当前 transport={transport}",
        )

    headers = _auth_headers(
        getattr(server, "auth_type", None) or "bearer",
        getattr(server, "auth_config", None),
    )
    enabled_names = getattr(server, "enabled_tool_names", None)
    if enabled_names is not None and not isinstance(enabled_names, list):
        enabled_names = parse_json_value(enabled_names, None)

    return RemoteConnection(
        server_id=str(getattr(server, "id", "") or ""),
        code=str(getattr(server, "code", "") or ""),
        endpoint_url=url,
        headers=headers,
        allow_write=bool(getattr(server, "allow_write", False)),
        enabled_tool_names=enabled_names,
        status=status,
    )
