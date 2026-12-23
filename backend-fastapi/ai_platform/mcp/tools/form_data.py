"""表单数据 MCP 工具。"""
from __future__ import annotations

import json
from typing import Any, Dict, List, NoReturn

from ai_platform.assistant.protocol import AssistantContext
from ai_platform.assistant.tools.builtin.get_form_runtime_meta import (
    resolve_form_permissions,
)
from ai_platform.mcp.protocol import McpCallContext, McpToolError, ToolSpec, coerce_int
from core.dept.service import DeptService
from core.resource_scope.scope_permission.service import ResourceDataScopeConfigService
from core.user.model import User
from online_dev.form_data_manager.exceptions import (
    FormDataException,
    FormNotFoundException,
)
from online_dev.form_data_manager.service import FormDataService
from sqlalchemy import select

MAX_PAGE_SIZE = 50
MAX_JSON_CHARS = 16000


SPECS: List[ToolSpec] = [
    ToolSpec(
        name="zq_form_data_list",
        description="分页查询已发布表单的数据列表。page_size 最大 50。请使用 zq_get_form_meta 确认可筛字段。",
        risk="read",
        parameters={
            "type": "object",
            "properties": {
                "form_code": {"type": "string"},
                "page": {"type": "integer", "default": 1},
                "page_size": {"type": "integer", "default": 20},
                "search": {"type": "string", "description": "关键词搜索"},
                "filters": {
                    "type": "object",
                    "description": "字段过滤，如 {\"status\": {\"type\": \"eq\", \"value\": \"pending\"}}",
                },
            },
            "required": ["form_code"],
        },
    ),
    ToolSpec(
        name="zq_form_data_get",
        description="按主键获取一条表单数据详情。",
        risk="read",
        parameters={
            "type": "object",
            "properties": {
                "form_code": {"type": "string"},
                "pk": {"type": "string", "description": "记录主键"},
            },
            "required": ["form_code", "pk"],
        },
    ),
    ToolSpec(
        name="zq_form_data_create",
        description="新增一条表单数据。字段名必须与 zq_get_form_meta 返回的 field 一致。不会自动删除数据。",
        risk="write",
        parameters={
            "type": "object",
            "properties": {
                "form_code": {"type": "string"},
                "values": {"type": "object", "description": "主表字段键值"},
            },
            "required": ["form_code", "values"],
        },
    ),
    ToolSpec(
        name="zq_form_data_update",
        description="更新一条已有表单数据。只传需要修改的字段。",
        risk="write",
        parameters={
            "type": "object",
            "properties": {
                "form_code": {"type": "string"},
                "pk": {"type": "string"},
                "values": {"type": "object"},
            },
            "required": ["form_code", "pk", "values"],
        },
    ),
]


def _truncate(value: Any) -> Any:
    text = json.dumps(value, ensure_ascii=False, default=str)
    if len(text) <= MAX_JSON_CHARS:
        return value
    # 列表结果优先少返回几条，保住 total/items 结构，避免模型拿到半截 JSON。
    if isinstance(value, dict) and isinstance(value.get("items"), list):
        items = list(value["items"])
        while items:
            payload = {
                **value,
                "items": items,
                "truncated": True,
                "returned": len(items),
            }
            encoded = json.dumps(payload, ensure_ascii=False, default=str)
            if len(encoded) <= MAX_JSON_CHARS:
                return payload
            items.pop()
        return {
            **value,
            "items": [],
            "truncated": True,
            "returned": 0,
            "preview": text[:MAX_JSON_CHARS],
        }
    return {"truncated": True, "preview": text[:MAX_JSON_CHARS]}


async def _load_service(ctx: McpCallContext, form_code: str):
    try:
        service = await FormDataService.create_service(ctx.db, form_code)
    except FormNotFoundException as exc:
        raise McpToolError("form_not_found", str(exc)) from exc
    status = getattr(service.form_meta, "status", None) or ""
    if status != "published":
        raise McpToolError("form_not_published", f"表单未发布（status={status}）")
    return service


def _raise_form_error(exc: FormDataException) -> NoReturn:
    raise McpToolError(
        getattr(exc, "error_code", None) or "form_error",
        str(exc) or "表单数据操作失败",
    ) from exc


async def _load_user(ctx: McpCallContext) -> User:
    result = await ctx.db.execute(
        select(User).where(User.id == ctx.user_id, User.is_deleted == False)  # noqa: E712
    )
    user = result.scalar_one_or_none()
    if not user:
        raise McpToolError("user_not_found", "用户不存在")
    return user


async def _ensure_form_action(ctx: McpCallContext, form_code: str, action: str) -> User:
    user = await _load_user(ctx)
    assistant_ctx = AssistantContext(
        user_id=ctx.user_id,
        conversation_id="",
        message="",
        model_id="",
        db=ctx.db,
    )
    perms = await resolve_form_permissions(assistant_ctx, form_code, user)
    if getattr(user, "is_superuser", False):
        return user
    if not perms.get(action):
        raise McpToolError("forbidden", f"没有该表单的 {action} 权限")
    return user


async def _data_scope(ctx: McpCallContext, form_code: str) -> Dict[str, Any]:
    if ctx.is_superuser:
        return {"filter_type": "all", "scope": 0}
    config = await ResourceDataScopeConfigService.get_resource_data_scope(
        db=ctx.db,
        role_ids=ctx.role_ids,
        resource_type=f"form:{form_code}",
        is_superuser=False,
    )
    if config.get("filter_type") == "self":
        config["user_id"] = ctx.user_id
    elif config.get("filter_type") == "dept":
        config["dept_id"] = ctx.dept_id
    elif config.get("filter_type") == "dept_and_children":
        if ctx.dept_id:
            descendants = await DeptService.get_descendants(ctx.db, ctx.dept_id)
            config["dept_ids"] = [ctx.dept_id] + [d.id for d in descendants]
        else:
            config["dept_ids"] = []
    return config


async def _get_in_scope(ctx: McpCallContext, service, form_code: str, pk: str) -> Dict[str, Any]:
    """详情/更新按列表同一套数据范围校验，避免凭主键越权读取。"""
    data_scope = await _data_scope(ctx, form_code)
    try:
        row = await service.get(ctx.db, pk)
    except FormDataException as exc:
        _raise_form_error(exc)
    if data_scope.get("filter_type") == "all":
        return row
    pk_field = getattr(service, "main_pk_field", None) or "id"
    try:
        listed = await service.list(
            db=ctx.db,
            page=1,
            page_size=1,
            filters={pk_field: {"type": "eq", "value": pk}},
            data_scope=data_scope,
        )
    except FormDataException as exc:
        _raise_form_error(exc)
    if not (listed or {}).get("items"):
        raise McpToolError("forbidden", "记录不存在或不在当前数据范围内")
    return row


async def zq_form_data_list(args: Dict[str, Any], ctx: McpCallContext) -> Dict[str, Any]:
    form_code = str(args.get("form_code") or "").strip()
    if not form_code:
        raise McpToolError("missing_form_code", "缺少 form_code")
    await _ensure_form_action(ctx, form_code, "view")
    page = coerce_int(args.get("page"), 1, min_value=1, max_value=10000)
    page_size = coerce_int(args.get("page_size"), 20, min_value=1, max_value=MAX_PAGE_SIZE)
    filters = args.get("filters") if isinstance(args.get("filters"), dict) else None
    search = str(args.get("search") or "").strip() or None
    service = await _load_service(ctx, form_code)
    data_scope = await _data_scope(ctx, form_code)
    try:
        result = await service.list(
            db=ctx.db,
            page=page,
            page_size=page_size,
            filters=filters,
            data_scope=data_scope,
            search=search,
        )
    except FormDataException as exc:
        _raise_form_error(exc)
    return {"ok": True, **_truncate(result)}


async def zq_form_data_get(args: Dict[str, Any], ctx: McpCallContext) -> Dict[str, Any]:
    form_code = str(args.get("form_code") or "").strip()
    pk = str(args.get("pk") or "").strip()
    if not form_code or not pk:
        raise McpToolError("invalid_args", "缺少 form_code 或 pk")
    await _ensure_form_action(ctx, form_code, "view")
    service = await _load_service(ctx, form_code)
    row = await _get_in_scope(ctx, service, form_code, pk)
    return {"ok": True, "record": _truncate(row)}


async def zq_form_data_create(args: Dict[str, Any], ctx: McpCallContext) -> Dict[str, Any]:
    form_code = str(args.get("form_code") or "").strip()
    values = args.get("values")
    if not form_code or not isinstance(values, dict) or not values:
        raise McpToolError("invalid_args", "需要 form_code 和非空 values")
    await _ensure_form_action(ctx, form_code, "add")
    payload = values if "main" in values else {"main": values, "sub_tables": {}}
    service = await _load_service(ctx, form_code)
    try:
        row = await service.create(ctx.db, payload)
        await ctx.db.commit()
    except FormDataException as exc:
        await ctx.db.rollback()
        _raise_form_error(exc)
    return {"ok": True, "record": _truncate(row)}


async def zq_form_data_update(args: Dict[str, Any], ctx: McpCallContext) -> Dict[str, Any]:
    form_code = str(args.get("form_code") or "").strip()
    pk = str(args.get("pk") or "").strip()
    values = args.get("values")
    if not form_code or not pk or not isinstance(values, dict) or not values:
        raise McpToolError("invalid_args", "需要 form_code、pk 和非空 values")
    await _ensure_form_action(ctx, form_code, "edit")
    payload = values if "main" in values else {"main": values, "sub_tables": {}}
    service = await _load_service(ctx, form_code)
    await _get_in_scope(ctx, service, form_code, pk)
    try:
        row = await service.update(ctx.db, pk, payload)
        await ctx.db.commit()
    except FormDataException as exc:
        await ctx.db.rollback()
        _raise_form_error(exc)
    return {"ok": True, "record": _truncate(row)}


HANDLERS = {
    "zq_form_data_list": zq_form_data_list,
    "zq_form_data_get": zq_form_data_get,
    "zq_form_data_create": zq_form_data_create,
    "zq_form_data_update": zq_form_data_update,
}
