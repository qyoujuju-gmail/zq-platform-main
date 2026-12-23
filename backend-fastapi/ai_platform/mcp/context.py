"""从请求上下文构造 MCP 调用上下文。"""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from ai_platform.mcp.protocol import McpCallContext
from utils.context import get_current_user_info_from_context, set_current_user_context


def build_call_context(db: AsyncSession) -> McpCallContext:
    info = get_current_user_info_from_context() or {}
    user_id = info.get("user_id") or ""
    if not user_id:
        raise PermissionError("未登录")
    role_ids = list(info.get("role_ids") or [])
    ctx = McpCallContext(
        user_id=user_id,
        db=db,
        is_superuser=bool(info.get("is_superuser")),
        role_ids=role_ids,
        dept_id=info.get("dept_id"),
        username=info.get("username") or "",
    )
    # 下游 BaseService / 知识库仍读 contextvar，这里再写一次避免 SDK 子任务丢上下文。
    set_current_user_context(
        user_id=ctx.user_id,
        role_id=role_ids[0] if role_ids else None,
        role_ids=role_ids,
        dept_id=ctx.dept_id,
        is_superuser=ctx.is_superuser,
        username=ctx.username,
    )
    return ctx
