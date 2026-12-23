#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""表单公开分享填写服务（免登录 Token 通道）"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Set, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db_dialect import parse_json_value
from online_dev.form_data_manager.form_view_submit import FormViewSubmitError
from online_dev.form_data_manager.service import FormDataService
from online_dev.form_manager.model import FormMeta
from online_dev.form_manager.views_config import normalize_views_config

logger = logging.getLogger(__name__)

PUBLIC_SUBMIT_CLIENT_HEADER = "X-Form-Client-Id"
PUBLIC_SUBMIT_REDIS_PREFIX = "form_public_submit"
# 浏览器限一次记录保留 1 年
PUBLIC_SUBMIT_TTL_SECONDS = 365 * 24 * 3600


class FormPublicShareError(Exception):
    def __init__(self, message: str, code: str = "INVALID_SHARE", status_code: int = 400):
        super().__init__(message)
        self.code = code
        self.status_code = status_code


def _as_dict(value: Any) -> Dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _collect_field_names(items: Any, out: Optional[Set[str]] = None) -> Set[str]:
    """从 form_config.items 递归收集可写字段名"""
    result = out if out is not None else set()
    if not isinstance(items, list):
        return result
    for item in items:
        if not isinstance(item, dict):
            continue
        field = item.get("field") or item.get("vModel") or item.get("prop")
        if isinstance(field, str) and field.strip():
            result.add(field.strip())
        children = item.get("children") or item.get("columns") or item.get("list")
        if isinstance(children, list):
            _collect_field_names(children, result)
        # 栅格/标签页等嵌套
        for key in ("trs", "tds", "tabs", "items"):
            nested = item.get(key)
            if isinstance(nested, list):
                _collect_field_names(nested, result)
            elif isinstance(nested, dict):
                for value in nested.values():
                    if isinstance(value, list):
                        _collect_field_names(value, result)
    return result


def _normalize_sub_tables_by_table_name(
    sub_tables_payload: Dict[str, Any],
    sub_tables: list,
) -> Dict[str, Any]:
    """将子表 payload 的 key（table_name 或 alias）统一为 table_name。"""
    by_table_name = {
        s.table_name: s
        for s in sub_tables
        if getattr(s, "table_name", None)
    }
    by_alias = {
        s.alias: s
        for s in sub_tables
        if getattr(s, "alias", None)
    }
    normalized: Dict[str, Any] = {}
    for key, rows in sub_tables_payload.items():
        if not isinstance(rows, list):
            continue
        sub = by_table_name.get(key) or by_alias.get(key)
        if not sub or not sub.table_name:
            continue
        # 同表重复 key 时合并（极少见）
        existing = normalized.get(sub.table_name)
        if isinstance(existing, list):
            normalized[sub.table_name] = existing + rows
        else:
            normalized[sub.table_name] = rows
    return normalized


def _filter_payload_by_fields(
    payload: Dict[str, Any],
    allowed_fields: Set[str],
    sub_tables: list,
) -> Dict[str, Any]:
    main = _as_dict(payload.get("main"))
    filtered_main = {
        k: v
        for k, v in main.items()
        if k in allowed_fields and not str(k).startswith("sys_") and k != "id"
    }

    # 子表字段以表结构过滤为准（FormDataService）；此处仅剥离系统字段并规范化 key
    raw_subs = _normalize_sub_tables_by_table_name(
        _as_dict(payload.get("sub_tables")),
        sub_tables,
    )
    filtered_subs: Dict[str, Any] = {}
    for table_name, rows in raw_subs.items():
        filtered_rows = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            cleaned = {
                k: v
                for k, v in row.items()
                if k != "id"
                and k not in ("_id", "_isEditing")
                and not str(k).startswith("sys_")
            }
            filtered_rows.append(cleaned)
        filtered_subs[table_name] = filtered_rows

    return {"main": filtered_main, "sub_tables": filtered_subs}


def _strip_client_system_fields(payload: Dict[str, Any]) -> Dict[str, Any]:
    """公开提交：剥离客户端伪造的系统字段"""
    main = dict(_as_dict(payload.get("main")))
    for key in list(main.keys()):
        if key == "id" or str(key).startswith("sys_"):
            main.pop(key, None)
    raw_subs = _as_dict(payload.get("sub_tables"))
    cleaned_subs: Dict[str, Any] = {}
    for alias, rows in raw_subs.items():
        if not isinstance(rows, list):
            continue
        cleaned_rows = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            cleaned = {
                k: v
                for k, v in row.items()
                if k != "id" and not str(k).startswith("sys_")
            }
            cleaned_rows.append(cleaned)
        cleaned_subs[alias] = cleaned_rows
    return {"main": main, "sub_tables": cleaned_subs}


def _get_view_share_expire_mode(view: Dict[str, Any]) -> str:
    config = _as_dict(view.get("config"))
    mode = config.get("shareExpireMode") or "never"
    return mode if mode in ("never", "fixed") else "never"


def _parse_share_expires_at(value: Any) -> Optional[datetime]:
    if not value or not isinstance(value, str):
        return None
    raw = value.strip()
    if not raw:
        return None
    try:
        if raw.endswith("Z"):
            raw = f"{raw[:-1]}+00:00"
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None


def _ensure_share_link_active(config: Dict[str, Any]) -> None:
    """限时分享：校验截止时间有效且未过期。"""
    if _get_view_share_expire_mode({"config": config}) != "fixed":
        return
    expires_at = _parse_share_expires_at(config.get("shareExpiresAt"))
    if not expires_at:
        raise FormPublicShareError(
            "分享链接不存在或已失效",
            "NOT_FOUND",
            404,
        )
    if datetime.now(timezone.utc) >= expires_at:
        raise FormPublicShareError(
            "分享链接已过期",
            "EXPIRED",
            410,
        )


def is_share_link_expired(config: Dict[str, Any]) -> bool:
    """分享链接是否已过截止时间（shareExpireMode=fixed）。"""
    if _get_view_share_expire_mode({"config": config}) != "fixed":
        return False
    expires_at = _parse_share_expires_at(config.get("shareExpiresAt"))
    if not expires_at:
        return False
    return datetime.now(timezone.utc) >= expires_at


def get_share_link_expiry_meta(config: Dict[str, Any]) -> Dict[str, Any]:
    mode = _get_view_share_expire_mode({"config": config})
    expires_at = (config.get("shareExpiresAt") or "").strip() or None
    expired = is_share_link_expired(config)
    return {
        "share_expire_mode": mode,
        "share_expires_at": expires_at,
        "share_expired": expired,
    }


def _validate_public_view_share_expiry(config: Dict[str, Any], view_name: str) -> None:
    if _get_view_share_expire_mode({"config": config}) != "fixed":
        return
    expires_at = _parse_share_expires_at(config.get("shareExpiresAt"))
    if not expires_at:
        raise FormPublicShareError(
            f"公开填写视图「{view_name}」已启用限时分享，请设置截止时间",
            "MISSING_SHARE_EXPIRES_AT",
            400,
        )


def _get_view_access_mode(view: Dict[str, Any]) -> str:
    config = _as_dict(view.get("config"))
    mode = config.get("accessMode") or "login"
    return mode if mode in ("login", "public") else "login"


def _get_view_submit_policy(view: Dict[str, Any]) -> str:
    config = _as_dict(view.get("config"))
    policy = config.get("submitPolicy") or "unlimited"
    if policy not in ("unlimited", "once_per_user", "once_per_browser"):
        return "unlimited"
    return policy


def effective_public_submit_policy(view: Dict[str, Any]) -> str:
    """公开场景：once_per_user 降级为 once_per_browser"""
    policy = _get_view_submit_policy(view)
    if policy == "once_per_user":
        return "once_per_browser"
    return policy


def _redis_submit_key(token: str, client_id: str) -> str:
    return f"{PUBLIC_SUBMIT_REDIS_PREFIX}:{token}:{client_id}"


async def resolve_public_share(
    db: AsyncSession,
    token: str,
) -> Tuple[FormMeta, Dict[str, Any]]:
    """根据分享 Token 解析已发布且公开的 form 视图"""
    token = (token or "").strip()
    if not token or len(token) < 16:
        raise FormPublicShareError("无效的分享链接", "INVALID_TOKEN", 404)

    stmt = select(FormMeta).where(
        FormMeta.status == "published",
        FormMeta.is_deleted == False,
    )
    result = await db.execute(stmt)
    forms = list(result.scalars().all())

    for form in forms:
        views_config = normalize_views_config(
            parse_json_value(form.views_config, {}) or {},
            parse_json_value(form.list_config, {}) or {},
        )
        for view in views_config.get("views") or []:
            if view.get("type") != "form":
                continue
            config = _as_dict(view.get("config"))
            share_token = (config.get("shareToken") or "").strip()
            if not share_token or share_token != token:
                continue
            if _get_view_access_mode(view) != "public":
                # 与无效 Token 统一返回 404，避免枚举探测
                raise FormPublicShareError(
                    "分享链接不存在或已失效",
                    "NOT_FOUND",
                    404,
                )
            _ensure_share_link_active(config)
            return form, view

    raise FormPublicShareError("分享链接不存在或已失效", "NOT_FOUND", 404)


async def get_public_share_schema(
    db: AsyncSession,
    token: str,
) -> Dict[str, Any]:
    form, view = await resolve_public_share(db, token)
    form_config = parse_json_value(form.form_config, {}) or {}
    view_config = _as_dict(view.get("config"))
    submit_policy = effective_public_submit_policy(view)

    return {
        "form_id": str(form.id),
        "form_code": form.code,
        "form_name": form.name,
        "form_description": form.description or "",
        "view_id": view.get("id"),
        "view_name": view.get("name") or form.name,
        "form_config": form_config,
        "view_config": {
            "submitPolicy": submit_policy,
            "accessMode": "public",
            "shareToken": view_config.get("shareToken") or token,
            "shareExpireMode": _get_view_share_expire_mode(view),
            "shareExpiresAt": view_config.get("shareExpiresAt") or "",
            "successTitle": view_config.get("successTitle") or "",
            "successMessage": view_config.get("successMessage") or "",
            "hideBackButton": True,
            "afterSubmitAction": view_config.get("afterSubmitAction") or "success",
        },
        "submit_policy": submit_policy,
    }


async def is_client_already_submitted(token: str, client_id: Optional[str]) -> bool:
    if not client_id or not client_id.strip():
        return False
    try:
        from utils.redis import RedisClient

        redis = await RedisClient.get_client()
        exists = await redis.exists(_redis_submit_key(token, client_id.strip()))
        return bool(exists)
    except Exception as exc:
        logger.warning(f"检查公开提交记录失败: {exc}")
        return False


async def claim_client_submit_slot(token: str, client_id: Optional[str]) -> None:
    """原子占位：防止 once_per_browser 并发重复提交。"""
    if not client_id or not client_id.strip():
        raise FormPublicShareError(
            "缺少客户端标识，无法校验提交次数",
            "CLIENT_ID_REQUIRED",
            400,
        )
    key = _redis_submit_key(token, client_id.strip())
    try:
        from utils.redis import RedisClient

        redis = await RedisClient.get_client()
        claimed = await redis.set(key, "1", ex=PUBLIC_SUBMIT_TTL_SECONDS, nx=True)
        if not claimed:
            raise FormViewSubmitError("您已提交过，不能重复提交")
    except FormViewSubmitError:
        raise
    except Exception as exc:
        logger.warning(f"公开提交原子占位失败: {exc}")
        raise FormPublicShareError(
            "提交次数校验暂不可用，请稍后重试",
            "SUBMIT_GUARD_UNAVAILABLE",
            503,
        ) from exc


async def release_client_submit_slot(token: str, client_id: Optional[str]) -> None:
    if not client_id or not client_id.strip():
        return
    try:
        from utils.redis import RedisClient

        redis = await RedisClient.get_client()
        await redis.delete(_redis_submit_key(token, client_id.strip()))
    except Exception as exc:
        logger.warning(f"释放公开提交占位失败: {exc}")


async def ensure_public_can_submit(
    token: str,
    view: Dict[str, Any],
    client_id: Optional[str],
) -> None:
    policy = effective_public_submit_policy(view)
    if policy != "once_per_browser":
        return
    await claim_client_submit_slot(token, client_id)


def _validate_public_view_tokens(views_config: Any) -> None:
    """公开 form 视图必须配置有效 shareToken（≥16 字符）。"""
    normalized = normalize_views_config(views_config)
    for view in normalized.get("views") or []:
        if view.get("type") != "form":
            continue
        config = _as_dict(view.get("config"))
        if (config.get("accessMode") or "login") != "public":
            continue
        view_name = view.get("name") or view.get("id") or "表单视图"
        _validate_public_view_share_expiry(config, view_name)
        token = (config.get("shareToken") or "").strip()
        if len(token) < 16:
            raise FormPublicShareError(
                f"公开填写视图「{view_name}」缺少有效的分享 Token，请重新生成链接",
                "MISSING_SHARE_TOKEN",
                400,
            )


def collect_public_share_tokens(views_config: Any) -> list[str]:
    """收集 views_config 中公开 form 视图的 shareToken（非空）。"""
    tokens: list[str] = []
    normalized = normalize_views_config(views_config)
    for view in normalized.get("views") or []:
        if view.get("type") != "form":
            continue
        config = _as_dict(view.get("config"))
        if (config.get("accessMode") or "login") != "public":
            continue
        token = (config.get("shareToken") or "").strip()
        if token:
            tokens.append(token)
    return tokens


async def assert_share_tokens_unique(
    db: AsyncSession,
    views_config: Any,
    *,
    exclude_form_id: Optional[str] = None,
) -> None:
    """保存时校验公开 shareToken 不与其它已发布表单冲突，且表单内部不重复。"""
    _validate_public_view_tokens(views_config)
    tokens = collect_public_share_tokens(views_config)
    if not tokens:
        return

    seen: Set[str] = set()
    for token in tokens:
        if token in seen:
            raise FormPublicShareError(
                "同一表单存在重复的公开分享 Token，请重新生成",
                "DUPLICATE_SHARE_TOKEN",
                400,
            )
        seen.add(token)

    stmt = select(FormMeta).where(
        FormMeta.status == "published",
        FormMeta.is_deleted == False,
    )
    if exclude_form_id:
        stmt = stmt.where(FormMeta.id != exclude_form_id)
    result = await db.execute(stmt)
    for other in result.scalars().all():
        other_tokens = set(
            collect_public_share_tokens(
                parse_json_value(other.views_config, {}) or {}
            )
        )
        conflict = seen & other_tokens
        if conflict:
            raise FormPublicShareError(
                f"公开分享 Token 与已发布表单冲突（{other.code}），请重新生成链接",
                "SHARE_TOKEN_CONFLICT",
                400,
            )


async def submit_public_share(
    db: AsyncSession,
    token: str,
    payload: Dict[str, Any],
    client_id: Optional[str] = None,
) -> Dict[str, Any]:
    form, view = await resolve_public_share(db, token)
    policy = effective_public_submit_policy(view)
    claimed = False
    try:
        await ensure_public_can_submit(token, view, client_id)
        claimed = policy == "once_per_browser"

        form_config = parse_json_value(form.form_config, {}) or {}
        allowed_fields = _collect_field_names(form_config.get("items") or [])
        # 始终允许 sort 等常见字段由服务层处理
        allowed_fields.update({"sort"})

        from online_dev.form_manager.service import FormService

        sub_tables = await FormService.get_sub_tables(db, form.id)

        # 若未能从设计配置解析出字段，则仅做系统字段剥离，交给 FormDataService 按表结构过滤
        if allowed_fields - {"sort"}:
            filtered_payload = _filter_payload_by_fields(
                payload or {},
                allowed_fields,
                sub_tables,
            )
        else:
            stripped = _strip_client_system_fields(payload or {})
            filtered_payload = {
                "main": stripped.get("main") or {},
                "sub_tables": _normalize_sub_tables_by_table_name(
                    _as_dict(stripped.get("sub_tables")),
                    sub_tables,
                ),
            }

        if not filtered_payload.get("main"):
            raise FormPublicShareError("提交数据不能为空", "EMPTY_PAYLOAD", 400)

        service = await FormDataService.create_service(db, form.code)
        try:
            return await service.create(db, filtered_payload)
        except Exception:
            if claimed:
                await release_client_submit_slot(token, client_id)
            raise
    except FormPublicShareError:
        if claimed:
            await release_client_submit_slot(token, client_id)
        raise


# 兼容旧调用：成功后无需再 mark（已在 claim 阶段写入）
async def mark_client_submitted(token: str, client_id: Optional[str]) -> None:
    if not client_id or not client_id.strip():
        return
    try:
        from utils.redis import RedisClient

        redis = await RedisClient.get_client()
        await redis.setex(
            _redis_submit_key(token, client_id.strip()),
            PUBLIC_SUBMIT_TTL_SECONDS,
            "1",
        )
    except Exception as exc:
        logger.warning(f"记录公开提交失败: {exc}")