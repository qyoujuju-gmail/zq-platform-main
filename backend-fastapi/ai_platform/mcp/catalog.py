"""平台 MCP 工具目录。"""
from __future__ import annotations

from typing import Any, Awaitable, Callable, Dict, List

from ai_platform.mcp.protocol import McpCallContext, ToolSpec
from ai_platform.mcp.tools import discovery, form_data, form_design, knowledge

ToolHandler = Callable[[Dict[str, Any], McpCallContext], Awaitable[Dict[str, Any]]]

ALL_TOOL_SPECS: List[ToolSpec] = [
    *discovery.SPECS,
    *form_data.SPECS,
    *knowledge.SPECS,
    *form_design.SPECS,
]

HANDLERS: Dict[str, ToolHandler] = {
    **discovery.HANDLERS,
    **form_data.HANDLERS,
    **knowledge.HANDLERS,
    **form_design.HANDLERS,
}

WRITE_TOOLS = {s.name for s in ALL_TOOL_SPECS if s.risk == "write"}
DESIGN_TOOLS = {s.name for s in ALL_TOOL_SPECS if s.risk == "design"}
SCHEMA_TOOLS = {s.name for s in ALL_TOOL_SPECS if s.risk == "schema"}


def get_spec(name: str) -> ToolSpec | None:
    for spec in ALL_TOOL_SPECS:
        if spec.name == name:
            return spec
    return None
