#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""识别数据库对象是基表还是视图。

表单主表允许绑定视图（只读展示），因此需要在「表单详情 / 有效性校验 / 数据写入」
三处判断对象类型。识别结果按 (连接, 库, schema, 表) 缓存一小段时间，避免每次请求
都去目标库查一次视图列表。
"""
from __future__ import annotations

import logging
import time
from typing import Dict, Optional, Tuple

logger = logging.getLogger(__name__)

OBJECT_TYPE_TABLE = "table"
OBJECT_TYPE_VIEW = "view"
OBJECT_TYPE_MISSING = "missing"

_CACHE_TTL_SECONDS = 60.0
# (db_config, database, schema, table) -> (到期时间 monotonic, 对象类型)
_CACHE: Dict[Tuple[str, str, str, str], Tuple[float, str]] = {}


def clear_object_type_cache() -> None:
    """清空对象类型缓存（测试或表结构调整后调用）。"""
    _CACHE.clear()


async def resolve_object_type(
    db_config: Optional[str],
    table: Optional[str],
    schema: Optional[str] = None,
    database: Optional[str] = None,
) -> str:
    """返回 table 在目标连接中的对象类型：table / view / missing。

    识别失败（连接不可用等）时按 table 处理，不阻断正常业务。
    """
    table_name = (table or "").strip()
    if not table_name:
        return OBJECT_TYPE_MISSING

    key = (
        (db_config or "default").strip() or "default",
        (database or "").strip(),
        (schema or "").strip(),
        table_name.lower(),
    )
    now = time.monotonic()
    cached = _CACHE.get(key)
    if cached and cached[0] > now:
        return cached[1]

    object_type = OBJECT_TYPE_TABLE
    try:
        from core.database_manager.service import AsyncDatabaseManagerService

        service = await AsyncDatabaseManagerService.create(key[0])
        views = await service.get_views(
            database=database or None,
            schema_name=schema or None,
        )
        target = key[3]
        if any(
            (view.get("view_name") or "").strip().lower() == target
            for view in (views or [])
        ):
            object_type = OBJECT_TYPE_VIEW
    except Exception as exc:  # 识别失败按基表处理
        logger.warning("识别表对象类型失败，按基表处理: %s", exc)

    _CACHE[key] = (now + _CACHE_TTL_SECONDS, object_type)
    return object_type


async def is_view_source(form) -> bool:
    """表单主表是否绑定了数据库视图。"""
    object_type = await resolve_object_type(
        getattr(form, "db_config", None),
        getattr(form, "main_table", None),
        getattr(form, "main_table_schema", None),
        getattr(form, "main_table_database", None),
    )
    return object_type == OBJECT_TYPE_VIEW
