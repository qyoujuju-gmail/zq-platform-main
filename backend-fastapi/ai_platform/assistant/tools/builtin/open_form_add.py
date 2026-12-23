"""open_form_add：在列表页自动打开新增表单（可选附带预填值）"""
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
from ai_platform.assistant.tools.builtin.propose_form_fill import (
    ProposeFormFillTool,
    _collect_writable_values,
)


class OpenFormAddTool(BaseAssistantTool):
    name = "open_form_add"
    description = (
        "在在线表单列表页自动打开「新增」弹窗/页面。"
        "用户说要新增、创建、填报，且当前不在新增/编辑页时，应调用本工具。"
        "若同时要预填字段，可传 values；前端打开新增后会再弹出确认写入。"
        "有预填需求时也可直接调用 propose_form_fill（列表页会自动先打开新增）。"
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
                "description": "可选：打开新增后的预填字段",
            },
            "summary": {
                "type": "string",
                "description": "给人看的摘要",
            },
        },
        "required": [],
    }

    async def execute(
        self, args: Dict[str, Any], ctx: AssistantContext
    ) -> Dict[str, Any]:
        page = ctx.page_context or {}
        form_code = str(args.get("form_code") or _page_form_code(page) or "").strip()
        if not form_code:
            return {"ok": False, "error": "missing_form_code"}

        mode = str(page.get("mode") or "").strip().lower()
        values = args.get("values") if isinstance(args.get("values"), dict) else {}

        # 已在新增/编辑：有预填则转交 propose_form_fill，避免带 values 被静默丢弃
        if mode in ("add", "edit"):
            if values:
                return await ProposeFormFillTool().execute(
                    {
                        "form_code": form_code,
                        "values": values,
                        "summary": args.get("summary"),
                    },
                    ctx,
                )
            return {
                "ok": True,
                "skipped": True,
                "reason": "already_editable",
                "message": "当前已在新增/编辑页，无需再打开新增",
                "mode": mode,
            }

        meta_tool = GetFormRuntimeMetaTool()
        meta = await meta_tool.execute({"form_code": form_code}, ctx)
        if not meta.get("ok"):
            return meta

        permissions = meta.get("permissions") or {}
        if not permissions.get("add"):
            return {
                "ok": False,
                "error": "forbidden",
                "message": "没有新增权限",
                "permissions": permissions,
            }

        accepted: Dict[str, Any] = {}
        rejected: Dict[str, str] = {}
        if values:
            user = await _load_user(ctx)
            field_perms = {}
            if user:
                field_perms = await resolve_field_permissions(ctx, form_code, user)
            accepted, rejected = _collect_writable_values(
                values=values, meta=meta, field_perms=field_perms
            )

        summary = str(args.get("summary") or "").strip()
        if not summary:
            summary = "打开新增表单" + ("（含预填）" if accepted else "")

        payload: Dict[str, Any] = {
            "ok": True,
            "client_action": "open_form_add",
            "form_code": form_code,
            "summary": summary,
            "message": "将自动打开新增表单",
        }
        if accepted:
            payload["values"] = accepted
            payload["message"] = "将自动打开新增表单，并弹出预填确认（不会自动保存）"
        if rejected:
            payload["rejected"] = rejected
        return payload
