"""外部 MCP Streamable HTTP 会话：list_tools / call_tool / test。"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional, Tuple

from ai_platform.mcp.client.cache import (
    get_cached_tools,
    invalidate_tools_cache,
    set_cached_tools,
)
from ai_platform.mcp.client.connection import (
    CALL_TIMEOUT_SEC,
    CONNECT_TIMEOUT_SEC,
    RemoteConnection,
    build_connection,
)
from app.config import settings
from ai_platform.mcp.protocol import McpToolError

logger = logging.getLogger(__name__)

PROTOCOL_VERSION = "2024-11-05"
MAX_JSON_CHARS = 16000


def _tool_to_dict(tool: Any) -> Dict[str, Any]:
    if isinstance(tool, dict):
        name = str(tool.get("name") or "")
        description = str(tool.get("description") or "")
        schema = tool.get("inputSchema") or tool.get("input_schema") or {}
    else:
        name = str(getattr(tool, "name", "") or "")
        description = str(getattr(tool, "description", "") or "")
        schema = (
            getattr(tool, "inputSchema", None)
            or getattr(tool, "input_schema", None)
            or {}
        )
    if not isinstance(schema, dict):
        schema = {"type": "object", "properties": {}}
    return {
        "name": name,
        "description": description,
        "inputSchema": schema,
    }


def _truncate_result(value: Any) -> Any:
    text = json.dumps(value, ensure_ascii=False, default=str)
    if len(text) <= MAX_JSON_CHARS:
        return value
    if isinstance(value, dict):
        return {
            **{k: v for k, v in value.items() if k != "content"},
            "truncated": True,
            "preview": text[:MAX_JSON_CHARS],
        }
    return {"truncated": True, "preview": text[:MAX_JSON_CHARS]}


def _content_to_payload(result: Any) -> Dict[str, Any]:
    """将 MCP tools/call 结果统一为 {ok, result/text, error?}。"""
    if isinstance(result, dict):
        # JSON-RPC 返回的是 dict，需与 SDK 对象路径同样处理 isError/content
        content = result.get("content")
        is_error = bool(result.get("isError") or result.get("is_error"))
        structured = result.get("structuredContent") or result.get(
            "structured_content"
        )
        # 已是我们自己的 payload
        if "ok" in result and content is None and "isError" not in result:
            payload = dict(result)
            if is_error:
                payload["ok"] = False
                payload.setdefault("error", "remote_tool_error")
            return _truncate_result(payload)

        payload: Dict[str, Any] = {"ok": not is_error}
        texts: List[str] = []
        if isinstance(content, list):
            for block in content:
                if isinstance(block, dict) and block.get("type") == "text":
                    texts.append(str(block.get("text") or ""))
                elif not isinstance(block, dict):
                    text = getattr(block, "text", None)
                    if text is not None:
                        texts.append(str(text))
        if structured is not None:
            payload["structured"] = structured
        if texts:
            joined = "\n".join(texts)
            try:
                parsed = json.loads(joined)
                payload["result"] = parsed
            except (TypeError, json.JSONDecodeError):
                payload["text"] = joined
        elif "result" in result:
            payload["result"] = result.get("result")
        if is_error:
            payload["error"] = str(result.get("error") or "remote_tool_error")
        # 保留其它非协议字段摘要
        for key in ("meta", "message"):
            if key in result and key not in payload:
                payload[key] = result[key]
        return _truncate_result(payload)

    payload = {"ok": True}
    content = getattr(result, "content", None)
    is_error = bool(getattr(result, "isError", None) or getattr(result, "is_error", None))
    structured = getattr(result, "structuredContent", None) or getattr(
        result, "structured_content", None
    )
    texts = []
    if content:
        for block in content:
            if isinstance(block, dict):
                if block.get("type") == "text":
                    texts.append(str(block.get("text") or ""))
            else:
                text = getattr(block, "text", None)
                if text is not None:
                    texts.append(str(text))
    if structured is not None:
        payload["structured"] = structured
    if texts:
        joined = "\n".join(texts)
        try:
            parsed = json.loads(joined)
            payload["result"] = parsed
        except (TypeError, json.JSONDecodeError):
            payload["text"] = joined
    if is_error:
        payload["ok"] = False
        payload["error"] = "remote_tool_error"
    return _truncate_result(payload)


async def _sdk_session_ops(
    conn: RemoteConnection,
    *,
    op: str,
    tool_name: str = "",
    arguments: Optional[Dict[str, Any]] = None,
) -> Tuple[Any, Optional[str]]:
    """使用官方 MCP SDK；返回 (result, protocol_version)。"""
    try:
        from mcp import ClientSession
        from mcp.client.streamable_http import streamablehttp_client
    except Exception as exc:  # noqa: BLE001
        raise McpToolError("sdk_unavailable", f"MCP SDK 不可用: {exc}") from exc

    try:
        # 不同 SDK 版本对 timeout 参数支持不一，优先带超时，失败再降级
        headers = conn.headers or None
        try:
            cm = streamablehttp_client(
                conn.endpoint_url,
                headers=headers,
                timeout=CALL_TIMEOUT_SEC,
                sse_read_timeout=CALL_TIMEOUT_SEC,
            )
        except TypeError:
            try:
                cm = streamablehttp_client(
                    conn.endpoint_url,
                    headers=headers,
                )
            except TypeError:
                if headers:
                    # 需要鉴权头却无法传入时，不要无凭证盲连
                    raise McpToolError(
                        "sdk_incompatible",
                        "当前 MCP SDK 不支持自定义 headers，无法携带鉴权信息",
                    )
                cm = streamablehttp_client(conn.endpoint_url)

        async with cm as streams:
            # SDK 版本差异：可能返回 2 或 3 元组
            if isinstance(streams, tuple) and len(streams) >= 2:
                read_stream, write_stream = streams[0], streams[1]
            else:
                raise McpToolError("connection_failed", "无法建立 Streamable HTTP 流")

            async with ClientSession(read_stream, write_stream) as session:
                init_result = await asyncio.wait_for(
                    session.initialize(), timeout=CONNECT_TIMEOUT_SEC
                )
                protocol = (
                    getattr(init_result, "protocolVersion", None)
                    or getattr(init_result, "protocol_version", None)
                    or PROTOCOL_VERSION
                )
                if op == "list":
                    tools_result = await asyncio.wait_for(
                        session.list_tools(), timeout=CALL_TIMEOUT_SEC
                    )
                    tools = [
                        _tool_to_dict(t)
                        for t in (getattr(tools_result, "tools", None) or [])
                    ]
                    return tools, str(protocol)
                if op == "call":
                    call_result = await asyncio.wait_for(
                        session.call_tool(tool_name, arguments=arguments or {}),
                        timeout=CALL_TIMEOUT_SEC,
                    )
                    return _content_to_payload(call_result), str(protocol)
                if op == "test":
                    tools_result = await asyncio.wait_for(
                        session.list_tools(), timeout=CALL_TIMEOUT_SEC
                    )
                    tools = [
                        _tool_to_dict(t)
                        for t in (getattr(tools_result, "tools", None) or [])
                    ]
                    return tools, str(protocol)
                raise McpToolError("internal_error", f"未知操作: {op}")
    except McpToolError:
        raise
    except asyncio.TimeoutError as exc:
        raise McpToolError("timeout", "连接或调用外部 MCP 超时") from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception("外部 MCP SDK 调用失败: %s", conn.code)
        raise McpToolError("connection_failed", str(exc) or "连接外部 MCP 失败") from exc


async def _jsonrpc_ops(
    conn: RemoteConnection,
    *,
    op: str,
    tool_name: str = "",
    arguments: Optional[Dict[str, Any]] = None,
) -> Tuple[Any, Optional[str]]:
    """SDK 不可用时的 JSON-RPC HTTP 回退。"""
    try:
        import httpx
    except Exception as exc:  # noqa: BLE001
        raise McpToolError("sdk_unavailable", f"httpx 不可用: {exc}") from exc

    session_headers: Dict[str, str] = {}

    def _parse_jsonrpc_body(text: str) -> Any:
        text = (text or "").strip()
        if not text:
            return None
        # 兼容 SSE：取最后一条 data: JSON
        if text.startswith("event:") or "\ndata:" in f"\n{text}":
            data_lines = []
            for line in text.splitlines():
                if line.startswith("data:"):
                    data_lines.append(line[5:].strip())
            if data_lines:
                text = data_lines[-1]
        data = json.loads(text)
        if isinstance(data, list):
            data = next(
                (x for x in data if isinstance(x, dict) and "result" in x),
                data[0] if data else {},
            )
        return data

    async def _post(method: str, params: Optional[Dict[str, Any]], req_id: Optional[int]):
        payload: Dict[str, Any] = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params or {},
        }
        if req_id is not None:
            payload["id"] = req_id
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            **(conn.headers or {}),
            **session_headers,
        }
        async with httpx.AsyncClient(timeout=CALL_TIMEOUT_SEC) as client:
            resp = await client.post(conn.endpoint_url, json=payload, headers=headers)
            # Streamable HTTP 会话头
            sid = (
                resp.headers.get("mcp-session-id")
                or resp.headers.get("Mcp-Session-Id")
            )
            if sid:
                session_headers["Mcp-Session-Id"] = sid
            # 通知类方法可不返回 body
            if req_id is None:
                return None
            if resp.status_code >= 400:
                raise McpToolError(
                    "connection_failed",
                    f"HTTP {resp.status_code}: {(resp.text or '')[:200]}",
                )
            if not (resp.content or b"").strip():
                return None
            try:
                data = _parse_jsonrpc_body(resp.text)
            except Exception as exc:  # noqa: BLE001
                raise McpToolError(
                    "connection_failed", f"无效的 JSON-RPC 响应: {exc}"
                ) from exc
            if data is None:
                return None
            if not isinstance(data, dict):
                raise McpToolError("connection_failed", "无效的 JSON-RPC 响应")
            if "error" in data and data["error"]:
                err = data["error"]
                msg = err.get("message") if isinstance(err, dict) else str(err)
                raise McpToolError("remote_error", msg or "远端错误")
            return data.get("result")

    try:
        init = await _post(
            "initialize",
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "zq-platform", "version": settings.APP_VERSION},
            },
            1,
        )
        protocol = None
        if isinstance(init, dict):
            protocol = str(init.get("protocolVersion") or PROTOCOL_VERSION)
        # initialized 是 notification，不带 id
        try:
            await _post("notifications/initialized", {}, None)
        except Exception:  # noqa: BLE001
            pass

        if op in ("list", "test"):
            result = await _post("tools/list", {}, 3)
            tools = [
                _tool_to_dict(t)
                for t in ((result or {}).get("tools") if isinstance(result, dict) else [])
            ]
            return tools, protocol
        if op == "call":
            result = await _post(
                "tools/call",
                {"name": tool_name, "arguments": arguments or {}},
                3,
            )
            return _content_to_payload(result or {}), protocol
        raise McpToolError("internal_error", f"未知操作: {op}")
    except McpToolError:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.exception("外部 MCP JSON-RPC 调用失败: %s", conn.code)
        raise McpToolError("connection_failed", str(exc) or "连接外部 MCP 失败") from exc


async def _run_ops(
    conn: RemoteConnection,
    *,
    op: str,
    tool_name: str = "",
    arguments: Optional[Dict[str, Any]] = None,
) -> Tuple[Any, Optional[str]]:
    try:
        return await _sdk_session_ops(
            conn, op=op, tool_name=tool_name, arguments=arguments
        )
    except McpToolError as exc:
        # call 仅在 SDK 完全不可用时回退，避免连接中途失败导致写工具被执行两次
        fallback_codes = {"sdk_unavailable", "sdk_incompatible"}
        if op in ("list", "test"):
            fallback_codes |= {"connection_failed", "timeout"}
        if exc.code not in fallback_codes:
            raise
        logger.warning(
            "外部 MCP SDK 路径失败(%s)，尝试 JSON-RPC 回退: %s op=%s",
            exc.code,
            conn.code,
            op,
        )
        return await _jsonrpc_ops(
            conn, op=op, tool_name=tool_name, arguments=arguments
        )


def _filter_enabled(
    tools: List[Dict[str, Any]], enabled_names: Optional[list]
) -> List[Dict[str, Any]]:
    if enabled_names is None:
        return tools
    allowed = {str(n) for n in enabled_names}
    return [t for t in tools if t.get("name") in allowed]


async def list_remote_tools(
    server,
    *,
    use_cache: bool = True,
    require_enabled: bool = True,
    apply_whitelist: bool = True,
) -> List[Dict[str, Any]]:
    conn = build_connection(server, require_enabled=require_enabled)
    if use_cache and conn.server_id:
        cached = await get_cached_tools(conn.server_id)
        if cached is not None:
            if apply_whitelist:
                return _filter_enabled(cached, conn.enabled_tool_names)
            return cached

    tools, _protocol = await _run_ops(conn, op="list")
    if conn.server_id:
        await set_cached_tools(conn.server_id, tools)
    if apply_whitelist:
        return _filter_enabled(tools, conn.enabled_tool_names)
    return tools


async def call_remote_tool(
    server,
    tool_name: str,
    arguments: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    conn = build_connection(server, require_enabled=True)
    if conn.enabled_tool_names is not None and tool_name not in {
        str(n) for n in conn.enabled_tool_names
    }:
        raise McpToolError("tool_disabled", f"工具未启用: {tool_name}")
    result, _protocol = await _run_ops(
        conn, op="call", tool_name=tool_name, arguments=arguments or {}
    )
    if isinstance(result, dict):
        return result
    return {"ok": True, "result": result}


async def test_remote_connection(server) -> Dict[str, Any]:
    """测试连接并强制刷新工具缓存。"""
    conn = build_connection(server, require_enabled=False)
    if conn.server_id:
        await invalidate_tools_cache(conn.server_id)
    tools, protocol = await _run_ops(conn, op="test")
    if conn.server_id:
        await set_cached_tools(conn.server_id, tools)
    filtered = _filter_enabled(tools, conn.enabled_tool_names)
    preview = [
        {
            "name": t.get("name") or "",
            "description": (t.get("description") or "")[:200],
        }
        for t in filtered[:50]
    ]
    return {
        "ok": True,
        "protocol_version": protocol or PROTOCOL_VERSION,
        "tool_count": len(filtered),
        "tools_preview": preview,
    }
