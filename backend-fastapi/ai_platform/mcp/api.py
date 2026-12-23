"""MCP 管理 API：配置、工具目录、调用日志、外部服务 Client。"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.mcp.catalog import ALL_TOOL_SPECS
from ai_platform.mcp.client.cache import invalidate_tools_cache
from ai_platform.mcp.client.session import test_remote_connection
from ai_platform.mcp.protocol import McpToolError
from ai_platform.mcp.providers.remote import RemoteMcpToolProvider
from ai_platform.mcp.schemas import (
    McpCallLogOut,
    McpRemoteToolPreview,
    McpServerCreate,
    McpServerOut,
    McpServerTestOut,
    McpServerUpdate,
    McpSettingsOut,
    McpSettingsUpdate,
    McpToolOut,
)
from ai_platform.mcp.settings_service import get_settings, update_settings
from ai_platform.models.mcp import McpCallLog, McpServer
from app.base_schema import PaginatedResponse
from app.database import get_db
from app.db_dialect import parse_json_value
from core.user.model import User
from utils.redis import CacheManager

router = APIRouter(prefix="/mcp-admin", tags=["MCP管理"])

_SECRET_KEYS = ("token", "api_key", "apiKey", "secret", "password", "authorization")
_MASK = "***"
_test_rate = CacheManager(prefix="mcp:test:rl:")
_remote_provider = RemoteMcpToolProvider()


def _mask_auth(config: Any) -> Dict[str, Any]:
    data = parse_json_value(config, {}) or {}
    if not isinstance(data, dict):
        return {}
    masked = dict(data)
    for key in list(masked.keys()):
        if key.lower() in {k.lower() for k in _SECRET_KEYS} and masked[key]:
            masked[key] = _MASK
    return masked


def _merge_auth_config(existing: Any, incoming: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    current = parse_json_value(existing, {}) or {}
    if not isinstance(current, dict):
        current = {}
    if incoming is None:
        return current
    merged = dict(current)
    for key, value in incoming.items():
        if key.lower() in {k.lower() for k in _SECRET_KEYS} and (
            value in (None, "", _MASK)
        ):
            continue
        merged[key] = value
    return merged


def _server_out(row: McpServer) -> McpServerOut:
    enabled_names = parse_json_value(row.enabled_tool_names, None)
    if enabled_names is not None and not isinstance(enabled_names, list):
        enabled_names = []
    return McpServerOut(
        id=row.id,
        name=row.name,
        code=row.code,
        transport=row.transport or "http",
        endpoint_url=row.endpoint_url or "",
        auth_type=row.auth_type or "bearer",
        auth_config=_mask_auth(row.auth_config),
        status=row.status or "disabled",
        description=row.description or "",
        enabled_tool_names=enabled_names,
        allow_write=bool(getattr(row, "allow_write", False)),
        last_test_at=getattr(row, "last_test_at", None),
        last_test_ok=getattr(row, "last_test_ok", None),
        last_test_message=getattr(row, "last_test_message", None) or "",
        tool_count=int(getattr(row, "tool_count", 0) or 0),
        sys_create_datetime=row.sys_create_datetime,
    )


async def _get_server(db: AsyncSession, server_id: str) -> McpServer:
    result = await db.execute(
        select(McpServer).where(
            McpServer.id == server_id,
            McpServer.is_deleted == False,  # noqa: E712
        )
    )
    row = result.scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="记录不存在")
    return row


@router.get("/settings", response_model=McpSettingsOut, summary="MCP Server 配置")
async def get_mcp_settings(db: AsyncSession = Depends(get_db)):
    data = await get_settings(db)
    return McpSettingsOut(**data)


@router.put("/settings", response_model=McpSettingsOut, summary="更新 MCP Server 配置")
async def put_mcp_settings(body: McpSettingsUpdate, db: AsyncSession = Depends(get_db)):
    data = await update_settings(db, body.model_dump(exclude_unset=True))
    await db.commit()
    return McpSettingsOut(**data)


@router.get("/tools", response_model=list[McpToolOut], summary="平台 MCP 工具目录")
async def list_mcp_tools():
    return [
        McpToolOut(
            name=spec.name,
            description=spec.description,
            risk=spec.risk,
            source=spec.source,
            parameters=spec.parameters,
        )
        for spec in ALL_TOOL_SPECS
    ]


@router.get("/logs", response_model=PaginatedResponse[McpCallLogOut], summary="MCP 调用日志")
async def list_mcp_logs(
    tool_name: Optional[str] = Query(None, alias="toolName"),
    ok: Optional[bool] = Query(None),
    source: Optional[str] = Query(None),
    agent_id: Optional[str] = Query(None, alias="agentId"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100, alias="pageSize"),
    db: AsyncSession = Depends(get_db),
):
    conditions = [McpCallLog.is_deleted == False]  # noqa: E712
    if tool_name:
        conditions.append(McpCallLog.tool_name == tool_name)
    if ok is not None:
        conditions.append(McpCallLog.ok == ok)
    if source == "remote":
        # 前端「外部 Client」= 智能体调用且带远端 server_code
        conditions.append(McpCallLog.source == "agent")
        conditions.append(McpCallLog.server_code != "")
    elif source:
        conditions.append(McpCallLog.source == source)
    if agent_id:
        conditions.append(McpCallLog.agent_id == agent_id)

    count_result = await db.execute(
        select(func.count()).select_from(McpCallLog).where(*conditions)
    )
    total = count_result.scalar() or 0
    offset = (page - 1) * page_size
    result = await db.execute(
        select(McpCallLog, User.username)
        .outerjoin(User, User.id == McpCallLog.user_id)
        .where(*conditions)
        .order_by(McpCallLog.sys_create_datetime.desc())
        .offset(offset)
        .limit(page_size)
    )
    items = []
    for log, username in result.all():
        items.append(
            McpCallLogOut(
                id=log.id,
                user_id=log.user_id,
                username=username or "",
                tool_name=log.tool_name,
                risk=log.risk or "read",
                ok=bool(log.ok),
                latency_ms=int(log.latency_ms or 0),
                error_code=log.error_code or "",
                argument_summary=parse_json_value(log.argument_summary, {}) or {},
                source=getattr(log, "source", None) or "platform",
                server_code=getattr(log, "server_code", None) or "",
                agent_id=getattr(log, "agent_id", None),
                sys_create_datetime=log.sys_create_datetime,
            )
        )
    return PaginatedResponse(items=items, total=total)


@router.get("/servers", response_model=PaginatedResponse[McpServerOut], summary="外部 MCP 服务列表")
async def list_mcp_servers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100, alias="pageSize"),
    db: AsyncSession = Depends(get_db),
):
    conditions = [McpServer.is_deleted == False]  # noqa: E712
    count_result = await db.execute(
        select(func.count()).select_from(McpServer).where(*conditions)
    )
    total = count_result.scalar() or 0
    result = await db.execute(
        select(McpServer)
        .where(*conditions)
        .order_by(McpServer.sys_create_datetime.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = [_server_out(row) for row in result.scalars().all()]
    return PaginatedResponse(items=items, total=total)


@router.post("/servers", response_model=McpServerOut, summary="新增外部 MCP 服务")
async def create_mcp_server(body: McpServerCreate, db: AsyncSession = Depends(get_db)):
    exists = await db.execute(
        select(McpServer).where(
            McpServer.code == body.code,
            McpServer.is_deleted == False,  # noqa: E712
        )
    )
    if exists.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="编码已存在")
    row = McpServer(
        name=body.name,
        code=body.code,
        transport=body.transport or "http",
        endpoint_url=body.endpoint_url or "",
        auth_type=body.auth_type or "bearer",
        auth_config=body.auth_config or {},
        status=body.status or "disabled",
        description=body.description or "",
        enabled_tool_names=body.enabled_tool_names,
        allow_write=bool(body.allow_write),
    )
    db.add(row)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=400, detail="编码已存在")
    await db.refresh(row)
    return _server_out(row)


@router.put("/servers/{server_id}", response_model=McpServerOut, summary="更新外部 MCP 服务")
async def update_mcp_server(
    server_id: str,
    body: McpServerUpdate,
    db: AsyncSession = Depends(get_db),
):
    row = await _get_server(db, server_id)
    data = body.model_dump(exclude_unset=True)
    if "auth_config" in data:
        row.auth_config = _merge_auth_config(row.auth_config, data.pop("auth_config"))
    for key, value in data.items():
        setattr(row, key, value)
    await invalidate_tools_cache(server_id)
    await db.commit()
    await db.refresh(row)
    return _server_out(row)


@router.delete("/servers/{server_id}", summary="删除外部 MCP 服务")
async def delete_mcp_server(server_id: str, db: AsyncSession = Depends(get_db)):
    row = await _get_server(db, server_id)
    row.is_deleted = True
    await invalidate_tools_cache(server_id)
    await db.commit()
    return {"message": "删除成功"}


@router.post(
    "/servers/{server_id}/test",
    response_model=McpServerTestOut,
    summary="测试外部 MCP 连接",
)
async def test_mcp_server(server_id: str, db: AsyncSession = Depends(get_db)):
    row = await _get_server(db, server_id)
    # 简单限流：按 server 每分钟 10 次
    try:
        count = await _test_rate.incr(server_id)
        ttl = await _test_rate.ttl(server_id)
        if ttl is None or ttl <= 0:
            await _test_rate.expire(server_id, 60)
        if count > 10:
            raise HTTPException(status_code=429, detail="测试过于频繁，请稍后再试")
    except HTTPException:
        raise
    except Exception:  # noqa: BLE001
        pass

    try:
        result = await test_remote_connection(row)
        row.last_test_at = datetime.utcnow()
        row.last_test_ok = True
        row.last_test_message = "连接成功"
        row.tool_count = int(result.get("tool_count") or 0)
        await db.commit()
        await db.refresh(row)
        return McpServerTestOut(
            ok=True,
            protocol_version=str(result.get("protocol_version") or ""),
            tool_count=int(result.get("tool_count") or 0),
            tools_preview=[
                McpRemoteToolPreview(
                    name=str(t.get("name") or ""),
                    description=str(t.get("description") or ""),
                )
                for t in (result.get("tools_preview") or [])
            ],
            message="连接成功",
        )
    except McpToolError as exc:
        row.last_test_at = datetime.utcnow()
        row.last_test_ok = False
        row.last_test_message = (exc.message or exc.code)[:500]
        await db.commit()
        return McpServerTestOut(
            ok=False,
            protocol_version="",
            tool_count=0,
            tools_preview=[],
            message=exc.message or exc.code,
        )
    except Exception as exc:  # noqa: BLE001
        row.last_test_at = datetime.utcnow()
        row.last_test_ok = False
        row.last_test_message = str(exc)[:500]
        await db.commit()
        return McpServerTestOut(
            ok=False,
            protocol_version="",
            tool_count=0,
            tools_preview=[],
            message=str(exc) or "连接失败",
        )


@router.get(
    "/servers/{server_id}/tools",
    response_model=list[McpRemoteToolPreview],
    summary="预览外部 MCP 工具",
)
async def list_mcp_server_tools(
    server_id: str,
    db: AsyncSession = Depends(get_db),
):
    row = await _get_server(db, server_id)
    try:
        items = await _remote_provider.preview_tools(db, row, use_cache=True)
    except McpToolError as exc:
        raise HTTPException(status_code=400, detail=exc.message or exc.code)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc) or "拉取工具失败")
    return [
        McpRemoteToolPreview(
            name=item.get("name") or "",
            full_name=item.get("full_name") or "",
            description=item.get("description") or "",
            risk=item.get("risk") or "read",
            enabled=bool(item.get("enabled", True)),
            parameters=item.get("parameters") or {},
        )
        for item in items
    ]
