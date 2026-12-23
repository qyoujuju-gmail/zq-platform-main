"""open_page：前端直接打开菜单/页面/表单记录"""
from __future__ import annotations

import re
from typing import Any, Dict, Set, Tuple
from urllib.parse import unquote, urlparse

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from ai_platform.assistant.protocol import AssistantContext
from ai_platform.assistant.tools.base import BaseAssistantTool
from ai_platform.assistant.tools.builtin.get_form_runtime_meta import (
    GetFormRuntimeMetaTool,
    _load_user,
    _page_form_code,
    resolve_form_permissions,
)
from ai_platform.assistant.tools.builtin.nav_path import (
    app_code_from_page,
    app_prefix_from_page,
    build_navigate_path,
    resolve_app_code_for_form,
    resolve_app_code_for_menu_path,
)
from core.menu.model import Menu
from core.role.model import Role
from core.user.model import User

ALLOWED_FORM_MODES = {"list", "view", "edit", "add"}

# 必须整路径匹配，避免 /evil/form-render/xxx 被误识别为表单页
_FORM_PATH_RE = re.compile(
    r"^/(?:app(?:-dev)?/[^/]+/)?"
    r"(?:form-render|form-layout)/([^/]+)"
    r"(?:/(add|edit|view)(?:/([^/]+))?|/v/([^/]+))?$"
)

def _fully_unquote(value: str) -> str:
    """反复 URL 解码，防止 %252e%252e 等双重编码绕过。"""
    raw = value or ""
    for _ in range(8):
        try:
            nxt = unquote(raw)
        except Exception:  # noqa: BLE001
            return ""
        if nxt == raw:
            return raw
        raw = nxt
    return raw


def _is_safe_segment(value: str, *, max_len: int = 128) -> bool:
    raw = (value or "").strip()
    if not raw or len(raw) > max_len:
        return False
    if raw in (".", ".."):
        return False
    if any(ch in raw for ch in ("/", "\\", "#", "?", "%", "\0", "\n", "\r")):
        return False
    if ".." in raw:
        return False
    return True


def _normalize_path(path: str) -> str:
    raw = _fully_unquote((path or "").strip())
    if not raw:
        return ""
    if any(ch in raw for ch in ("\0", "\n", "\r")):
        return ""
    parsed = urlparse(raw)
    if parsed.scheme or parsed.netloc or raw.startswith("//"):
        return ""
    if "\\" in raw:
        return ""
    if not raw.startswith("/"):
        raw = f"/{raw}"
    path_only = raw.split("#", 1)[0].split("?", 1)[0]
    while "//" in path_only:
        path_only = path_only.replace("//", "/")
    normalized = path_only.rstrip("/") or "/"
    for seg in normalized.split("/"):
        if not seg:
            continue
        if seg in (".", "..") or ".." in seg or "%" in seg:
            return ""
    return normalized


def _app_prefix_from_page(page: Dict[str, Any]) -> str:
    """从当前页路径提取 /app/{code} 或 /app-dev/{code} 前缀。"""
    return app_prefix_from_page(page)


def _with_app_prefix(path: str, page: Dict[str, Any]) -> str:
    """仅按当前页补前缀（无菜单归属信息时的兜底）。"""
    return build_navigate_path(path, page=page)


async def _resolve_navigate_path(
    path: str,
    page: Dict[str, Any],
    ctx: AssistantContext,
    *,
    form_code: str = "",
) -> str:
    """补齐子应用前缀：优先表单/菜单归属，其次当前页上下文。"""
    if not path or path == "/":
        return path
    if path.startswith("/app/") or path.startswith("/app-dev/"):
        return path

    app_code = ""
    if form_code:
        app_code = (await resolve_app_code_for_form(ctx.db, form_code)) or ""
    if not app_code:
        app_code = (
            await resolve_app_code_for_menu_path(
                ctx.db,
                path,
                current_code=app_code_from_page(page),
            )
        ) or ""
    return build_navigate_path(path, app_code=app_code or None, page=page)


def _strip_app_prefix(path: str) -> str:
    for prefix in ("/app-dev/", "/app/"):
        if path.startswith(prefix):
            rest = path[len(prefix) :]
            code, _, tail = rest.partition("/")
            if code and tail:
                return "/" + tail
            break
    return path


def _is_same_page(current: str, target: str, page: Dict[str, Any]) -> bool:
    if not current or not target:
        return False
    if current == target:
        return True
    prefix = _app_prefix_from_page(page)
    if not prefix:
        return False
    # 当前页带前缀、目标为菜单字面量（无前缀）
    if not target.startswith("/app/") and not target.startswith("/app-dev/"):
        if f"{prefix}{target}" == current:
            return True
    # 目标带前缀、当前页上下文偶发无前缀
    if not current.startswith("/app/") and not current.startswith("/app-dev/"):
        if f"{prefix}{current}" == target:
            return True
    return False


def _build_form_path(
    *,
    form_code: str,
    mode: str,
    record_id: str = "",
    view_id: str = "",
    page: Dict[str, Any],
    app_code: str = "",
) -> str:
    if not _is_safe_segment(form_code):
        return ""
    prefix = _app_prefix_from_page(page)
    current_code = app_code_from_page(page)
    if app_code and current_code != app_code:
        prefix = f"/app/{app_code}"
    elif app_code and not prefix:
        prefix = f"/app/{app_code}"
    base = f"{prefix}/form-render/{form_code}" if prefix else f"/form-render/{form_code}"
    mode = mode.lower()
    if mode == "list":
        if view_id:
            if not _is_safe_segment(view_id):
                return ""
            return f"{base}/v/{view_id}"
        return base
    if mode == "add":
        return f"{base}/add"
    if mode in ("view", "edit"):
        if not record_id or not _is_safe_segment(record_id, max_len=128):
            return ""
        return f"{base}/{mode}/{record_id}"
    return ""


def _parse_form_from_path(path: str) -> Dict[str, str]:
    m = _FORM_PATH_RE.fullmatch(path or "")
    if not m:
        return {}
    form_code = m.group(1) or ""
    if not _is_safe_segment(form_code):
        return {}
    if m.group(2):
        record_id = m.group(3) or ""
        if record_id and not _is_safe_segment(record_id, max_len=128):
            return {}
        return {
            "form_code": form_code,
            "mode": m.group(2),
            "record_id": record_id,
        }
    if m.group(4):
        view_id = m.group(4)
        if not _is_safe_segment(view_id):
            return {}
        return {"form_code": form_code, "mode": "list", "view_id": view_id}
    return {"form_code": form_code, "mode": "list"}


async def _load_user_menu_paths(ctx: AssistantContext, user: User) -> Set[str]:
    if getattr(user, "is_superuser", False):
        result = await ctx.db.execute(
            select(Menu).where(Menu.is_deleted == False)  # noqa: E712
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

    paths: Set[str] = set()
    for menu in menus:
        p = _normalize_path(menu.path or "")
        if p and p != "/":
            paths.add(p)
    return paths


def _path_allowed(target: str, allowed: Set[str], *, is_superuser: bool) -> bool:
    """仅校验菜单可见性；表单动态路由不走此函数。"""
    if is_superuser:
        return True
    if not target or target == "/":
        return False

    candidates = {target, _strip_app_prefix(target)}

    for candidate in candidates:
        if not candidate or candidate == "/":
            continue
        if candidate in allowed:
            return True
        for p in allowed:
            prefix = p.rstrip("/") + "/"
            # 要求菜单 path 至少 2 段有意义，避免过短前缀误放行
            if len(p.rstrip("/")) >= 2 and candidate.startswith(prefix):
                return True
    return False


def _resolve_view_id(
    *,
    args: Dict[str, Any],
    page: Dict[str, Any],
    form_code: str,
    mode: str,
) -> str:
    """仅当目标表单与当前页一致时，才继承页面 view_id。"""
    explicit = str(args.get("view_id") or "").strip()
    if explicit:
        return explicit if _is_safe_segment(explicit) else ""
    if mode != "list" or not form_code:
        return ""
    page_form = _page_form_code(page)
    if not page_form or page_form != form_code:
        return ""
    inherited = str(page.get("view_id") or page.get("viewId") or "").strip()
    return inherited if _is_safe_segment(inherited) else ""


class OpenPageTool(BaseAssistantTool):
    name = "open_page"
    description = (
        "在前端直接打开/跳转到指定菜单、页面或表单记录，无需用户手动复制路径。"
        "用户说「打开xxx」「去xxx」「跳转到xxx」「打开这条详情/编辑」时调用。"
        "打开菜单：先 search_menus 拿到 path，再传 path 调用本工具；"
        "子应用菜单 path 可能已带 /app/{应用编码}，必须原样传入。"
        "打开表单列表/详情/编辑/新增：可传 form_code + mode（list/view/edit/add），"
        "view/edit 必须带 record_id。"
        "不要编造 path；无权限时如实说明。"
    )
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "要打开的站内路径（优先）。例如 /system/user",
            },
            "form_code": {
                "type": "string",
                "description": "表单编码；与 mode 一起用时可省略 path",
            },
            "mode": {
                "type": "string",
                "description": "list / view / edit / add，配合 form_code",
            },
            "record_id": {
                "type": "string",
                "description": "view/edit 时的记录 ID",
            },
            "view_id": {
                "type": "string",
                "description": "可选：列表视图 ID",
            },
            "title": {
                "type": "string",
                "description": "页面标题（用于反馈）",
            },
            "summary": {
                "type": "string",
                "description": "给人看的摘要，例如「打开系统配置」",
            },
        },
        "required": [],
    }

    async def _ensure_form_access(
        self,
        ctx: AssistantContext,
        *,
        form_code: str,
        form_mode: str,
        user: User,
    ) -> Tuple[bool, Dict[str, Any]]:
        perms = await resolve_form_permissions(ctx, form_code, user)
        if form_mode == "add":
            if not perms.get("add"):
                return False, {
                    "ok": False,
                    "error": "forbidden",
                    "message": "没有新增权限",
                    "permissions": perms,
                }
        elif form_mode == "edit":
            if not perms.get("edit"):
                return False, {
                    "ok": False,
                    "error": "forbidden",
                    "message": "没有编辑权限",
                    "permissions": perms,
                }
        elif not perms.get("view"):
            return False, {
                "ok": False,
                "error": "forbidden",
                "message": "没有查看权限",
                "permissions": perms,
            }

        meta = await GetFormRuntimeMetaTool().execute({"form_code": form_code}, ctx)
        if not meta.get("ok"):
            return False, meta
        return True, meta

    async def execute(
        self, args: Dict[str, Any], ctx: AssistantContext
    ) -> Dict[str, Any]:
        page = ctx.page_context or {}
        raw_path_arg = str(args.get("path") or "").strip()
        explicit_path = _normalize_path(raw_path_arg)
        if raw_path_arg and not explicit_path:
            return {
                "ok": False,
                "error": "invalid_path",
                "message": "无效或不允许的跳转路径（仅支持站内路径）",
            }

        # LLM 偶尔把 record_id 以 number 返回
        raw_record = args.get("record_id")
        if raw_record is None:
            record_id = ""
        else:
            record_id = str(raw_record).strip()

        form_code_arg = str(args.get("form_code") or "").strip()
        mode = str(args.get("mode") or "").strip().lower()
        title = str(args.get("title") or "").strip()
        summary = str(args.get("summary") or "").strip()

        if form_code_arg and not _is_safe_segment(form_code_arg):
            return {
                "ok": False,
                "error": "invalid_form_code",
                "message": "form_code 含非法字符",
            }
        if record_id and not _is_safe_segment(record_id, max_len=128):
            return {
                "ok": False,
                "error": "invalid_record_id",
                "message": "record_id 含非法字符",
            }

        path = explicit_path
        form_code = form_code_arg
        built_from_form = False

        if not path:
            form_code = form_code_arg or _page_form_code(page)
            if form_code and not _is_safe_segment(form_code):
                return {
                    "ok": False,
                    "error": "invalid_form_code",
                    "message": "form_code 含非法字符",
                }
            if form_code and mode:
                if mode not in ALLOWED_FORM_MODES:
                    return {
                        "ok": False,
                        "error": "invalid_mode",
                        "message": (
                            f"mode 仅支持 {', '.join(sorted(ALLOWED_FORM_MODES))}"
                        ),
                    }
                if mode in ("view", "edit") and not record_id:
                    return {
                        "ok": False,
                        "error": "missing_record_id",
                        "message": "打开详情/编辑需要 record_id",
                    }
                view_id = _resolve_view_id(
                    args=args, page=page, form_code=form_code, mode=mode
                )
                form_app_code = (
                    await resolve_app_code_for_form(ctx.db, form_code)
                ) or ""
                path = _build_form_path(
                    form_code=form_code,
                    mode=mode,
                    record_id=record_id,
                    view_id=view_id,
                    page=page,
                    app_code=form_app_code,
                )
                built_from_form = True
                if not path:
                    return {"ok": False, "error": "build_path_failed"}
            else:
                return {
                    "ok": False,
                    "error": "missing_path",
                    "message": "请提供 path，或 form_code + mode",
                }
        else:
            parsed_hint = _parse_form_from_path(path)
            path = await _resolve_navigate_path(
                path,
                page,
                ctx,
                form_code=form_code_arg or parsed_hint.get("form_code") or "",
            )

        path = _normalize_path(path)
        if not path or path == "/":
            return {
                "ok": False,
                "error": "invalid_path",
                "message": "无效的跳转路径",
            }

        current = _normalize_path(str(page.get("page_path") or page.get("path") or ""))
        if _is_same_page(current, path, page):
            return {
                "ok": True,
                "skipped": True,
                "reason": "already_on_page",
                "path": path,
                "message": "当前已在该页面，无需跳转",
            }

        user = await _load_user(ctx)
        if not user:
            return {"ok": False, "error": "user_not_found"}

        parsed_form = _parse_form_from_path(path)
        is_form_target = bool(parsed_form.get("form_code")) or built_from_form

        # 安全：仅当目标确为表单路由时走表单权限；不可用「当前页 form_code + mode」绕过菜单校验
        form_mode = ""
        if is_form_target:
            check_form = parsed_form.get("form_code") or form_code
            form_mode = parsed_form.get("mode") or mode or "list"
            if parsed_form.get("record_id") and not record_id:
                record_id = parsed_form["record_id"]
            if not check_form:
                return {
                    "ok": False,
                    "error": "invalid_form_path",
                    "message": "无法从表单路径解析 form_code",
                    "path": path,
                }
            if form_mode in ("view", "edit") and not record_id:
                return {
                    "ok": False,
                    "error": "missing_record_id",
                    "message": "打开详情/编辑需要 record_id",
                    "path": path,
                }

            ok, meta_or_err = await self._ensure_form_access(
                ctx, form_code=check_form, form_mode=form_mode, user=user
            )
            if not ok:
                return meta_or_err
            form_code = check_form
            if not title:
                form_info = (
                    meta_or_err.get("form")
                    if isinstance(meta_or_err.get("form"), dict)
                    else {}
                )
                title = str(form_info.get("name") or check_form)
        else:
            allowed = await _load_user_menu_paths(ctx, user)
            is_super = bool(getattr(user, "is_superuser", False))
            if not _path_allowed(path, allowed, is_superuser=is_super):
                return {
                    "ok": False,
                    "error": "forbidden",
                    "message": "没有该菜单/页面的访问权限，或路径不在可见菜单中",
                    "path": path,
                }

        if not summary:
            if title:
                summary = f"打开「{title}」"
            elif form_mode == "view" and record_id:
                summary = f"打开记录详情 {record_id}"
            elif form_mode == "edit" and record_id:
                summary = f"打开记录编辑 {record_id}"
            else:
                summary = f"打开 {path}"

        payload: Dict[str, Any] = {
            "ok": True,
            "client_action": "navigate",
            "path": path,
            "summary": summary,
            "message": "将自动打开目标页面",
        }
        if title:
            payload["title"] = title
        if is_form_target and form_code:
            payload["form_code"] = form_code
        if form_mode:
            payload["mode"] = form_mode
        if record_id:
            payload["record_id"] = record_id
        return payload
