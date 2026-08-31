"""
SmartTable 元数据缓存
使用 Redis 缓存表字段列表，减少重复数据库查询

注意：RedisClient 在方法内部惰性导入，避免没有 redis 包时模块级崩溃。
"""
from typing import Dict, List, Optional, Any
import json
from sqlalchemy.ext.asyncio import AsyncSession


class SmartFieldCache:
    """SmartField 元数据缓存管理器"""

    CACHE_PREFIX = "st_field"
    CACHE_TTL = 600  # 10分钟

    @classmethod
    def _cache_key(cls, table_id: str) -> str:
        return f"{cls.CACHE_PREFIX}:{table_id}"

    @classmethod
    async def _get_redis_client(cls):
        """惰性获取 Redis 客户端，避免模块级导入失败"""
        try:
            from utils.redis import RedisClient
            return await RedisClient.get_client()
        except Exception:
            return None

    @classmethod
    async def get_fields(
        cls, table_id: str,
    ) -> Optional[List[Dict[str, Any]]]:
        """获取缓存的字段列表"""
        redis_client = await cls._get_redis_client()
        if not redis_client:
            return None

        try:
            key = cls._cache_key(table_id)
            cached = await redis_client.get(key)
            if cached:
                return json.loads(cached)
        except Exception:
            pass
        return None

    @classmethod
    async def set_fields(
        cls, table_id: str, fields_data: List[Dict[str, Any]],
    ) -> None:
        """写入缓存"""
        redis_client = await cls._get_redis_client()
        if not redis_client:
            return

        try:
            key = cls._cache_key(table_id)
            await redis_client.setex(key, cls.CACHE_TTL, json.dumps(fields_data, default=str))
        except Exception:
            pass

    @classmethod
    async def invalidate(cls, table_id: str) -> None:
        """失效缓存（字段变动时调用）"""
        redis_client = await cls._get_redis_client()
        if not redis_client:
            return

        try:
            key = cls._cache_key(table_id)
            await redis_client.delete(key)
        except Exception:
            pass
