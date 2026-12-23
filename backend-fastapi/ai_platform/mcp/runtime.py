"""MCP 工具调度：鉴权上下文、限流、审计。"""
from __future__ import annotations

import json
import logging
import time
from typing import Any, Dict, List, Optional

from ai_platform.mcp.audit import write_log
from ai_platform.mcp.catalog import get_spec
from ai_platform.mcp.context import build_call_context
from ai_platform.mcp.protocol import McpToolError, ToolSpec
from ai_platform.mcp.providers.platform import PlatformToolProvider
from ai_platform.mcp.settings_service import get_settings
from app.database import AsyncSessionLocal
from utils.redis import CacheManager

logger = logging.getLogger(__name__)

_provider = PlatformToolProvider()
_rate_cache = CacheManager(prefix="mcp:rl:")


async def _enforce_rate_limit(user_id: str, limit: int) -> None:
    try:
        count = await _rate_cache.incr(user_id)
        ttl = await _rate_cache.ttl(user_id)
        if ttl is None or ttl <= 0:
            await _rate_cache.expire(user_id, 60)
        if count > max(1, int(limit)):
            raise McpToolError("rate_limited", f"每分钟最多调用 {limit} 次")
    except McpToolError:
        raise
    except Exception:  # noqa: BLE001
        logger.warning("MCP 限流检查失败，已跳过", exc_info=True)


async def list_platform_tools() -> List[ToolSpec]:
    async with AsyncSessionLocal() as db:
        try:
            ctx = build_call_context(db)
        except PermissionError as exc:
            raise McpToolError("unauthorized", str(exc)) from exc
        return await _provider.list_tools(ctx)


async def call_platform_tool(name: str, args: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    args = args or {}
    spec = get_spec(name)
    risk = spec.risk if spec else "read"
    started = time.perf_counter()
    user_id = ""
    ok = False
    error_code = ""
    async with AsyncSessionLocal() as db:
        try:
            ctx = build_call_context(db)
            user_id = ctx.user_id
            settings = await get_settings(db)
            await _enforce_rate_limit(user_id, int(settings.get("rate_limit_per_minute") or 60))
            result = await _provider.call_tool(name, args, ctx)
            ok = True
            return result
        except PermissionError as exc:
            error_code = "unauthorized"
            raise McpToolError("unauthorized", str(exc)) from exc
        except McpToolError as exc:
            error_code = exc.code
            raise
        except Exception as exc:  # noqa: BLE001
            logger.exception("MCP 工具调用失败: %s", name)
            error_code = "internal_error"
            raise McpToolError("internal_error", str(exc) or "内部错误") from exc
        finally:
            latency_ms = int((time.perf_counter() - started) * 1000)
            await write_log(
                user_id=user_id,
                tool_name=name,
                risk=risk,
                ok=ok,
                latency_ms=latency_ms,
                error_code=error_code,
                args=args,
                source="platform",
            )


def dumps_result(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, default=str)
