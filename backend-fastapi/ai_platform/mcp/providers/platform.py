"""平台 ToolProvider。"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from ai_platform.mcp.catalog import HANDLERS, get_spec
from ai_platform.mcp.protocol import McpCallContext, McpToolError, ToolSpec
from ai_platform.mcp.settings_service import (
    filter_enabled_specs,
    get_settings,
)


def _whitelist_ok(name: str, enabled_names: Optional[List[str]]) -> bool:
    if enabled_names is None:
        return True
    return name in enabled_names


class PlatformToolProvider:
    async def list_tools(self, ctx: McpCallContext) -> List[ToolSpec]:
        settings = await get_settings(ctx.db)
        if not settings.get("enabled"):
            return []
        return filter_enabled_specs(settings)

    async def call_tool(
        self, name: str, args: Dict[str, Any], ctx: McpCallContext
    ) -> Dict[str, Any]:
        settings = await get_settings(ctx.db)
        if not settings.get("enabled"):
            raise McpToolError("disabled", "MCP Server 未启用")
        spec = get_spec(name)
        if not spec:
            raise McpToolError("unknown_tool", f"未知工具: {name}")

        enabled_names = settings.get("enabled_tool_names")
        if not _whitelist_ok(name, enabled_names):
            raise McpToolError("tool_disabled", f"工具未启用: {name}")

        # 风险门禁优先于通用 tool_disabled，便于客户端区分开关
        if spec.risk == "write" and not settings.get("allow_write"):
            raise McpToolError("write_disabled", "未开启运行态写入")
        if spec.risk == "design" and not settings.get("allow_design"):
            raise McpToolError("design_disabled", "未开启设计预览")
        if spec.risk == "schema" and not settings.get("allow_schema_write"):
            raise McpToolError("schema_write_disabled", "未开启设计落库")

        handler = HANDLERS.get(name)
        if not handler:
            raise McpToolError("unknown_tool", f"未知工具: {name}")
        return await handler(args or {}, ctx)
