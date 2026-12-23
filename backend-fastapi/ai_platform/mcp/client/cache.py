"""外部 MCP tools/list Redis 短缓存。"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from utils.redis import CacheManager

logger = logging.getLogger(__name__)

CACHE_TTL_SEC = 300
_cache = CacheManager(prefix="mcp:tools:")


async def get_cached_tools(server_id: str) -> Optional[List[Dict[str, Any]]]:
    try:
        data = await _cache.get(server_id)
        if isinstance(data, list):
            return data
    except Exception:  # noqa: BLE001
        logger.warning("读取 MCP tools 缓存失败: %s", server_id, exc_info=True)
    return None


async def set_cached_tools(server_id: str, tools: List[Dict[str, Any]]) -> None:
    try:
        await _cache.set(server_id, tools, expire=CACHE_TTL_SEC)
    except Exception:  # noqa: BLE001
        logger.warning("写入 MCP tools 缓存失败: %s", server_id, exc_info=True)


async def invalidate_tools_cache(server_id: str) -> None:
    try:
        await _cache.delete(server_id)
    except Exception:  # noqa: BLE001
        logger.warning("清除 MCP tools 缓存失败: %s", server_id, exc_info=True)
