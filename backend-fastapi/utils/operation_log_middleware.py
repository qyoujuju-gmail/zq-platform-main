#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
操作日志中间件 - 自动采集已认证 API 请求
"""
import asyncio
import json
import logging
import re
import time
from typing import Any, Callable, Dict, Optional, Set

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from core.operation_log.config_service import OperationLogConfigService
from utils.client_info import get_client_info

logger = logging.getLogger(__name__)

SENSITIVE_KEYS = {
    "password",
    "old_password",
    "new_password",
    "token",
    "secret",
    "access_token",
    "refresh_token",
    "captcha",
    "api_key",
    "api_secret",
}

EXCLUDE_EXACT_PATHS: Set[str] = {
    "/",
    "/health",
    "/docs",
    "/redoc",
    "/openapi.json",
}

EXCLUDE_PATH_PATTERNS = [
    re.compile(r"^/docs.*"),
    re.compile(r"^/redoc.*"),
    re.compile(r"^/ws/.*"),
    re.compile(r"^/api/core/operation-log(/.*)?$"),
    re.compile(r"^/api/core/login-log(/.*)?$"),
    re.compile(r"^/api/core/server_monitor(/.*)?$"),
    re.compile(r"^/api/core/redis_monitor(/.*)?$"),
    re.compile(r"^/api/core/database_monitor(/.*)?$"),
]

HIGH_FREQUENCY_PATH_PATTERNS = [
    re.compile(r"^/api/core/chat(/.*)?$"),
    re.compile(r"^/api/core/userinfo$"),
    re.compile(r"^/api/core/dict/type/.*/data$"),
    re.compile(r"^/api/core/ui_config/preferences$"),
]

MODULE_PREFIX_MAP = {
    "/api/core": "core",
    "/api/online_dev": "online_dev",
    "/api/ai": "ai",
    "/api/smart-table": "smart-table",
    "/api/zq_demo": "zq_demo",
    "/api/scheduler": "scheduler",
}


def _should_exclude(path: str, method: str, runtime_config) -> bool:
    if path in EXCLUDE_EXACT_PATHS:
        return True
    if any(pattern.match(path) for pattern in EXCLUDE_PATH_PATTERNS):
        return True
    if runtime_config.exclude_high_frequency and any(
        pattern.match(path) for pattern in HIGH_FREQUENCY_PATH_PATTERNS
    ):
        return True
    if method == "GET" and not runtime_config.record_get_requests:
        return True
    return False


def _parse_module(path: str) -> str:
    for prefix, module in MODULE_PREFIX_MAP.items():
        if path.startswith(prefix):
            return module
    parts = path.strip("/").split("/")
    if len(parts) >= 2 and parts[0] == "api":
        return parts[1]
    return "other"


def _parse_business_type(method: str, path: str) -> str:
    path_lower = path.lower()
    if method == "GET":
        if any(key in path_lower for key in ("export", "download")):
            return "export"
        return "query"
    if method == "POST":
        if any(key in path_lower for key in ("import", "upload")):
            return "import"
        return "create"
    if method in ("PUT", "PATCH"):
        return "update"
    if method == "DELETE":
        return "delete"
    return "other"


def _parse_title(method: str, path: str) -> str:
    clean_path = path.split("?")[0]
    segments = [seg for seg in clean_path.strip("/").split("/") if seg and not seg.startswith("{")]
    if segments:
        resource = segments[-1]
        return f"{method} {resource}"
    return f"{method} {clean_path}"


def _mask_sensitive_data(data: Any) -> Any:
    if isinstance(data, dict):
        masked = {}
        for key, value in data.items():
            key_lower = str(key).lower()
            if key_lower in SENSITIVE_KEYS or key_lower.endswith(
                ("password", "token", "secret")
            ):
                masked[key] = "******"
            else:
                masked[key] = _mask_sensitive_data(value)
        return masked
    if isinstance(data, list):
        return [_mask_sensitive_data(item) for item in data]
    return data


def _truncate_json(data: Any, max_size: int) -> Any:
    try:
        encoded = json.dumps(data, ensure_ascii=False, default=str)
        if len(encoded) <= max_size:
            return data
        return {"_truncated": True, "preview": encoded[:max_size]}
    except Exception:
        return {"_error": "params_not_serializable"}


async def _read_request_body(request: Request, max_body_size: int) -> Optional[Any]:
    if request.method not in ("POST", "PUT", "PATCH"):
        return None

    content_type = request.headers.get("content-type", "")
    if "multipart/form-data" in content_type:
        return {"_type": "multipart", "_note": "file upload omitted"}

    body_bytes = await request.body()
    if not body_bytes:
        return None

    max_size = max_body_size

    # 注意：这里刻意不替换 request._receive。
    #
    # Starlette 的 BaseHTTPMiddleware 在 dispatch 中调用过 request.body() 之后，
    # 会通过内部的 _CachedRequest 自动把 body 回放给下游（wrapped_receive 的
    # "not yet consumed" 分支直接返回 self._body），下游再次读取 body 本来就是安全的。
    #
    # 若在此处把 _receive 换成"永远返回 http.request"的桩，会破坏 SSE /
    # StreamingResponse：这类响应在发完数据前会循环等待 http.disconnect，
    # 一旦收到 http.request，Starlette 就抛
    # RuntimeError: Unexpected message received: http.request，整个流被中断
    # （表现为表单导出 SSE 一直卡住、收不到 completed 事件）。

    if len(body_bytes) > max_size:
        return {"_truncated": True, "size": len(body_bytes)}

    try:
        return json.loads(body_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {"_raw": body_bytes.decode("utf-8", errors="replace")[:max_size]}


def _build_request_params(request: Request, body: Optional[Any], max_body_size: int) -> Dict[str, Any]:
    params: Dict[str, Any] = {}
    if request.query_params:
        params["query"] = dict(request.query_params)
    if body is not None:
        params["body"] = body
    masked = _mask_sensitive_data(params)
    return _truncate_json(masked, max_body_size)


async def _write_operation_log(
    *,
    operator_id: Optional[str],
    operator_name: Optional[str],
    dept_id: Optional[str],
    module: str,
    title: str,
    business_type: str,
    method: str,
    request_url: str,
    request_params: Optional[Dict[str, Any]],
    response_code: int,
    status: int,
    error_msg: Optional[str],
    cost_time: int,
    client_info: Dict[str, Any],
) -> None:
    from app.database import AsyncSessionLocal
    from core.operation_log.service import OperationLogService

    try:
        async with AsyncSessionLocal() as db:
            await OperationLogService.record(
                db=db,
                operator_id=operator_id,
                operator_name=operator_name,
                dept_id=dept_id,
                module=module,
                title=title,
                business_type=business_type,
                method=method,
                request_url=request_url,
                request_params=request_params,
                response_code=response_code,
                status=status,
                error_msg=error_msg,
                cost_time=cost_time,
                client_ip=client_info.get("login_ip"),
                user_agent=client_info.get("user_agent"),
                browser_type=client_info.get("browser_type"),
                os_type=client_info.get("os_type"),
                device_type=client_info.get("device_type"),
            )
    except Exception as exc:
        logger.warning("写入操作日志失败: %s", exc)


class OperationLogMiddleware(BaseHTTPMiddleware):
    """操作日志采集中间件"""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        runtime_config = OperationLogConfigService.get_runtime_config()
        if not runtime_config.enabled:
            return await call_next(request)

        path = request.url.path
        method = request.method

        if method == "OPTIONS" or _should_exclude(path, method, runtime_config):
            return await call_next(request)

        if not path.startswith("/api/"):
            return await call_next(request)

        body = await _read_request_body(request, runtime_config.max_body_size)
        request_params = _build_request_params(request, body, runtime_config.max_body_size)
        client_info = get_client_info(request)
        start_time = time.perf_counter()

        response: Optional[Response] = None
        response_code = 500
        status = 0
        error_msg: Optional[str] = None

        try:
            response = await call_next(request)
            response_code = response.status_code
            status = 1 if response_code < 400 else 0
            if status == 0:
                error_msg = f"HTTP {response_code}"
        except Exception as exc:
            error_msg = str(exc)[:500]
            raise
        finally:
            operator_id = getattr(request.state, "user_id", None)
            if operator_id:
                cost_time = int((time.perf_counter() - start_time) * 1000)
                request_url = str(request.url)
                if len(request_url) > 500:
                    request_url = request_url[:500]

                log_payload = {
                    "operator_id": operator_id,
                    "operator_name": getattr(request.state, "username", None),
                    "dept_id": getattr(request.state, "dept_id", None),
                    "module": _parse_module(path),
                    "title": _parse_title(method, path),
                    "business_type": _parse_business_type(method, path),
                    "method": method,
                    "request_url": request_url,
                    "request_params": request_params,
                    "response_code": response_code,
                    "status": status,
                    "error_msg": error_msg,
                    "cost_time": cost_time,
                    "client_info": client_info,
                }
                asyncio.create_task(_write_operation_log(**log_payload))

        return response  # type: ignore[return-value]
