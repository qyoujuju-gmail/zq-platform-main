"""propose_form_fill：建议填报字段值（前端确认后写入，不自动保存）"""
from __future__ import annotations

from typing import Any, Dict

from ai_platform.assistant.protocol import AssistantContext
from ai_platform.assistant.tools.base import BaseAssistantTool
from ai_platform.assistant.tools.builtin.get_form_runtime_meta import (
    GetFormRuntimeMetaTool,
    _page_form_code,
    resolve_field_permissions,
    _load_user,
)


def _collect_writable_values(
    *,
    values: Dict[str, Any],
    meta: Dict[str, Any],
    field_perms: Dict[str, Any],
) -> tuple[Dict[str, Any], Dict[str, str]]:
    writable = {
        str(f.get("field"))
        for f in (meta.get("fields") or [])
        if f.get("field")
        and str(f.get("permission") or "write").lower() in ("write", "")
    }
    # meta fields 可能没有 permission 键（无字段权限配置时默认可写）
    if not any("permission" in (f or {}) for f in (meta.get("fields") or [])):
        writable = {
            str(f.get("field")) for f in (meta.get("fields") or []) if f.get("field")
        }

    accepted: Dict[str, Any] = {}
    rejected: Dict[str, str] = {}
    for key, value in values.items():
        field = str(key).strip()
        if not field:
            continue
        if writable and field not in writable:
            rejected[field] = "unknown_or_unwritable_field"
            continue
        perm = (field_perms.get(field) or {}).get("permission_type") or "write"
        if str(perm).lower() in ("hidden", "read", "masked"):
            rejected[field] = f"field_permission_{perm}"
            continue
        accepted[field] = value
    return accepted, rejected


class ProposeFormFillTool(BaseAssistantTool):
    name = "propose_form_fill"
    description = (
        "根据用户描述生成表单字段预填建议。"
        "若当前已在新增/编辑页：前端确认后写入控件，不会自动保存。"
        "若当前在列表页：会自动打开新增，再弹出预填确认。"
        "请先调用 get_form_runtime_meta 了解可写字段。"
    )
    parameters = {
        "type": "object",
        "properties": {
            "form_code": {
                "type": "string",
                "description": "表单编码，默认取当前页面",
            },
            "values": {
                "type": "object",
                "description": "字段名到值的映射（仅主表可写字段）",
            },
            "summary": {
                "type": "string",
                "description": "给人看的预填摘要",
            },
        },
        "required": ["values"],
    }

    async def execute(
        self, args: Dict[str, Any], ctx: AssistantContext
    ) -> Dict[str, Any]:
        page = ctx.page_context or {}
        form_code = str(args.get("form_code") or _page_form_code(page) or "").strip()
        if not form_code:
            return {"ok": False, "error": "missing_form_code"}

        mode = str(page.get("mode") or "").strip()

        meta_tool = GetFormRuntimeMetaTool()
        meta = await meta_tool.execute({"form_code": form_code}, ctx)
        if not meta.get("ok"):
            return meta

        permissions = meta.get("permissions") or {}
        values = args.get("values") or {}
        if not isinstance(values, dict) or not values:
            return {"ok": False, "error": "empty_values"}

        user = await _load_user(ctx)
        field_perms = {}
        if user:
            field_perms = await resolve_field_permissions(ctx, form_code, user)

        accepted, rejected = _collect_writable_values(
            values=values, meta=meta, field_perms=field_perms
        )
        if not accepted:
            return {
                "ok": False,
                "error": "no_writable_values",
                "rejected": rejected,
            }

        summary = str(args.get("summary") or "").strip()
        if not summary:
            summary = "、".join(f"{k}={accepted[k]}" for k in list(accepted)[:6])

        # 列表/查看态：自动打开新增并带上预填
        if mode not in ("add", "edit"):
            if not permissions.get("add"):
                return {
                    "ok": False,
                    "error": "forbidden",
                    "message": "没有新增权限，无法打开新增并预填",
                }
            return {
                "ok": True,
                "client_action": "open_form_add",
                "form_code": form_code,
                "values": accepted,
                "summary": summary,
                "rejected": rejected,
                "message": "将自动打开新增表单，并弹出预填确认（不会自动保存）",
            }

        if mode == "add" and not permissions.get("add"):
            return {"ok": False, "error": "forbidden", "message": "没有新增权限"}
        if mode == "edit" and not permissions.get("edit"):
            return {"ok": False, "error": "forbidden", "message": "没有编辑权限"}

        return {
            "ok": True,
            "client_action": "propose_form_fill",
            "form_code": form_code,
            "values": accepted,
            "summary": summary,
            "rejected": rejected,
            "message": "已生成预填建议，等待用户在前端确认后写入表单（不会自动保存）",
        }
