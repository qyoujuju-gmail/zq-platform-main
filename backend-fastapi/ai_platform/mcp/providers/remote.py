"""外部 MCP ToolProvider。"""
from __future__ import annotations

import hashlib
import logging
import re
from typing import Any, Dict, List, Optional, Set, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.mcp.client.session import call_remote_tool, list_remote_tools
from ai_platform.mcp.protocol import McpCallContext, McpToolError, ToolSpec
from ai_platform.models.mcp import McpServer
from app.db_dialect import parse_json_value

logger = logging.getLogger(__name__)

# 按词段匹配写动词，避免 search_updates / output 等误伤
_WRITE_VERBS = frozenset(
    {
        "delete",
        "remove",
        "drop",
        "write",
        "create",
        "update",
        "insert",
        "patch",
        "put",
    }
)
_UNSAFE_RE = re.compile(r"[^a-zA-Z0-9_]")
_SPLIT_RE = re.compile(r"[^a-zA-Z0-9]+")


def _safe_token(value: str, max_len: int = 32) -> str:
    text = _UNSAFE_RE.sub("_", value or "").strip("_")
    return (text or "x")[:max_len]


def build_llm_tool_name(
    server_code: str, remote_name: str, used: Optional[Set[str]] = None
) -> str:
    """生成 OpenAI / 通义等兼容的 function 名（仅 [a-zA-Z0-9_]，最长 64）。"""
    code = _safe_token(server_code, 16)
    remote_safe = _safe_token(remote_name, 40)
    base = f"mcp_{code}_{remote_safe}"
    if len(base) > 60:
        digest = hashlib.md5(
            f"{server_code}::{remote_name}".encode("utf-8")
        ).hexdigest()[:10]
        base = f"mcp_{code}_{digest}"
    name = base[:64]
    if used is not None:
        n = 2
        while name in used:
            suffix = f"_{n}"
            name = (base[: 64 - len(suffix)]) + suffix
            n += 1
        used.add(name)
    return name


def prefix_tool_name(server_code: str, remote_name: str) -> str:
    """兼容旧调用：生成 LLM 安全工具名（不保证唯一，建议用 build_llm_tool_name）。"""
    return build_llm_tool_name(server_code, remote_name)


def parse_prefixed_name(full_name: str) -> Tuple[str, str]:
    """尽力从 mcp_{code}_{remote} 解析；远程名含特殊字符时可能不精确。

    Agent 路径应优先使用 alias map，本函数仅作回退。
    """
    if not (full_name or "").startswith("mcp_"):
        raise McpToolError("invalid_tool", f"非远端工具名: {full_name}")
    rest = full_name[4:]
    if "_" not in rest:
        raise McpToolError("invalid_tool", f"无效远端工具名: {full_name}")
    code, remote_name = rest.split("_", 1)
    if not code or not remote_name:
        raise McpToolError("invalid_tool", f"无效远端工具名: {full_name}")
    return code, remote_name


def is_remote_llm_tool_name(name: str) -> bool:
    return (name or "").startswith("mcp_")


def infer_risk(remote_name: str) -> str:
    parts = [p for p in _SPLIT_RE.split((remote_name or "").lower()) if p]
    if any(p in _WRITE_VERBS for p in parts):
        return "write"
    return "read"


def _enabled_names(server: McpServer) -> Optional[List[str]]:
    raw = server.enabled_tool_names
    if raw is None:
        return None
    parsed = parse_json_value(raw, None)
    if parsed is None:
        return None
    if not isinstance(parsed, list):
        return []
    return [str(x) for x in parsed]


class RemoteMcpToolProvider:
    """对接 ai_mcp_server 表中的远端 MCP 服务。"""

    async def _load_servers(
        self,
        db: AsyncSession,
        server_ids: Optional[List[str]] = None,
        *,
        codes: Optional[List[str]] = None,
        require_enabled: bool = True,
    ) -> List[McpServer]:
        conditions = [McpServer.is_deleted == False]  # noqa: E712
        if require_enabled:
            conditions.append(McpServer.status == "enabled")
        if server_ids is not None:
            if not server_ids:
                return []
            conditions.append(McpServer.id.in_(list(server_ids)))
        if codes is not None:
            if not codes:
                return []
            conditions.append(McpServer.code.in_(list(codes)))
        result = await db.execute(select(McpServer).where(*conditions))
        return list(result.scalars().all())

    async def list_tools(
        self,
        ctx: McpCallContext,
        server_ids: Optional[List[str]] = None,
        *,
        use_cache: bool = True,
    ) -> Tuple[List[ToolSpec], Dict[str, Tuple[str, str, str]]]:
        """返回 (specs, alias_map)。

        alias_map: llm_tool_name -> (server_code, remote_name, server_id)
        """
        servers = await self._load_servers(ctx.db, server_ids, require_enabled=True)
        specs: List[ToolSpec] = []
        alias_map: Dict[str, Tuple[str, str, str]] = {}
        used: Set[str] = set()
        for server in servers:
            try:
                tools = await list_remote_tools(
                    server, use_cache=use_cache, require_enabled=True
                )
            except McpToolError as exc:
                logger.warning(
                    "列出外部 MCP 工具失败: server=%s code=%s err=%s",
                    server.id,
                    server.code,
                    exc.code,
                )
                continue
            except Exception:  # noqa: BLE001
                logger.warning(
                    "列出外部 MCP 工具异常: server=%s code=%s",
                    server.id,
                    server.code,
                    exc_info=True,
                )
                continue
            enabled = _enabled_names(server)
            for tool in tools:
                remote_name = str(tool.get("name") or "")
                if not remote_name:
                    continue
                if enabled is not None and remote_name not in enabled:
                    continue
                risk = infer_risk(remote_name)
                if risk == "write" and not bool(server.allow_write):
                    continue
                llm_name = build_llm_tool_name(server.code, remote_name, used)
                alias_map[llm_name] = (server.code, remote_name, str(server.id))
                desc = str(tool.get("description") or "")
                specs.append(
                    ToolSpec(
                        name=llm_name,
                        description=(
                            f"[{server.code}/{remote_name}] {desc}".strip()
                            if desc
                            else f"[{server.code}] {remote_name}"
                        ),
                        parameters=tool.get("inputSchema")
                        or {"type": "object", "properties": {}},
                        source="mcp_remote",
                        risk=risk,  # type: ignore[arg-type]
                    )
                )
        return specs, alias_map

    async def call_remote(
        self,
        ctx: McpCallContext,
        server_code: str,
        remote_name: str,
        args: Dict[str, Any],
        *,
        allowed_server_ids: Optional[List[str]] = None,
        server_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        servers: List[McpServer] = []
        if server_id:
            servers = await self._load_servers(
                ctx.db, server_ids=[str(server_id)], require_enabled=True
            )
        if not servers:
            servers = await self._load_servers(
                ctx.db, codes=[server_code], require_enabled=True
            )
        if not servers:
            # code 可能被 sanitize；仅在唯一匹配时回退，避免撞名误调
            all_enabled = await self._load_servers(ctx.db, require_enabled=True)
            matched = [
                s
                for s in all_enabled
                if _safe_token(s.code, 16) == _safe_token(server_code, 16)
            ]
            if len(matched) > 1:
                raise McpToolError(
                    "ambiguous_server",
                    f"外部 MCP 编码冲突: {server_code}",
                )
            servers = matched
        if not servers:
            raise McpToolError(
                "server_not_found", f"外部 MCP 不存在或未启用: {server_code}"
            )
        server = servers[0]
        if allowed_server_ids is not None and str(server.id) not in {
            str(x) for x in allowed_server_ids
        }:
            raise McpToolError("forbidden", "智能体未绑定该外部 MCP 服务")
        enabled = _enabled_names(server)
        if enabled is not None and remote_name not in enabled:
            raise McpToolError("tool_disabled", f"工具未启用: {remote_name}")
        risk = infer_risk(remote_name)
        if risk == "write" and not bool(server.allow_write):
            raise McpToolError("write_disabled", "该外部 MCP 未开启写入")
        result = await call_remote_tool(server, remote_name, args or {})
        if isinstance(result, dict):
            return result
        return {"ok": True, "result": result}

    async def call_tool(
        self,
        name: str,
        args: Dict[str, Any],
        ctx: McpCallContext,
        *,
        alias_map: Optional[Dict[str, Tuple[str, str, str]]] = None,
        allowed_server_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        if alias_map and name in alias_map:
            code, remote_name, sid = alias_map[name]
            return await self.call_remote(
                ctx,
                code,
                remote_name,
                args,
                allowed_server_ids=allowed_server_ids,
                server_id=sid,
            )
        code, remote_name = parse_prefixed_name(name)
        return await self.call_remote(
            ctx,
            code,
            remote_name,
            args,
            allowed_server_ids=allowed_server_ids,
        )

    async def preview_tools(
        self,
        db: AsyncSession,
        server: McpServer,
        *,
        use_cache: bool = True,
    ) -> List[Dict[str, Any]]:
        # 管理端预览：返回全部远端工具（不受白名单过滤），便于配置 enabled_tool_names
        tools = await list_remote_tools(
            server,
            use_cache=use_cache,
            require_enabled=False,
            apply_whitelist=False,
        )
        enabled = _enabled_names(server)
        items = []
        used: Set[str] = set()
        for tool in tools[:100]:
            remote_name = str(tool.get("name") or "")
            if not remote_name:
                continue
            items.append(
                {
                    "name": remote_name,
                    "full_name": build_llm_tool_name(
                        server.code, remote_name, used
                    ),
                    "description": str(tool.get("description") or ""),
                    "risk": infer_risk(remote_name),
                    "enabled": enabled is None or remote_name in enabled,
                    "parameters": tool.get("inputSchema")
                    or {"type": "object", "properties": {}},
                }
            )
        return items
