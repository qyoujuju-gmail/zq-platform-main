"""get_current_user 工具"""
from __future__ import annotations

from typing import Any, Dict

from sqlalchemy import select

from ai_platform.assistant.protocol import AssistantContext
from ai_platform.assistant.tools.base import BaseAssistantTool
from core.user.model import User


class GetCurrentUserTool(BaseAssistantTool):
    name = "get_current_user"
    description = "获取当前登录用户的基本信息（姓名、用户名、是否超管等）"
    parameters = {
        "type": "object",
        "properties": {},
        "required": [],
    }

    async def execute(
        self, args: Dict[str, Any], ctx: AssistantContext
    ) -> Dict[str, Any]:
        result = await ctx.db.execute(
            select(User).where(
                User.id == ctx.user_id,
                User.is_deleted == False,  # noqa: E712
            )
        )
        user = result.scalar_one_or_none()
        if not user:
            return {"ok": False, "error": "user_not_found"}
        return {
            "ok": True,
            "id": user.id,
            "username": user.username,
            "name": getattr(user, "name", None) or user.username,
            "email": getattr(user, "email", None) or "",
            "is_superuser": bool(getattr(user, "is_superuser", False)),
        }
