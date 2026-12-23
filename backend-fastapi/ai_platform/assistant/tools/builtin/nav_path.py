"""
子应用菜单导航路径

菜单在库中存字面量 path（如 /form-render/xxx），子应用运行时路由为
/app/{code}{path} 或 /app-dev/{code}{path}。助手返回/跳转必须带上应用前缀，
否则从主应用点进去会 404。
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.application.model import Application
from core.menu.model import Menu
from online_dev.form_manager.model import FormMeta


def app_code_from_page(page: Dict[str, Any] | None) -> str:
    prefix = app_prefix_from_page(page)
    if not prefix:
        return ""
    return prefix.rsplit("/", 1)[-1]


def app_prefix_from_page(page: Dict[str, Any] | None) -> str:
    """从当前页路径提取 /app/{code} 或 /app-dev/{code}。"""
    raw = str((page or {}).get("page_path") or (page or {}).get("path") or "")
    current = raw.split("#", 1)[0].split("?", 1)[0].rstrip("/") or "/"
    for prefix in ("/app-dev/", "/app/"):
        if current.startswith(prefix):
            rest = current[len(prefix) :]
            code = rest.split("/", 1)[0]
            if code and code not in (".", "..") and "/" not in code:
                return f"{prefix.rstrip('/')}/{code}"
    return ""


def build_navigate_path(
    literal_path: str,
    *,
    app_code: Optional[str] = None,
    page: Optional[Dict[str, Any]] = None,
) -> str:
    """把菜单字面量 path 转成前端可跳转路径。"""
    path = (literal_path or "").strip()
    if not path or path == "/":
        return path
    if path.startswith("/app/") or path.startswith("/app-dev/"):
        return path
    if not path.startswith("/"):
        path = f"/{path}"

    current_prefix = app_prefix_from_page(page)
    current_code = app_code_from_page(page)
    code = (app_code or "").strip()

    if code:
        if current_code == code and current_prefix:
            return f"{current_prefix}{path}"
        return f"/app/{code}{path}"

    if current_prefix:
        return f"{current_prefix}{path}"
    return path


def pick_app_code(
    app_codes: Iterable[Optional[str]],
    *,
    current_code: str = "",
) -> Optional[str]:
    """多个菜单同 path 时选出应用编码。"""
    raw = list(app_codes)
    unique: List[str] = []
    for code in raw:
        text = (code or "").strip()
        if text and text not in unique:
            unique.append(text)
    has_unscoped = any(not (c or "").strip() for c in raw)

    current = (current_code or "").strip()
    if current:
        if current in unique:
            return current
        if has_unscoped:
            return current

    if len(unique) == 1:
        return unique[0]
    if not unique:
        return current or None
    return unique[0]


async def load_applications_by_ids(
    db: AsyncSession, application_ids: Iterable[str]
) -> Dict[str, Application]:
    ids = [i for i in {str(x).strip() for x in application_ids} if i]
    if not ids:
        return {}
    result = await db.execute(
        select(Application).where(
            Application.id.in_(ids),
            Application.is_deleted == False,  # noqa: E712
        )
    )
    return {app.id: app for app in result.scalars().all()}


async def resolve_app_code_for_form(
    db: AsyncSession, form_code: str
) -> Optional[str]:
    code = (form_code or "").strip()
    if not code:
        return None
    result = await db.execute(
        select(FormMeta.application_id).where(
            FormMeta.code == code,
            FormMeta.is_deleted == False,  # noqa: E712
        )
    )
    application_id = result.scalar_one_or_none()
    if not application_id:
        return None
    apps = await load_applications_by_ids(db, [application_id])
    app = apps.get(application_id)
    return (app.code or "").strip() or None if app else None


async def resolve_app_code_for_menu_path(
    db: AsyncSession,
    literal_path: str,
    *,
    current_code: str = "",
) -> Optional[str]:
    path = (literal_path or "").strip()
    if not path or path == "/":
        return None
    result = await db.execute(
        select(Menu).where(
            Menu.path == path,
            Menu.is_deleted == False,  # noqa: E712
        )
    )
    menus = list(result.scalars().all())
    if not menus:
        return None
    app_ids = [m.application_id for m in menus if m.application_id]
    apps = await load_applications_by_ids(db, app_ids)
    codes: List[Optional[str]] = []
    for menu in menus:
        if menu.application_id:
            app = apps.get(menu.application_id)
            codes.append((app.code or "").strip() if app else None)
        else:
            codes.append(None)
    return pick_app_code(codes, current_code=current_code)
