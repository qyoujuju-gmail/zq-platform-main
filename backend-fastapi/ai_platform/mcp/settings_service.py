"""MCP Server 配置读写。"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.mcp.catalog import ALL_TOOL_SPECS, DESIGN_TOOLS, SCHEMA_TOOLS, WRITE_TOOLS
from ai_platform.models.mcp import McpEndpoint
from app.db_dialect import parse_json_value


DEFAULT_RATE_LIMIT = 60

# enabled_tool_names:
#   None  — 暴露全部已注册工具（再按开关过滤）
#   []    — 不暴露任何工具
#   [...] — 仅这些工具
DEFAULT_SETTINGS: Dict[str, Any] = {
    "enabled": False,
    "allow_write": False,
    "allow_design": False,
    "allow_schema_write": False,
    "enabled_tool_names": None,
    "rate_limit_per_minute": DEFAULT_RATE_LIMIT,
}


async def get_endpoint(db: AsyncSession) -> Optional[McpEndpoint]:
    result = await db.execute(
        select(McpEndpoint).where(McpEndpoint.is_deleted == False).limit(1)  # noqa: E712
    )
    return result.scalar_one_or_none()


def _names_from_row(endpoint: McpEndpoint) -> Optional[List[str]]:
    raw = endpoint.enabled_tool_names
    if raw is None:
        return None
    parsed = parse_json_value(raw, None)
    if parsed is None:
        return None
    if not isinstance(parsed, list):
        return []
    return list(parsed)


async def get_settings(db: AsyncSession) -> Dict[str, Any]:
    endpoint = await get_endpoint(db)
    if not endpoint:
        return dict(DEFAULT_SETTINGS)
    return {
        "enabled": bool(endpoint.enabled),
        "allow_write": bool(endpoint.allow_write),
        "allow_design": bool(getattr(endpoint, "allow_design", False)),
        "allow_schema_write": bool(getattr(endpoint, "allow_schema_write", False)),
        "enabled_tool_names": _names_from_row(endpoint),
        "rate_limit_per_minute": int(endpoint.rate_limit_per_minute or DEFAULT_RATE_LIMIT),
    }


async def update_settings(db: AsyncSession, data: Dict[str, Any]) -> Dict[str, Any]:
    endpoint = await get_endpoint(db)
    if not endpoint:
        endpoint = McpEndpoint(
            enabled=False,
            allow_write=False,
            allow_design=False,
            allow_schema_write=False,
            enabled_tool_names=None,
            rate_limit_per_minute=DEFAULT_RATE_LIMIT,
        )
        db.add(endpoint)
        await db.flush()
    if "enabled" in data:
        endpoint.enabled = bool(data["enabled"])
    if "allow_write" in data:
        endpoint.allow_write = bool(data["allow_write"])
    if "allow_design" in data:
        endpoint.allow_design = bool(data["allow_design"])
    if "allow_schema_write" in data:
        endpoint.allow_schema_write = bool(data["allow_schema_write"])
    if "enabled_tool_names" in data:
        names = data["enabled_tool_names"]
        if names is None:
            endpoint.enabled_tool_names = None
        else:
            valid = {s.name for s in ALL_TOOL_SPECS}
            endpoint.enabled_tool_names = [n for n in names if n in valid]
    if "rate_limit_per_minute" in data:
        try:
            limit = int(data["rate_limit_per_minute"])
        except (TypeError, ValueError):
            limit = DEFAULT_RATE_LIMIT
        endpoint.rate_limit_per_minute = max(1, min(limit, 600))
    await db.flush()
    return await get_settings(db)


def filter_enabled_specs(settings: Dict[str, Any]) -> List:
    enabled_names = settings.get("enabled_tool_names")
    allow_write = bool(settings.get("allow_write"))
    allow_design = bool(settings.get("allow_design"))
    allow_schema_write = bool(settings.get("allow_schema_write"))
    result = []
    for spec in ALL_TOOL_SPECS:
        if enabled_names is not None and spec.name not in enabled_names:
            continue
        if spec.risk == "write" and not allow_write:
            continue
        if spec.risk == "design" and not allow_design:
            continue
        if spec.risk == "schema" and not allow_schema_write:
            continue
        result.append(spec)
    return result


def is_write_tool(name: str) -> bool:
    return name in WRITE_TOOLS


def is_design_tool(name: str) -> bool:
    return name in DESIGN_TOOLS


def is_schema_tool(name: str) -> bool:
    return name in SCHEMA_TOOLS
