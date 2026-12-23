"""为智能体组装与执行 MCP / 平台工具。"""
from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.mcp.agent_tools import (
    call_platform_tool_for_agent,
    list_platform_specs_for_agent,
    normalize_tool_config,
)
from ai_platform.mcp.audit import write_log
from ai_platform.mcp.catalog import get_spec
from ai_platform.mcp.context import build_call_context
from ai_platform.mcp.protocol import McpCallContext, McpToolError, ToolSpec
from ai_platform.mcp.providers.remote import (
    RemoteMcpToolProvider,
    is_remote_llm_tool_name,
)
from ai_platform.models.agent import Agent
from app.db_dialect import parse_json_value
from utils.redis import CacheManager

logger = logging.getLogger(__name__)

_remote = RemoteMcpToolProvider()
_rate_cache = CacheManager(prefix="mcp:agent:rl:")
DEFAULT_AGENT_RATE_LIMIT = 60


class AgentToolService:
    def __init__(self, db: AsyncSession):
        self.db = db
        # llm_tool_name -> (server_code, remote_name, server_id)
        self._remote_alias_map: Dict[str, Tuple[str, str, str]] = {}

    @staticmethod
    def _mcp_server_ids(agent: Agent) -> List[str]:
        raw = getattr(agent, "mcp_server_ids", None)
        parsed = parse_json_value(raw, []) or []
        if not isinstance(parsed, list):
            return []
        return [str(x) for x in parsed if str(x).strip()]

    @staticmethod
    def _tool_config(agent: Agent) -> Dict[str, Any]:
        return normalize_tool_config(getattr(agent, "tool_config", None))

    async def build_tool_specs(
        self,
        agent: Agent,
        ctx: Optional[McpCallContext] = None,
    ) -> List[ToolSpec]:
        if ctx is None:
            try:
                ctx = build_call_context(self.db)
            except PermissionError as exc:
                raise McpToolError("unauthorized", str(exc)) from exc

        specs: List[ToolSpec] = []
        self._remote_alias_map = {}
        server_ids = self._mcp_server_ids(agent)
        if server_ids:
            remote_specs, alias_map = await _remote.list_tools(
                ctx, server_ids=server_ids
            )
            self._remote_alias_map = alias_map
            specs.extend(remote_specs)

        platform_specs = list_platform_specs_for_agent(self._tool_config(agent))
        specs.extend(platform_specs)

        # 去重（同名保留第一个）
        seen = set()
        unique: List[ToolSpec] = []
        for spec in specs:
            if spec.name in seen:
                continue
            seen.add(spec.name)
            unique.append(spec)
        return unique

    @staticmethod
    def to_llm_tools(specs: List[ToolSpec]) -> List[Dict[str, Any]]:
        return [
            {
                "name": s.name,
                "description": s.description or s.name,
                "parameters": s.parameters
                or {"type": "object", "properties": {}},
            }
            for s in specs
        ]

    async def _enforce_rate_limit(self, user_id: str) -> None:
        try:
            count = await _rate_cache.incr(user_id)
            ttl = await _rate_cache.ttl(user_id)
            if ttl is None or ttl <= 0:
                await _rate_cache.expire(user_id, 60)
            if count > DEFAULT_AGENT_RATE_LIMIT:
                raise McpToolError(
                    "rate_limited",
                    f"每分钟最多调用 {DEFAULT_AGENT_RATE_LIMIT} 次工具",
                )
        except McpToolError:
            raise
        except Exception:  # noqa: BLE001
            logger.warning("Agent MCP 限流检查失败，已跳过", exc_info=True)

    async def execute(
        self,
        full_name: str,
        args: Optional[Dict[str, Any]],
        agent: Agent,
        ctx: Optional[McpCallContext] = None,
    ) -> Dict[str, Any]:
        args = args or {}
        started = time.perf_counter()
        ok = False
        error_code = ""
        risk = "read"
        source = "agent"
        server_code = ""
        user_id = ""

        if ctx is None:
            try:
                ctx = build_call_context(self.db)
            except PermissionError as exc:
                raise McpToolError("unauthorized", str(exc)) from exc
        user_id = ctx.user_id

        try:
            await self._enforce_rate_limit(user_id)
            allowed_ids = self._mcp_server_ids(agent)

            if is_remote_llm_tool_name(full_name):
                if full_name not in self._remote_alias_map:
                    # 别名表丢失时重建（例如服务被热重载）
                    await self.build_tool_specs(agent, ctx)
                if full_name not in self._remote_alias_map:
                    raise McpToolError("unknown_tool", f"未知远端工具: {full_name}")
                code, remote_name, server_id = self._remote_alias_map[full_name]
                server_code = code
                from ai_platform.mcp.providers.remote import infer_risk

                risk = infer_risk(remote_name)
                if server_id not in allowed_ids:
                    raise McpToolError("forbidden", "智能体未绑定该外部 MCP 服务")
                result = await _remote.call_remote(
                    ctx,
                    code,
                    remote_name,
                    args,
                    allowed_server_ids=allowed_ids,
                    server_id=server_id,
                )
            else:
                spec = get_spec(full_name)
                risk = spec.risk if spec else "read"
                result = await call_platform_tool_for_agent(
                    full_name, args, ctx, self._tool_config(agent)
                )
            if isinstance(result, dict) and result.get("ok") is False:
                ok = False
                error_code = str(
                    result.get("error") or result.get("message") or "tool_failed"
                )[:100]
            else:
                ok = True
            return result if isinstance(result, dict) else {"ok": True, "result": result}
        except McpToolError as exc:
            error_code = exc.code
            raise
        except Exception as exc:  # noqa: BLE001
            logger.exception("Agent 工具调用失败: %s", full_name)
            error_code = "internal_error"
            raise McpToolError("internal_error", str(exc) or "内部错误") from exc
        finally:
            latency_ms = int((time.perf_counter() - started) * 1000)
            await write_log(
                user_id=user_id,
                tool_name=full_name,
                risk=risk,
                ok=ok,
                latency_ms=latency_ms,
                error_code=error_code,
                args=args,
                source=source,
                server_code=server_code,
                agent_id=str(getattr(agent, "id", "") or "") or None,
            )
