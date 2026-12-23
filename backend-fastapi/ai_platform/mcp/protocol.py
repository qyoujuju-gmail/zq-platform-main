"""统一工具协议（Server 使用，Client 预留同一接口）。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional, Protocol, runtime_checkable

from sqlalchemy.ext.asyncio import AsyncSession


@dataclass
class ToolSpec:
    name: str
    description: str
    parameters: Dict[str, Any]
    source: Literal["platform", "mcp_remote"] = "platform"
    risk: Literal["read", "write", "design", "schema"] = "read"


@dataclass
class McpCallContext:
    user_id: str
    db: AsyncSession
    is_superuser: bool = False
    role_ids: List[str] = field(default_factory=list)
    dept_id: Optional[str] = None
    username: str = ""
    extras: Dict[str, Any] = field(default_factory=dict)


class McpToolError(Exception):
    def __init__(self, code: str, message: str, data: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data or {}


def coerce_int(value: Any, default: int, *, min_value: int = 1, max_value: int = 100) -> int:
    if value is None or value == "":
        n = default
    else:
        try:
            n = int(value)
        except (TypeError, ValueError):
            n = default
    return max(min_value, min(n, max_value))


@runtime_checkable
class ToolProvider(Protocol):
    async def list_tools(self, ctx: McpCallContext) -> List[ToolSpec]:
        ...

    async def call_tool(
        self, name: str, args: Dict[str, Any], ctx: McpCallContext
    ) -> Dict[str, Any]:
        ...
