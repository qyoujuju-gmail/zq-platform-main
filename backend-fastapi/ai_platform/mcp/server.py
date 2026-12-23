"""官方 MCP SDK Streamable HTTP 挂载；SDK 不可用时走 JSON-RPC 回退。"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Dict, Optional
from urllib.parse import unquote

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.responses import Response as StarletteResponse

from ai_platform.mcp.protocol import McpToolError
from ai_platform.mcp.runtime import call_platform_tool, dumps_result, list_platform_tools
from utils.context import set_current_user_context

logger = logging.getLogger(__name__)

SERVER_NAME = "zq-platform"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2024-11-05"
MCP_PATH_PREFIX = "/api/ai/mcp"
SUPPORTED_PROTOCOL_VERSIONS = {
    "2024-11-05",
    "2025-03-26",
    "2025-06-18",
}

_session_manager = None
_sdk_ready = False


def _tool_to_mcp(spec) -> Dict[str, Any]:
    return {
        "name": spec.name,
        "description": spec.description,
        "inputSchema": spec.parameters or {"type": "object", "properties": {}},
    }


async def _jsonrpc_result(method: str, params: Optional[Dict[str, Any]], req_id: Any) -> Dict[str, Any]:
    params = params or {}
    if method == "initialize":
        client_version = str(params.get("protocolVersion") or PROTOCOL_VERSION)
        if client_version not in SUPPORTED_PROTOCOL_VERSIONS:
            client_version = PROTOCOL_VERSION
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": client_version,
                "capabilities": {
                    "tools": {"listChanged": False},
                    "resources": {"subscribe": False, "listChanged": False},
                    "prompts": {"listChanged": False},
                },
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }
    if method == "notifications/initialized":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "logging/setLevel":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "prompts/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"prompts": []}}
    if method == "tools/list":
        tools = await list_platform_tools()
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"tools": [_tool_to_mcp(t) for t in tools]},
        }
    if method == "tools/call":
        name = str(params.get("name") or "")
        arguments = params.get("arguments")
        try:
            if arguments is None:
                arguments = {}
            if not isinstance(arguments, dict):
                raise McpToolError("invalid_args", "arguments 必须是对象")
            data = await call_platform_tool(name, arguments)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": dumps_result(data)}],
                    "isError": False,
                },
            }
        except McpToolError as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": dumps_result(
                                {"ok": False, "error": exc.code, "message": exc.message}
                            ),
                        }
                    ],
                    "isError": True,
                },
            }
    if method == "resources/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "resources": [
                    {
                        "uri": "zq://apps",
                        "name": "Applications",
                        "mimeType": "application/json",
                    }
                ]
            },
        }
    if method == "resources/templates/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "resourceTemplates": [
                    {
                        "uriTemplate": "zq://forms/{code}/meta",
                        "name": "Form metadata",
                        "mimeType": "application/json",
                    }
                ]
            },
        }
    if method == "resources/read":
        uri = str(params.get("uri") or "")
        text = await _read_resource(uri)
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "contents": [
                    {"uri": uri, "mimeType": "application/json", "text": text}
                ]
            },
        }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


async def _read_resource(uri: str) -> str:
    raw = unquote(uri or "")
    if raw.rstrip("/") in {"zq://apps", "zq:apps"}:
        data = await call_platform_tool("zq_list_applications", {"page_size": 50})
        return dumps_result(data)
    prefix = "zq://forms/"
    suffix = "/meta"
    if raw.startswith(prefix) and raw.endswith(suffix):
        code = raw[len(prefix) : -len(suffix)]
        data = await call_platform_tool("zq_get_form_meta", {"form_code": code})
        return dumps_result(data)
    raise McpToolError("not_found", f"未知资源: {uri}")


def _init_sdk() -> None:
    global _session_manager, _sdk_ready
    try:
        import mcp.types as types
        from mcp.server.lowlevel import Server
        from mcp.server.streamable_http_manager import StreamableHTTPSessionManager

        mcp_server = Server(SERVER_NAME)

        @mcp_server.list_tools()
        async def handle_list_tools() -> list:
            tools = await list_platform_tools()
            return [
                types.Tool(
                    name=spec.name,
                    description=spec.description,
                    inputSchema=spec.parameters
                    or {"type": "object", "properties": {}},
                )
                for spec in tools
            ]

        @mcp_server.call_tool()
        async def handle_call_tool(name: str, arguments: dict):
            if arguments is not None and not isinstance(arguments, dict):
                raise RuntimeError(
                    dumps_result(
                        {
                            "ok": False,
                            "error": "invalid_args",
                            "message": "arguments 必须是对象",
                        }
                    )
                )
            try:
                data = await call_platform_tool(name, arguments or {})
                return [
                    types.TextContent(type="text", text=dumps_result(data))
                ]
            except McpToolError as exc:
                raise RuntimeError(
                    dumps_result(
                        {"ok": False, "error": exc.code, "message": exc.message}
                    )
                ) from exc

        try:
            @mcp_server.list_resources()
            async def handle_list_resources() -> list:
                return [
                    types.Resource(
                        uri="zq://apps",
                        name="Applications",
                        mimeType="application/json",
                        description="当前用户可见的应用列表",
                    )
                ]

            @mcp_server.read_resource()
            async def handle_read_resource(uri):
                # low-level Server 约定返回 str/bytes，由 SDK 包装成 ResourceContents。
                return await _read_resource(str(uri))

            list_templates = getattr(mcp_server, "list_resource_templates", None)
            if callable(list_templates):
                @list_templates()
                async def handle_list_resource_templates() -> list:
                    return [
                        types.ResourceTemplate(
                            uriTemplate="zq://forms/{code}/meta",
                            name="Form metadata",
                            mimeType="application/json",
                            description="已发布表单的字段与权限元数据",
                        )
                    ]
        except Exception:  # noqa: BLE001
            logger.warning("MCP Resources 注册失败，仅暴露 Tools", exc_info=True)

        _session_manager = StreamableHTTPSessionManager(
            app=mcp_server,
            event_store=None,
            json_response=True,
            stateless=True,
        )
        _sdk_ready = True
        logger.info("已加载官方 MCP SDK Streamable HTTP")
    except Exception as exc:  # noqa: BLE001
        _session_manager = None
        _sdk_ready = False
        logger.warning("官方 MCP SDK 不可用，将使用 JSON-RPC 回退: %s", exc)


_init_sdk()


def _bind_user_from_scope(scope) -> None:
    """SDK 可能在新任务里跑 handler，从 request.state 重新写入 contextvar。"""
    state = scope.get("state")
    if state is None:
        return

    def _get(key, default=None):
        if isinstance(state, dict):
            return state.get(key, default)
        return getattr(state, key, default)

    user_id = _get("user_id")
    if not user_id:
        return
    set_current_user_context(
        user_id=user_id,
        role_id=_get("role_id"),
        role_ids=list(_get("role_ids") or []),
        dept_id=_get("dept_id"),
        is_superuser=bool(_get("is_superuser")),
        username=_get("username") or "",
    )


class _McpASGIApp:
    """Starlette 将类实例视为 ASGI 应用，避免 FastAPI 视图包装。"""

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await send({"type": "http.response.start", "status": 404, "headers": []})
            await send({"type": "http.response.body", "body": b""})
            return
        path = scope.get("path") or "/"
        if not path.startswith("/"):
            path = "/" + path
        if path != scope.get("path"):
            scope = dict(scope)
            scope["path"] = path
        _bind_user_from_scope(scope)
        if _session_manager is not None:
            await _session_manager.handle_request(scope, receive, send)
            return
        request = Request(scope, receive)
        response = await _fallback_http(request)
        await response(scope, receive, send)


async def _fallback_http(request: Request) -> Response:
    if request.method == "DELETE":
        return StarletteResponse(status_code=204)
    if request.method != "POST":
        return JSONResponse(
            {
                "jsonrpc": "2.0",
                "error": {
                    "code": -32600,
                    "message": "请使用 POST JSON-RPC（Streamable HTTP）访问 MCP 端点",
                },
            },
            status_code=405,
        )
    try:
        payload = await request.json()
    except Exception:  # noqa: BLE001
        return JSONResponse(
            {
                "jsonrpc": "2.0",
                "error": {"code": -32700, "message": "Parse error"},
            },
            status_code=400,
        )
    if isinstance(payload, list):
        results = []
        for item in payload:
            if not isinstance(item, dict):
                continue
            results.append(await _handle_one(item))
        body = [item for item in results if item]
        return JSONResponse(body)
    if not isinstance(payload, dict):
        return JSONResponse(
            {
                "jsonrpc": "2.0",
                "error": {"code": -32600, "message": "Invalid Request"},
            },
            status_code=400,
        )
    result = await _handle_one(payload)
    if result is None:
        return StarletteResponse(status_code=202)
    return JSONResponse(result)


async def _handle_one(payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    method = str(payload.get("method") or "")
    req_id = payload.get("id")
    params = payload.get("params") if isinstance(payload.get("params"), dict) else {}
    if not method:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32600, "message": "Invalid Request"},
        }
    try:
        result = await _jsonrpc_result(method, params, req_id)
    except McpToolError as exc:
        if req_id is None:
            return None
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32000, "message": exc.message, "data": {"code": exc.code}},
        }
    except Exception as exc:  # noqa: BLE001
        logger.exception("MCP JSON-RPC 处理失败")
        if req_id is None:
            return None
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32603, "message": str(exc)},
        }
    if req_id is None:
        return None
    return result


@asynccontextmanager
async def mcp_lifespan() -> AsyncIterator[None]:
    if _session_manager is None:
        yield
        return
    async with _session_manager.run():
        yield


class _ASGIRouteResponse(StarletteResponse):
    """将裸 ASGI 应用桥接为 Starlette Response。

    不能用 app.mount：BaseHTTPMiddleware（鉴权/日志）会导致 Mount 路由 404。
    """

    def __init__(self, asgi_app, scope, receive):
        super().__init__(content=b"")
        self._asgi_app = asgi_app
        self._scope = scope
        self._receive = receive

    async def __call__(self, scope, receive, send):
        await self._asgi_app(self._scope, self._receive, send)


def mount_mcp_app(app: FastAPI) -> None:
    """注册 MCP 协议端点（APIRoute，兼容 BaseHTTPMiddleware）。"""
    asgi_app = _McpASGIApp()

    async def handle(request: Request):
        scope = dict(request.scope)
        path = scope.get("path") or ""
        if path == MCP_PATH_PREFIX:
            rest = "/"
        elif path.startswith(MCP_PATH_PREFIX + "/"):
            rest = path[len(MCP_PATH_PREFIX) :] or "/"
        else:
            rest = "/"
        if not rest.startswith("/"):
            rest = "/" + rest
        scope["path"] = rest
        scope["root_path"] = (scope.get("root_path") or "") + MCP_PATH_PREFIX
        return _ASGIRouteResponse(asgi_app, scope, request.receive)

    # 精确路径 + 子路径；不会匹配 /api/ai/mcp-admin（中间无斜杠）
    for route_path in (MCP_PATH_PREFIX, f"{MCP_PATH_PREFIX}/{{path:path}}"):
        app.add_api_route(
            route_path,
            handle,
            methods=["GET", "POST", "DELETE", "OPTIONS"],
            include_in_schema=False,
        )
    mode = "official SDK" if _sdk_ready else "JSON-RPC fallback"
    logger.info("MCP 协议端点已注册 %s (%s)", MCP_PATH_PREFIX, mode)
