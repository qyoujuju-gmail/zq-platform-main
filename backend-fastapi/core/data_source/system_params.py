#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""数据源执行时的默认系统变量。

SQL 使用 :currentUserId，API 使用 {currentUserId}。
仅注入实际被引用的系统变量，避免污染 API Query、破坏缓存命中。
调用方显式传入非空值时优先。
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any, Dict, Iterable, Optional, Set

# 与报表 parameter_resolver / 表单默认过滤命名对齐
SYSTEM_PARAM_KEYS = (
    "currentDate",
    "currentTime",
    "currentUserId",
    "currentUserName",
    "currentDeptId",
)

_SYSTEM_PARAM_KEY_SET = frozenset(SYSTEM_PARAM_KEYS)
_SQL_PARAM_PATTERN = re.compile(r":(\w+)")
_API_PARAM_PATTERN = re.compile(r"\{(\w+)\}")


def build_system_params_from_context() -> Dict[str, Any]:
    """从当前请求用户上下文构建系统变量。"""
    from app.timezone import APP_TIMEZONE
    from utils.context import get_current_user_info_from_context

    user_info = get_current_user_info_from_context() or {}
    user_id = user_info.get("user_id") or ""
    username = user_info.get("username") or ""
    dept_id = user_info.get("dept_id") or ""
    now = datetime.now(APP_TIMEZONE)

    return {
        "currentDate": now.date().isoformat(),
        "currentTime": now.strftime("%Y-%m-%d %H:%M:%S"),
        "currentUserId": user_id,
        "currentUserName": username,
        "currentDeptId": dept_id,
    }


def _iter_strings(value: Any) -> Iterable[str]:
    if value is None:
        return
    if isinstance(value, str):
        yield value
        return
    if isinstance(value, dict):
        for item in value.values():
            yield from _iter_strings(item)
        return
    if isinstance(value, (list, tuple, set)):
        for item in value:
            yield from _iter_strings(item)
        return
    # 兜底：JSON 序列化后扫描占位符
    try:
        yield json.dumps(value, ensure_ascii=False, default=str)
    except TypeError:
        yield str(value)


def collect_referenced_system_param_keys(*parts: Any) -> Set[str]:
    """从 SQL/API 模板文本中收集被引用的系统变量名。"""
    found: Set[str] = set()
    for part in parts:
        for text in _iter_strings(part):
            if not text:
                continue
            for name in _SQL_PARAM_PATTERN.findall(text):
                if name in _SYSTEM_PARAM_KEY_SET:
                    found.add(name)
            for name in _API_PARAM_PATTERN.findall(text):
                if name in _SYSTEM_PARAM_KEY_SET:
                    found.add(name)
    return found


def collect_system_param_keys_for_source(
    *,
    source_type: str,
    sql_content: str = "",
    api_url: str = "",
    api_headers: Any = None,
    api_query_params: Any = None,
    api_body: Any = None,
    api_auth_config: Any = None,
    param_defs: Any = None,
    request_params: Optional[Dict[str, Any]] = None,
) -> Set[str]:
    """收集数据源配置与请求中实际用到的系统变量。"""
    keys = collect_referenced_system_param_keys(
        sql_content if source_type == "sql" else "",
        api_url if source_type == "api" else "",
        api_headers if source_type == "api" else None,
        api_query_params if source_type == "api" else None,
        api_body if source_type == "api" else None,
        api_auth_config if source_type == "api" else None,
        (request_params or {}).get("defaultFilterSql"),
    )
    # 参数定义里声明了系统变量名时也注入（测试/必填场景）
    for item in param_defs or []:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        if name in _SYSTEM_PARAM_KEY_SET:
            keys.add(name)
    return keys


def merge_with_system_params(
    request_params: Optional[Dict[str, Any]] = None,
    *,
    system_params: Optional[Dict[str, Any]] = None,
    referenced_keys: Optional[Set[str]] = None,
) -> Dict[str, Any]:
    """合并系统变量与请求参数。

    - referenced_keys 为 None：注入全部系统变量（兼容旧调用/单测）
    - referenced_keys 为 set：仅注入被引用的系统变量
    - 请求中非空值覆盖系统变量
    """
    all_system = dict(
        system_params if system_params is not None else build_system_params_from_context()
    )
    if referenced_keys is None:
        system = all_system
    else:
        system = {k: all_system[k] for k in referenced_keys if k in all_system}

    merged = dict(system)
    for key, value in (request_params or {}).items():
        if key in _SYSTEM_PARAM_KEY_SET:
            if value is not None and value != "":
                merged[key] = value
            continue
        merged[key] = value
    return merged
