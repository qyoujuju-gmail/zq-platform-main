"""Agent 侧平台工具门禁与路由辅助。"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from ai_platform.mcp.catalog import ALL_TOOL_SPECS, HANDLERS, get_spec
from ai_platform.mcp.protocol import McpCallContext, McpToolError, ToolSpec
from ai_platform.mcp.settings_service import get_settings
from app.db_dialect import parse_json_value


DEFAULT_TOOL_CONFIG: Dict[str, Any] = {
    "enable_platform_tools": False,
    "platform_tool_names": None,
    "platform_allow_write": False,
}


def normalize_tool_config(raw: Any) -> Dict[str, Any]:
    data = parse_json_value(raw, {}) or {}
    if not isinstance(data, dict):
        data = {}
    names = data.get("platform_tool_names", None)
    if names is not None and not isinstance(names, list):
        names = []
    return {
        "enable_platform_tools": bool(data.get("enable_platform_tools", False)),
        "platform_tool_names": names,
        "platform_allow_write": bool(data.get("platform_allow_write", False)),
    }


def list_platform_specs_for_agent(tool_config: Dict[str, Any]) -> List[ToolSpec]:
    """按 Agent tool_config 过滤平台工具（不依赖 MCP Server 总开关）。"""
    cfg = normalize_tool_config(tool_config)
    if not cfg.get("enable_platform_tools"):
        return []
    enabled_names = cfg.get("platform_tool_names")
    allow_write = bool(cfg.get("platform_allow_write"))
    result: List[ToolSpec] = []
    for spec in ALL_TOOL_SPECS:
        if enabled_names is not None and spec.name not in enabled_names:
            continue
        if spec.risk == "read":
            result.append(spec)
            continue
        if spec.risk == "write" and allow_write:
            result.append(spec)
            continue
        # design / schema 默认不对 Agent 开放
    return result


async def call_platform_tool_for_agent(
    name: str,
    args: Dict[str, Any],
    ctx: McpCallContext,
    tool_config: Dict[str, Any],
) -> Dict[str, Any]:
    """Agent 内部调用平台工具：跳过 endpoint.enabled，使用 tool_config 门禁。"""
    cfg = normalize_tool_config(tool_config)
    if not cfg.get("enable_platform_tools"):
        raise McpToolError("platform_tools_disabled", "未启用平台工具")

    spec = get_spec(name)
    if not spec:
        raise McpToolError("unknown_tool", f"未知工具: {name}")

    enabled_names = cfg.get("platform_tool_names")
    if enabled_names is not None and name not in enabled_names:
        raise McpToolError("tool_disabled", f"工具未启用: {name}")

    if spec.risk in ("design", "schema"):
        raise McpToolError("forbidden", "Agent 不允许调用设计/落库工具")

    if spec.risk == "write":
        if not cfg.get("platform_allow_write"):
            raise McpToolError("write_disabled", "未开启平台写入工具")
        # 双门：同时要求 MCP Server allow_write
        settings = await get_settings(ctx.db)
        if not settings.get("allow_write"):
            raise McpToolError("write_disabled", "MCP Server 未开启运行态写入")

    handler = HANDLERS.get(name)
    if not handler:
        raise McpToolError("unknown_tool", f"未知工具: {name}")
    return await handler(args or {}, ctx)


def is_remote_tool_name(name: str) -> bool:
    return (name or "").startswith("mcp_")
