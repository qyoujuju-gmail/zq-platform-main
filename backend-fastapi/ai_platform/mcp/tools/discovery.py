"""发现类 MCP 工具：应用、表单、菜单、表单元数据。"""
from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy import or_, select

from ai_platform.assistant.protocol import AssistantContext
from ai_platform.assistant.tools.builtin.get_form_runtime_meta import (
    GetFormRuntimeMetaTool,
)
from ai_platform.assistant.tools.builtin.search_menus import SearchMenusTool
from ai_platform.mcp.protocol import McpCallContext, McpToolError, ToolSpec, coerce_int
from app.data_scope_utils import apply_data_scope_to_conditions, get_data_scope_filter
from core.application.model import Application
from core.application.service import ApplicationService
from online_dev.form_manager.model import FormMeta
from online_dev.form_manager.service import RESOURCE_TYPE as FORM_RESOURCE_TYPE


def _assistant_ctx(ctx: McpCallContext) -> AssistantContext:
    return AssistantContext(
        user_id=ctx.user_id,
        conversation_id="",
        message="",
        model_id="",
        db=ctx.db,
    )


SPECS: List[ToolSpec] = [
    ToolSpec(
        name="zq_list_applications",
        description="列出当前用户可见的应用（含编码、名称、状态）。可用于确认 form 所属应用。",
        risk="read",
        parameters={
            "type": "object",
            "properties": {
                "keyword": {"type": "string", "description": "按名称/编码搜索"},
                "status": {
                    "type": "string",
                    "description": "draft/published/disabled，默认 published",
                },
                "page": {"type": "integer", "default": 1},
                "page_size": {"type": "integer", "default": 20},
            },
        },
    ),
    ToolSpec(
        name="zq_list_forms",
        description="列出已发布的在线表单。返回 code/name/application_id，不要猜测不存在的 form_code。",
        risk="read",
        parameters={
            "type": "object",
            "properties": {
                "application_id": {"type": "string", "description": "按应用ID过滤"},
                "keyword": {"type": "string", "description": "按表单名称或编码搜索"},
                "page_size": {"type": "integer", "default": 50},
            },
        },
    ),
    ToolSpec(
        name="zq_get_form_meta",
        description=(
            "获取已发布表单的字段目录、视图与当前用户的按钮/字段权限。"
            "查询或改数据前应先调用本工具确认字段名。"
        ),
        risk="read",
        parameters={
            "type": "object",
            "properties": {
                "form_code": {"type": "string", "description": "表单编码"},
            },
            "required": ["form_code"],
        },
    ),
    ToolSpec(
        name="zq_search_menus",
        description="按关键字搜索当前用户可见菜单，返回 title 与站内 path。",
        risk="read",
        parameters={
            "type": "object",
            "properties": {
                "keyword": {"type": "string", "description": "菜单标题、名称或路径关键字"},
                "limit": {"type": "integer", "default": 10},
            },
            "required": ["keyword"],
        },
    ),
]


async def zq_list_applications(
    args: Dict[str, Any], ctx: McpCallContext
) -> Dict[str, Any]:
    page = coerce_int(args.get("page"), 1, min_value=1, max_value=10000)
    page_size = coerce_int(args.get("page_size"), 20, min_value=1, max_value=50)
    status = str(args.get("status") or "published").strip() or None
    keyword = str(args.get("keyword") or "").strip() or None
    filters = []
    if keyword:
        filters.append(
            (Application.name.ilike(f"%{keyword}%"))
            | (Application.code.ilike(f"%{keyword}%"))
            | (Application.description.ilike(f"%{keyword}%"))
        )
    if status:
        filters.append(Application.status == status)
    items, total = await ApplicationService.get_list_with_data_scope(
        ctx.db,
        page,
        page_size,
        filters,
    )
    return {
        "ok": True,
        "total": total,
        "items": [
            {
                "id": a.id,
                "name": a.name,
                "code": a.code,
                "status": a.status,
                "app_type": a.app_type,
                "description": (a.description or "")[:200],
            }
            for a in items
        ],
    }


async def zq_list_forms(args: Dict[str, Any], ctx: McpCallContext) -> Dict[str, Any]:
    application_id = str(args.get("application_id") or "").strip() or None
    keyword = str(args.get("keyword") or "").strip()
    limit = coerce_int(args.get("page_size"), 50, min_value=1, max_value=80)
    conditions = [
        FormMeta.status == "published",
        FormMeta.is_deleted == False,  # noqa: E712
    ]
    if application_id:
        conditions.append(FormMeta.application_id == application_id)
    if keyword:
        like = f"%{keyword}%"
        conditions.append(
            or_(FormMeta.code.ilike(like), FormMeta.name.ilike(like))
        )
    scope_filter = await get_data_scope_filter(
        ctx.db,
        FORM_RESOURCE_TYPE,
        user_info={
            "user_id": ctx.user_id,
            "role_ids": ctx.role_ids,
            "dept_id": ctx.dept_id,
            "is_superuser": ctx.is_superuser,
        },
    )
    conditions.extend(apply_data_scope_to_conditions(FormMeta, scope_filter))
    result = await ctx.db.execute(
        select(FormMeta, Application.name)
        .outerjoin(Application, Application.id == FormMeta.application_id)
        .where(*conditions)
        .order_by(FormMeta.name)
        .limit(limit)
    )
    items = [
        {
            "code": form.code,
            "name": form.name,
            "form_type": getattr(form, "form_type", None) or "normal",
            "application_id": form.application_id,
            "application_name": app_name or "",
            "description": (getattr(form, "description", None) or "")[:160],
        }
        for form, app_name in result.all()
    ]
    return {"ok": True, "count": len(items), "items": items}


async def zq_get_form_meta(args: Dict[str, Any], ctx: McpCallContext) -> Dict[str, Any]:
    form_code = str(args.get("form_code") or "").strip()
    if not form_code:
        raise McpToolError("missing_form_code", "缺少 form_code")
    tool = GetFormRuntimeMetaTool()
    result = await tool.execute({"form_code": form_code}, _assistant_ctx(ctx))
    if not result.get("ok"):
        raise McpToolError(result.get("error") or "error", result.get("message") or "获取表单元数据失败")
    return result


async def zq_search_menus(args: Dict[str, Any], ctx: McpCallContext) -> Dict[str, Any]:
    keyword = str(args.get("keyword") or "").strip()
    if not keyword:
        raise McpToolError("empty_keyword", "缺少 keyword")
    tool = SearchMenusTool()
    limit = coerce_int(args.get("limit"), 10, min_value=1, max_value=30)
    result = await tool.execute({"keyword": keyword, "limit": limit}, _assistant_ctx(ctx))
    if not result.get("ok"):
        raise McpToolError(
            result.get("error") or "error",
            result.get("message") or "搜索菜单失败",
        )
    return result


HANDLERS = {
    "zq_list_applications": zq_list_applications,
    "zq_list_forms": zq_list_forms,
    "zq_get_form_meta": zq_get_form_meta,
    "zq_search_menus": zq_search_menus,
}
