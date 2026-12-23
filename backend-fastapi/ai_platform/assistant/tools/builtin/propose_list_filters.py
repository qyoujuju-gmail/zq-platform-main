"""propose_list_filters：将自然语言筛选意图转为前端可应用的列表筛选动作"""
from __future__ import annotations

from typing import Any, Dict, List

from ai_platform.assistant.protocol import AssistantContext
from ai_platform.assistant.tools.base import BaseAssistantTool
from ai_platform.assistant.tools.builtin.get_form_runtime_meta import (
    GetFormRuntimeMetaTool,
    _page_form_code,
)

ALLOWED_OPS = {
    "eq",
    "like",
    "in",
    "gte",
    "lte",
    "range",
    "space_like_and",
    "space_like_or",
}


class ProposeListFiltersTool(BaseAssistantTool):
    name = "propose_list_filters"
    description = (
        "在在线表单列表页，根据用户描述生成结构化筛选条件。"
        "会触发前端应用筛选并刷新列表，不会修改数据。"
        "请先调用 get_form_runtime_meta 确认可筛字段，再调用本工具。"
    )
    parameters = {
        "type": "object",
        "properties": {
            "form_code": {
                "type": "string",
                "description": "表单编码，默认取当前页面",
            },
            "view_id": {
                "type": "string",
                "description": "当前视图 ID，默认取页面上下文",
            },
            "filters": {
                "type": "array",
                "description": "筛选条件列表",
                "items": {
                    "type": "object",
                    "properties": {
                        "field": {"type": "string"},
                        "op": {
                            "type": "string",
                            "description": "eq/like/in/gte/lte/range",
                        },
                        "value": {
                            "description": "筛选值；range 用二元数组",
                        },
                    },
                    "required": ["field", "op", "value"],
                },
            },
            "summary": {
                "type": "string",
                "description": "给人看的筛选摘要，例如「状态=待处理」",
            },
        },
        "required": ["filters"],
    }

    async def execute(
        self, args: Dict[str, Any], ctx: AssistantContext
    ) -> Dict[str, Any]:
        page = ctx.page_context or {}
        form_code = str(args.get("form_code") or _page_form_code(page) or "").strip()
        if not form_code:
            return {"ok": False, "error": "missing_form_code"}

        mode = str(page.get("mode") or "").strip().lower()
        view_type = str(page.get("view_type") or "").strip().lower()
        page_type = str(page.get("page_type") or "").strip().lower()
        if mode in ("add", "edit", "view"):
            return {
                "ok": False,
                "error": "not_list_view",
                "message": "当前不是列表视图，无法应用列表筛选",
                "mode": mode,
            }
        if view_type and view_type != "list":
            return {
                "ok": False,
                "error": "not_list_view",
                "message": f"当前视图类型为 {view_type}，仅列表视图支持筛选",
                "view_type": view_type,
            }

        meta_tool = GetFormRuntimeMetaTool()
        meta = await meta_tool.execute({"form_code": form_code}, ctx)
        if not meta.get("ok"):
            return meta

        meta_view_type = str((meta.get("view") or {}).get("type") or "").strip().lower()
        # mode/view_type 皆空时：用 meta 视图类型兜底；在线表单运行页默认按 list 处理
        if mode != "list" and view_type != "list":
            if meta_view_type and meta_view_type != "list":
                return {
                    "ok": False,
                    "error": "not_list_view",
                    "message": f"当前视图类型为 {meta_view_type}，仅列表视图支持筛选",
                    "view_type": meta_view_type,
                }
            if page_type != "online_form_runtime" and not meta_view_type:
                return {
                    "ok": False,
                    "error": "not_list_view",
                    "message": "无法确认当前为列表视图，请在列表页再试",
                    "mode": mode or None,
                    "view_type": view_type or None,
                }

        allowed = {
            str(f.get("field")): str(f.get("op") or "like").lower()
            for f in (meta.get("filterable_fields") or [])
            if f.get("field")
        }
        if not allowed:
            allowed = {
                str(f.get("field")): "like"
                for f in (meta.get("fields") or [])
                if f.get("field")
            }
        allowed_fields = set(allowed.keys())
        raw_filters = args.get("filters") or []
        if not isinstance(raw_filters, list) or not raw_filters:
            return {"ok": False, "error": "empty_filters"}

        normalized: List[Dict[str, Any]] = []
        rejected: List[str] = []
        for item in raw_filters:
            if not isinstance(item, dict):
                continue
            field = str(item.get("field") or "").strip()
            op = str(item.get("op") or "like").strip().lower()
            if not field:
                continue
            if allowed_fields and field not in allowed_fields:
                rejected.append(field)
                continue
            field_op = allowed.get(field) or "like"
            # 对齐列表查询字段类型，避免 range/标量错配导致静默无效
            if field_op == "range":
                op = "range"
                value = item.get("value")
                if not isinstance(value, list) or len(value) < 2:
                    rejected.append(field)
                    continue
            elif field_op in ("in",):
                op = "in"
                value = item.get("value")
                if not isinstance(value, list):
                    value = [value] if value is not None else []
            elif op in ("gte", "lte", "range") and field_op not in (
                "range",
                "gte",
                "lte",
            ):
                op = field_op if field_op in ALLOWED_OPS else "like"
                value = item.get("value")
                if isinstance(value, list):
                    value = value[0] if value else None
            else:
                if op not in ALLOWED_OPS:
                    op = field_op if field_op in ALLOWED_OPS else "like"
                value = item.get("value")
            normalized.append(
                {
                    "field": field,
                    "op": op,
                    "value": value,
                }
            )

        if not normalized:
            return {
                "ok": False,
                "error": "no_valid_filters",
                "rejected_fields": rejected,
                "allowed_fields": sorted(allowed_fields),
            }

        view_id = str(
            args.get("view_id")
            or page.get("view_id")
            or page.get("viewId")
            or (meta.get("view") or {}).get("id")
            or ""
        ).strip()

        summary = str(args.get("summary") or "").strip()
        if not summary:
            summary = "、".join(
                f"{f['field']} {f['op']} {f['value']}" for f in normalized[:5]
            )

        return {
            "ok": True,
            "client_action": "apply_list_filters",
            "form_code": form_code,
            "view_id": view_id or None,
            "filters": normalized,
            "summary": summary,
            "rejected_fields": rejected,
            "message": "已生成列表筛选，前端将自动应用",
        }
