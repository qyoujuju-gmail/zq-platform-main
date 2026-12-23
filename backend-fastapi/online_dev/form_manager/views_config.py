#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""表单 views_config 工具函数"""
from __future__ import annotations

import copy
import uuid
from typing import Any, Dict, List, Optional


def _as_dict(value: Any) -> Dict[str, Any]:
    return value if isinstance(value, dict) else {}


def form_view_menu_path(form_code: str, view_id: str) -> str:
    return f"/form-render/{form_code}/v/{view_id}"


def legacy_form_menu_path(form_code: str) -> str:
    return f"/form-render/{form_code}"


def view_runtime_component(view_type: str) -> str:
    return "online-dev/form-render/form-view-host"


DEFAULT_LIST_VIEW_ID_KEY = "_defaultListViewId"
LEGACY_DEFAULT_LIST_VIEW_ID = "__legacy_default_list_view__"


def create_share_token() -> str:
    """生成公开分享 Token（32 位十六进制）"""
    return uuid.uuid4().hex


def prepare_views_config_for_clone(views_config: Any, list_config: Any = None) -> tuple[Dict[str, Any], Dict[str, Any]]:
    """复制/导入时清理发布状态，并为公开视图重新生成 shareToken，避免 Token 冲突。"""
    normalized = normalize_views_config(views_config, list_config)
    for view in normalized.get("views") or []:
        if isinstance(view.get("publish"), dict):
            view["publish"] = {
                "enabled": view["publish"].get("enabled", True),
                "menu_name": view["publish"].get("menu_name") or view.get("name") or "",
                "menu_parent_id": view["publish"].get("menu_parent_id"),
                "menu_icon": view["publish"].get("menu_icon"),
                "menu_order": view["publish"].get("menu_order", 0),
            }
        config = view.get("config")
        if view.get("type") == "form" and isinstance(config, dict):
            if (config.get("accessMode") or "login") == "public":
                config["shareToken"] = create_share_token()
            elif "shareToken" in config:
                # 非公开模式不保留旧 Token，避免误开后撞车
                config["shareToken"] = ""
    normalized["publish_config"] = {}

    list_payload = copy.deepcopy(_as_dict(list_config))
    if "publish_config" in list_payload:
        list_payload["publish_config"] = {}
    return normalized, list_payload


def create_default_list_view(
    name: str = "默认列表",
    list_config: Optional[Dict[str, Any]] = None,
    view_id: Optional[str] = None,
) -> Dict[str, Any]:
    list_payload = _as_dict(list_config)
    resolved_view_id = (
        view_id
        or list_payload.get(DEFAULT_LIST_VIEW_ID_KEY)
        or LEGACY_DEFAULT_LIST_VIEW_ID
    )
    return {
        "id": resolved_view_id,
        "name": name,
        "type": "list",
        "sort": 0,
        "config": copy.deepcopy(list_config or {}),
        "publish": {"enabled": True},
    }


def create_default_form_view(name: str = "表单填写") -> Dict[str, Any]:
    return {
        "id": str(uuid.uuid4()),
        "name": name,
        "type": "form",
        "sort": 1,
        "config": {
            "submitPolicy": "unlimited",
            "accessMode": "login",
            "shareToken": "",
            "shareExpireMode": "never",
            "shareExpiresAt": "",
            "successTitle": "",
            "successMessage": "",
            "hideBackButton": True,
            "afterSubmitAction": "success",
        },
        "publish": {"enabled": True},
    }


def _merge_publish_config(
    views_publish: Any,
    list_publish: Any,
) -> Dict[str, Any]:
    from_views = _as_dict(views_publish)
    from_list = _as_dict(list_publish)
    views_published = from_views.get("published_views") or []
    list_published = from_list.get("published_views") or []
    views_published = views_published if isinstance(views_published, list) else []
    list_published = list_published if isinstance(list_published, list) else []

    # 优先使用非空的 published_views；旧版单菜单发布只有 list_config.publish_config
    if views_published:
        published_views = views_published
    elif list_published:
        published_views = list_published
    else:
        published_views = []

    merged = {**from_list, **from_views}
    merged["published_views"] = published_views
    return merged


def normalize_views_config(
    views_config: Any,
    list_config: Any = None,
) -> Dict[str, Any]:
    """读取时规范化 views_config；旧数据从 list_config 迁移默认 list View。

    返回值为深拷贝，与入参不共享引用：
    调用方常在返回值上就地修改后赋回 ORM JSON 字段，若与已加载值共享引用，
    就地修改会同时污染 SQLAlchemy 的已提交快照，导致 UPDATE 被跳过、数据不落库。
    """
    raw = _as_dict(views_config)
    legacy_list = _as_dict(list_config)
    publish_config = copy.deepcopy(
        _merge_publish_config(
            raw.get("publish_config"),
            legacy_list.get("publish_config"),
        )
    )
    views = raw.get("views")
    if isinstance(views, list) and views:
        return {
            "defaultViewId": raw.get("defaultViewId") or views[0].get("id"),
            "views": copy.deepcopy(views),
            "publish_config": publish_config,
        }

    list_payload = {
        key: value
        for key, value in legacy_list.items()
        if key != DEFAULT_LIST_VIEW_ID_KEY
    }
    stable_view_id = legacy_list.get(DEFAULT_LIST_VIEW_ID_KEY)
    default_view = create_default_list_view(
        list_config=list_payload,
        view_id=stable_view_id,
    )
    return {
        "defaultViewId": default_view["id"],
        "views": [default_view],
        "publish_config": publish_config,
    }


def find_view_by_id(views_config: Any, view_id: str, list_config: Any = None) -> Optional[Dict[str, Any]]:
    normalized = normalize_views_config(views_config, list_config)
    for view in normalized.get("views") or []:
        if view.get("id") == view_id:
            return view
    return None


def sync_list_config_from_views(views_config: Any, list_config: Any = None) -> Dict[str, Any]:
    """将第一个 list View 的 config 同步到 list_config（兼容旧客户端）。"""
    normalized = normalize_views_config(views_config, list_config)
    base = copy.deepcopy(_as_dict(list_config))
    publish_config = base.get("publish_config") or normalized.get("publish_config") or {}
    for view in normalized.get("views") or []:
        if view.get("type") == "list":
            merged = copy.deepcopy(view.get("config") or {})
            merged["publish_config"] = publish_config
            merged[DEFAULT_LIST_VIEW_ID_KEY] = view.get("id")
            return merged
    return base


def sync_views_config_from_list_config(
    views_config: Any,
    list_config: Any,
) -> Dict[str, Any]:
    """list_config 单独更新时，回写第一个 list View。"""
    normalized = normalize_views_config(views_config, list_config)
    list_payload = copy.deepcopy(_as_dict(list_config))
    publish_config = list_payload.pop("publish_config", None)
    list_payload.pop(DEFAULT_LIST_VIEW_ID_KEY, None)
    if publish_config:
        normalized["publish_config"] = publish_config
    updated = False
    for view in normalized.get("views") or []:
        if view.get("type") == "list":
            view["config"] = list_payload
            updated = True
            break
    if not updated:
        default_view = create_default_list_view(
            list_config=list_payload,
            view_id=list_config.get(DEFAULT_LIST_VIEW_ID_KEY) if isinstance(list_config, dict) else None,
        )
        normalized.setdefault("views", []).insert(0, default_view)
        normalized["defaultViewId"] = normalized.get("defaultViewId") or default_view["id"]
    return normalized


def build_view_menus_for_legacy_publish(
    form_name: str,
    views_config: Any,
    list_config: Any,
    publish_config: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """旧版单菜单发布 → 默认 list View 菜单。"""
    normalized = normalize_views_config(views_config, list_config)
    default_view = None
    for view in normalized.get("views") or []:
        if view.get("type") == "list":
            default_view = view
            break
    if not default_view:
        default_view = normalized["views"][0]
    return [
        {
            "view_id": default_view["id"],
            "enabled": True,
            "menu_name": publish_config.get("menu_name") or form_name,
            "menu_parent_id": publish_config.get("menu_parent_id"),
            "menu_icon": publish_config.get("menu_icon", "lucide:file-text"),
            "menu_order": publish_config.get("menu_order", 0),
        }
    ]
