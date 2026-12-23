"""describe_page 工具"""
from __future__ import annotations

from typing import Any, Dict

from ai_platform.assistant.protocol import AssistantContext
from ai_platform.assistant.tools.base import BaseAssistantTool


class DescribePageTool(BaseAssistantTool):
    name = "describe_page"
    description = (
        "读取并整理用户当前所在页面的上下文（路径、标题、应用、表单运行态等），"
        "用于结合页面回答问题。若是在线表单页，还需再调用 get_form_runtime_meta。"
    )
    parameters = {
        "type": "object",
        "properties": {},
        "required": [],
    }

    async def execute(
        self, args: Dict[str, Any], ctx: AssistantContext
    ) -> Dict[str, Any]:
        page = ctx.page_context or {}
        return {
            "ok": True,
            "page_path": page.get("page_path") or page.get("path") or "",
            "page_title": page.get("page_title") or page.get("title") or "",
            "menu_name": page.get("menu_name") or "",
            "application_id": page.get("application_id") or page.get("appId") or "",
            "page_type": page.get("page_type") or "",
            "form_code": page.get("form_code") or page.get("formCode") or "",
            "form_name": page.get("form_name") or "",
            "view_id": page.get("view_id") or page.get("viewId") or "",
            "view_type": page.get("view_type") or "",
            "view_name": page.get("view_name") or "",
            "mode": page.get("mode") or "",
            "record_id": page.get("record_id") or page.get("recordId") or "",
            "permissions": page.get("permissions") or {},
            "raw": page,
        }
