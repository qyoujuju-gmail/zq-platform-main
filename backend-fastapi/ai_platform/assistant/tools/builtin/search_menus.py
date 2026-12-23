"""search_menus 工具：搜索当前用户可见菜单"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from ai_platform.assistant.protocol import AssistantContext
from ai_platform.assistant.tools.base import BaseAssistantTool
from ai_platform.assistant.tools.builtin.nav_path import (
    build_navigate_path,
    load_applications_by_ids,
)
from core.application.model import Application
from core.menu.model import Menu
from core.role.model import Role
from core.user.model import User


def _flatten_menus(
    menus: List[Menu],
    *,
    apps: Optional[Dict[str, Application]] = None,
    page: Optional[Dict[str, Any]] = None,
) -> List[dict]:
    apps = apps or {}
    items = []
    for menu in menus:
        if getattr(menu, "is_deleted", False):
            continue
        literal_path = (menu.path or "").strip()
        title = (menu.title or menu.name or "").strip()
        # 仅返回站内路径，外链/空路径不可被 open_page 打开
        if not literal_path.startswith("/") or literal_path.startswith("//"):
            continue
        if "://" in literal_path:
            continue
        menu_type = getattr(menu, "type", "") or ""
        if menu_type in ("external", "link"):
            continue
        if not (literal_path and title):
            continue

        app = apps.get(menu.application_id) if menu.application_id else None
        app_code = (app.code or "").strip() if app else ""
        path = build_navigate_path(literal_path, app_code=app_code or None, page=page)
        item = {
            "id": menu.id,
            "title": title,
            "name": menu.name,
            "path": path,
            "icon": menu.icon or "",
            "menu_type": menu_type,
            "hide_in_menu": bool(getattr(menu, "hideInMenu", False)),
        }
        if app_code:
            item["app_code"] = app_code
            item["app_name"] = (app.name or "").strip() if app else ""
            if path != literal_path:
                item["literal_path"] = literal_path
        items.append(item)
    return items


def _filter_by_keyword(items: List[dict], keyword: str, limit: int) -> List[dict]:
    kw = (keyword or "").strip().lower()
    if not kw:
        return items[:limit]
    matched = [
        i
        for i in items
        if kw in (i.get("title") or "").lower()
        or kw in (i.get("name") or "").lower()
        or kw in (i.get("path") or "").lower()
        or kw in (i.get("literal_path") or "").lower()
        or kw in (i.get("app_name") or "").lower()
        or kw in (i.get("app_code") or "").lower()
    ]
    return matched[:limit]


class SearchMenusTool(BaseAssistantTool):
    name = "search_menus"
    description = (
        "按关键字搜索当前用户有权限访问的菜单，返回 title/path。"
        "子应用菜单的 path 已带 /app/{应用编码} 前缀，必须原样使用，不要去掉前缀。"
        "若用户要直接打开某功能，拿到 path 后应再调用 open_page，"
        "不要只把路径告诉用户。"
        "若一次返回多个候选项供选择：在最终回答里写成 Markdown 链接 [title](/path)，"
        "例如 [车辆管理](/app/crm/form-render/cheliang)；仍不要编造 path。"
    )
    parameters = {
        "type": "object",
        "properties": {
            "keyword": {
                "type": "string",
                "description": "搜索关键字（菜单标题、名称或路径）",
            },
            "limit": {
                "type": "integer",
                "description": "最多返回条数，默认 10",
                "default": 10,
            },
        },
        "required": ["keyword"],
    }

    async def execute(
        self, args: Dict[str, Any], ctx: AssistantContext
    ) -> Dict[str, Any]:
        keyword = str(args.get("keyword") or "")
        limit = int(args.get("limit") or 10)
        limit = max(1, min(limit, 30))

        user_result = await ctx.db.execute(
            select(User).where(
                User.id == ctx.user_id,
                User.is_deleted == False,  # noqa: E712
            )
        )
        user = user_result.scalar_one_or_none()
        if not user:
            return {"ok": False, "error": "user_not_found", "items": []}

        if getattr(user, "is_superuser", False):
            result = await ctx.db.execute(
                select(Menu).where(
                    Menu.is_deleted == False,  # noqa: E712
                )
            )
            menus = list(result.scalars().all())
        else:
            from core.user.service import UserService

            role_ids = await UserService.get_user_role_ids(ctx.db, user.id)
            menus_dict: Dict[str, Menu] = {}
            for role_id in role_ids:
                role_result = await ctx.db.execute(
                    select(Role)
                    .options(selectinload(Role.menus))
                    .where(
                        Role.id == role_id,
                        Role.status == True,  # noqa: E712
                        Role.is_deleted == False,  # noqa: E712
                    )
                )
                role = role_result.scalar_one_or_none()
                if role and role.menus:
                    for menu in role.menus:
                        if not getattr(menu, "is_deleted", False):
                            menus_dict[menu.id] = menu
            menus = list(menus_dict.values())

        app_ids = [m.application_id for m in menus if getattr(m, "application_id", None)]
        apps = await load_applications_by_ids(ctx.db, app_ids)
        items = _filter_by_keyword(
            _flatten_menus(menus, apps=apps, page=ctx.page_context or {}),
            keyword,
            limit,
        )
        return {"ok": True, "keyword": keyword, "count": len(items), "items": items}
