#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
操作日志配置 - 从 UI 偏好配置 logConfig 读取，带内存缓存
"""
from dataclasses import dataclass
from typing import Any, Dict, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings


@dataclass(frozen=True)
class OperationLogRuntimeConfig:
    """操作日志运行时配置（中间件同步读取）"""
    enabled: bool = True
    max_body_size: int = 4096
    retention_days: int = 90
    record_get_requests: bool = True
    exclude_high_frequency: bool = True


DEFAULT_RUNTIME = OperationLogRuntimeConfig(
    enabled=getattr(settings, "ENABLE_OPERATION_LOG", True),
    max_body_size=getattr(settings, "OPERATION_LOG_MAX_BODY_SIZE", 4096),
    retention_days=getattr(settings, "OPERATION_LOG_RETENTION_DAYS", 90),
    record_get_requests=True,
    exclude_high_frequency=True,
)

_runtime_config: OperationLogRuntimeConfig = DEFAULT_RUNTIME


class OperationLogConfigService:
    """操作日志配置服务"""

    @classmethod
    def get_runtime_config(cls) -> OperationLogRuntimeConfig:
        """同步获取运行时配置（供中间件使用）"""
        return _runtime_config

    @classmethod
    def _normalize(cls, raw: Optional[Dict[str, Any]]) -> OperationLogRuntimeConfig:
        log_config = raw or {}
        max_body_size = log_config.get("maxBodySize", DEFAULT_RUNTIME.max_body_size)
        retention_days = log_config.get("retentionDays", DEFAULT_RUNTIME.retention_days)
        try:
            max_body_size = int(max_body_size)
        except (TypeError, ValueError):
            max_body_size = DEFAULT_RUNTIME.max_body_size
        try:
            retention_days = int(retention_days)
        except (TypeError, ValueError):
            retention_days = DEFAULT_RUNTIME.retention_days

        return OperationLogRuntimeConfig(
            enabled=bool(
                log_config.get("enableOperationLog", DEFAULT_RUNTIME.enabled)
            ),
            max_body_size=max(256, min(max_body_size, 65536)),
            retention_days=max(1, min(retention_days, 3650)),
            record_get_requests=bool(
                log_config.get("recordGetRequests", DEFAULT_RUNTIME.record_get_requests)
            ),
            exclude_high_frequency=bool(
                log_config.get(
                    "excludeHighFrequency",
                    DEFAULT_RUNTIME.exclude_high_frequency,
                )
            ),
        )

    @classmethod
    async def refresh(cls, db: AsyncSession) -> OperationLogRuntimeConfig:
        """从 UI 偏好配置刷新运行时配置"""
        global _runtime_config
        from core.ui_config.service import UIConfigService

        prefs = await UIConfigService.get_preferences_config(db)
        log_config = (prefs or {}).get("logConfig")
        _runtime_config = cls._normalize(log_config)
        return _runtime_config

    @classmethod
    async def get_log_config(cls, db: AsyncSession) -> Dict[str, Any]:
        """获取原始 logConfig（供 API 默认值等使用）"""
        from core.ui_config.service import UIConfigService

        prefs = await UIConfigService.get_preferences_config(db)
        return (prefs or {}).get("logConfig") or {}

    @classmethod
    async def get_retention_days(cls, db: AsyncSession) -> int:
        await cls.refresh(db)
        return _runtime_config.retention_days
