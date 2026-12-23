"""get_form_runtime_meta：读取当前在线表单运行态摘要（字段/权限/视图）"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import select

from ai_platform.assistant.protocol import AssistantContext
from ai_platform.assistant.tools.base import BaseAssistantTool
from core.permission.model import Permission
from core.role.model import role_permission
from core.user.model import User
from online_dev.form_manager.service import FormService, FormServiceException


def _page_form_code(page: Dict[str, Any]) -> str:
    return str(page.get("form_code") or page.get("formCode") or "").strip()


def _form_json_dict(value: Any) -> Dict[str, Any]:
    if isinstance(value, dict):
        return value
    return {}


async def _load_user(ctx: AssistantContext) -> Optional[User]:
    result = await ctx.db.execute(
        select(User).where(
            User.id == ctx.user_id,
            User.is_deleted == False,  # noqa: E712
        )
    )
    return result.scalar_one_or_none()


async def _get_role_ids(ctx: AssistantContext, user: User) -> List[str]:
    if getattr(user, "is_superuser", False):
        return []
    from core.user.service import UserService

    return await UserService.get_user_role_ids(ctx.db, user.id)


async def resolve_form_permissions(
    ctx: AssistantContext, form_code: str, user: User
) -> Dict[str, bool]:
    permissions = {
        "view": False,
        "add": False,
        "edit": False,
        "delete": False,
        "export": False,
        "import": False,
    }
    if getattr(user, "is_superuser", False):
        return {k: True for k in permissions}

    role_ids = await _get_role_ids(ctx, user)
    if not role_ids:
        return permissions

    perm_stmt = (
        select(Permission.code)
        .join(role_permission, Permission.id == role_permission.c.permission_id)
        .where(
            role_permission.c.role_id.in_(role_ids),
            Permission.code.like(f"form:{form_code}:%"),
            Permission.is_active == True,  # noqa: E712
            Permission.is_deleted == False,  # noqa: E712
        )
    )
    perm_result = await ctx.db.execute(perm_stmt)
    for code in perm_result.fetchall():
        parts = str(code[0] or "").split(":")
        if len(parts) == 3 and parts[2] in permissions:
            permissions[parts[2]] = True
    return permissions


async def resolve_field_permissions(
    ctx: AssistantContext, form_code: str, user: User
) -> Dict[str, Dict[str, Any]]:
    if getattr(user, "is_superuser", False):
        return {}
    role_ids = await _get_role_ids(ctx, user)
    if not role_ids:
        return {}
    from core.resource_scope.field_permission.service import (
        ResourceFieldPermissionService,
    )

    resource_type = f"form:{form_code}"
    configs = await ResourceFieldPermissionService.get_by_roles_and_resource(
        ctx.db, role_ids, resource_type
    )
    if not configs:
        return {}
    merged = await ResourceFieldPermissionService.merge_field_permissions(
        configs, "most_permissive"
    )
    return merged or {}


def extract_field_catalog(form) -> List[Dict[str, Any]]:
    """精简字段目录，避免整份 form_config 进入模型上下文。"""
    meta = FormService._generate_form_field_metadata(form)
    fields: List[Dict[str, Any]] = []
    for name, info in (meta or {}).items():
        if not name or str(name).startswith("_"):
            continue
        fields.append(
            {
                "field": name,
                "label": (info or {}).get("label") or name,
                "type": (info or {}).get("field_type") or "",
                "required": bool((info or {}).get("required")),
                "table": "main",
            }
        )
    return fields[:80]


def extract_filterable_fields(form, page: Dict[str, Any] | None = None) -> List[Dict[str, Any]]:
    page = page or {}
    list_config = _form_json_dict(getattr(form, "list_config", None))
    query_fields = list_config.get("queryFields") or list_config.get("query_fields") or []

    view_id = str(page.get("view_id") or page.get("viewId") or "").strip()
    views_config = _form_json_dict(getattr(form, "views_config", None))
    views = views_config.get("views") or []
    if view_id and isinstance(views, list):
        for view in views:
            if not isinstance(view, dict):
                continue
            if str(view.get("id") or "") != view_id:
                continue
            cfg = view.get("config") if isinstance(view.get("config"), dict) else {}
            view_qf = cfg.get("queryFields") or cfg.get("query_fields") or []
            if isinstance(view_qf, list) and view_qf:
                query_fields = view_qf
            break

    result: List[Dict[str, Any]] = []
    if isinstance(query_fields, list):
        for item in query_fields:
            if not isinstance(item, dict):
                continue
            field = item.get("field") or item.get("name")
            if not field or item.get("hidden"):
                continue
            result.append(
                {
                    "field": field,
                    "label": item.get("label") or field,
                    "op": item.get("type") or item.get("queryType") or "like",
                }
            )
    if result:
        return result[:40]

    # 回退：用字段目录前若干可筛字段
    return [
        {"field": f["field"], "label": f["label"], "op": "like"}
        for f in extract_field_catalog(form)[:20]
    ]


def resolve_view_info(form, page: Dict[str, Any]) -> Dict[str, Any]:
    view_id = str(page.get("view_id") or page.get("viewId") or "").strip()
    view_type = str(page.get("view_type") or "").strip()
    view_name = str(page.get("view_name") or "").strip()
    views_config = _form_json_dict(getattr(form, "views_config", None))
    views = views_config.get("views") or []
    if view_id and isinstance(views, list):
        for view in views:
            if not isinstance(view, dict):
                continue
            if str(view.get("id") or "") == view_id:
                return {
                    "id": view_id,
                    "type": view.get("type") or view_type or "",
                    "name": view.get("name") or view_name or "",
                }
    return {
        "id": view_id or None,
        "type": view_type or None,
        "name": view_name or None,
    }


def build_usage_tips(
    permissions: Dict[str, bool],
    view_info: Dict[str, Any],
    filterable: List[Dict[str, Any]],
) -> List[str]:
    tips: List[str] = []
    vtype = view_info.get("type") or "list"
    if vtype == "list":
        tips.append("当前是列表视图，可询问字段含义、如何新增，或用自然语言描述筛选条件。")
        if filterable:
            names = "、".join(f["label"] for f in filterable[:5])
            tips.append(f"常见可筛字段：{names}")
    elif vtype == "form":
        tips.append("当前是填报视图，可询问字段说明，或让助手建议预填内容（需确认后写入）。")
    if permissions.get("add"):
        tips.append("你有新增权限。")
    if permissions.get("export"):
        tips.append("你有导出权限。")
    if not permissions.get("view"):
        tips.append("当前账号可能没有查看权限。")
    return tips[:3]


class GetFormRuntimeMetaTool(BaseAssistantTool):
    name = "get_form_runtime_meta"
    description = (
        "获取当前在线表单运行页的摘要信息（表单名称、视图、字段目录、操作权限、"
        "可筛字段）。回答表单用途/字段含义/权限相关问题时必须先调用本工具。"
    )
    parameters = {
        "type": "object",
        "properties": {
            "form_code": {
                "type": "string",
                "description": "表单编码；默认使用当前页面上下文中的 form_code",
            }
        },
        "required": [],
    }

    async def execute(
        self, args: Dict[str, Any], ctx: AssistantContext
    ) -> Dict[str, Any]:
        page = ctx.page_context or {}
        form_code = str(args.get("form_code") or _page_form_code(page) or "").strip()
        if not form_code:
            return {
                "ok": False,
                "error": "missing_form_code",
                "message": "当前页面未识别到在线表单编码",
            }

        user = await _load_user(ctx)
        if not user:
            return {"ok": False, "error": "user_not_found"}

        try:
            form = await FormService.get_by_code(ctx.db, form_code)
        except FormServiceException as exc:
            return {"ok": False, "error": "form_not_found", "message": str(exc)}

        status = getattr(form, "status", None) or ""
        if status and status != "published":
            return {
                "ok": False,
                "error": "form_not_published",
                "message": f"表单未发布（status={status}）",
                "form_code": form_code,
            }

        permissions = await resolve_form_permissions(ctx, form_code, user)
        if not permissions.get("view") and not getattr(user, "is_superuser", False):
            return {
                "ok": False,
                "error": "forbidden",
                "message": "没有该表单的查看权限",
                "form_code": form_code,
                "permissions": permissions,
            }

        field_perms = await resolve_field_permissions(ctx, form_code, user)
        fields = extract_field_catalog(form)
        if field_perms:
            visible_fields = []
            for item in fields:
                perm = field_perms.get(item["field"]) or {}
                ptype = (perm.get("permission_type") or "write").lower()
                if ptype == "hidden":
                    continue
                item["permission"] = ptype
                visible_fields.append(item)
            fields = visible_fields

        view_info = resolve_view_info(form, page)
        filterable = extract_filterable_fields(form, page)
        if field_perms and filterable:
            filterable = [
                item
                for item in filterable
                if (field_perms.get(item["field"]) or {}).get("permission_type", "write").lower()
                not in ("hidden", "masked")
            ]
        tips = build_usage_tips(permissions, view_info, filterable)

        return {
            "ok": True,
            "form": {
                "code": form.code,
                "name": form.name,
                "status": status or "published",
                "form_type": getattr(form, "form_type", None) or "normal",
                "main_table": getattr(form, "main_table", None) or "",
                "description": (getattr(form, "description", None) or "")[:200],
            },
            "view": view_info,
            "mode": page.get("mode"),
            "record_id": page.get("record_id") or page.get("recordId"),
            "permissions": permissions,
            "fields": fields,
            "filterable_fields": filterable,
            "usage_tips": tips,
        }
