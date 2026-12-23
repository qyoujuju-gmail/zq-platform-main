#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
密码配置 - 从 UI 偏好配置 passwordConfig 读取
内存缓存 + Redis 同步，避免多 worker 不一致
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any, Dict, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings

logger = logging.getLogger(__name__)

_REDIS_ENCRYPT_ENABLED = "auth:password_config:login_encrypt_enabled"
_REDIS_RUNTIME = "auth:password_config:runtime"

# 与常见企业策略 / OWASP 对齐的默认值（复杂度开启时生效）
DEFAULT_COMPLEXITY_MIN_LENGTH = 8
DEFAULT_COMPLEXITY_MAX_LENGTH = 64
# 未开启复杂度时的基础长度限制
BASIC_MIN_LENGTH = 6
BASIC_MAX_LENGTH = 64


@dataclass(frozen=True)
class PasswordRuntimeConfig:
    """密码相关运行时配置"""

    enable_login_password_encrypt: bool = False
    enable_password_complexity: bool = False
    min_length: int = DEFAULT_COMPLEXITY_MIN_LENGTH
    max_length: int = DEFAULT_COMPLEXITY_MAX_LENGTH
    require_uppercase: bool = True
    require_lowercase: bool = True
    require_digit: bool = True
    require_special_char: bool = False
    forbid_username: bool = True

    def to_public_dict(self) -> Dict[str, Any]:
        """前端 / API 使用的 camelCase 结构"""
        return {
            "enableLoginPasswordEncrypt": self.enable_login_password_encrypt,
            "enablePasswordComplexity": self.enable_password_complexity,
            "minLength": self.min_length,
            "maxLength": self.max_length,
            "requireUppercase": self.require_uppercase,
            "requireLowercase": self.require_lowercase,
            "requireDigit": self.require_digit,
            "requireSpecialChar": self.require_special_char,
            "forbidUsername": self.forbid_username,
        }


DEFAULT_RUNTIME = PasswordRuntimeConfig(
    enable_login_password_encrypt=bool(
        getattr(settings, "LOGIN_PASSWORD_ENCRYPT_ENABLED", False)
    ),
)

_runtime_config: PasswordRuntimeConfig = DEFAULT_RUNTIME


def _as_bool(value: Any, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        text = value.strip().lower()
        if text in {"1", "true", "yes", "on"}:
            return True
        if text in {"0", "false", "no", "off", ""}:
            return False
        return default
    if value is None:
        return default
    return bool(value)


def _as_int(value: Any, default: int, *, min_value: int, max_value: int) -> int:
    try:
        num = int(value)
    except (TypeError, ValueError):
        return default
    return max(min_value, min(num, max_value))


class PasswordConfigService:
    """密码配置服务"""

    @classmethod
    def get_runtime_config(cls) -> PasswordRuntimeConfig:
        return _runtime_config

    @classmethod
    def is_login_password_encrypt_enabled(cls) -> bool:
        return cls.get_runtime_config().enable_login_password_encrypt

    @classmethod
    def _normalize(cls, raw: Optional[Dict[str, Any]]) -> PasswordRuntimeConfig:
        cfg = raw or {}
        if "enableLoginPasswordEncrypt" in cfg:
            encrypt = _as_bool(
                cfg.get("enableLoginPasswordEncrypt"),
                DEFAULT_RUNTIME.enable_login_password_encrypt,
            )
        else:
            encrypt = DEFAULT_RUNTIME.enable_login_password_encrypt

        complexity = _as_bool(cfg.get("enablePasswordComplexity"), False)
        min_length = _as_int(
            cfg.get("minLength"),
            DEFAULT_COMPLEXITY_MIN_LENGTH,
            min_value=6,
            max_value=64,
        )
        max_length = _as_int(
            cfg.get("maxLength"),
            DEFAULT_COMPLEXITY_MAX_LENGTH,
            min_value=6,
            max_value=64,
        )
        if max_length < min_length:
            max_length = min_length

        return PasswordRuntimeConfig(
            enable_login_password_encrypt=encrypt,
            enable_password_complexity=complexity,
            min_length=min_length,
            max_length=max_length,
            require_uppercase=_as_bool(cfg.get("requireUppercase"), True),
            require_lowercase=_as_bool(cfg.get("requireLowercase"), True),
            require_digit=_as_bool(cfg.get("requireDigit"), True),
            require_special_char=_as_bool(cfg.get("requireSpecialChar"), False),
            forbid_username=_as_bool(cfg.get("forbidUsername"), True),
        )

    @classmethod
    def _config_from_dict(cls, data: Dict[str, Any]) -> PasswordRuntimeConfig:
        return cls._normalize(data)

    @classmethod
    async def _write_redis(cls, config: PasswordRuntimeConfig) -> None:
        try:
            from utils.redis import RedisClient

            redis = await RedisClient.get_client()
            await redis.set(
                _REDIS_ENCRYPT_ENABLED,
                "1" if config.enable_login_password_encrypt else "0",
            )
            await redis.set(_REDIS_RUNTIME, json.dumps(config.to_public_dict()))
        except Exception:
            logger.warning("Failed to sync password config to Redis", exc_info=True)

    @classmethod
    async def _read_redis_runtime(cls) -> Optional[PasswordRuntimeConfig]:
        try:
            from utils.redis import RedisClient

            redis = await RedisClient.get_client()
            raw = await redis.get(_REDIS_RUNTIME)
            if not raw:
                return None
            if isinstance(raw, bytes):
                raw = raw.decode("utf-8")
            data = json.loads(raw)
            if not isinstance(data, dict):
                return None
            return cls._config_from_dict(data)
        except Exception:
            logger.warning("Failed to read password config from Redis", exc_info=True)
            return None

    @classmethod
    async def get_runtime_config_async(cls) -> PasswordRuntimeConfig:
        """优先 Redis，保证多 worker 一致"""
        global _runtime_config
        remote = await cls._read_redis_runtime()
        if remote is not None:
            _runtime_config = remote
            return remote
        return _runtime_config

    @classmethod
    async def is_login_password_encrypt_enabled_async(cls) -> bool:
        config = await cls.get_runtime_config_async()
        return config.enable_login_password_encrypt

    @classmethod
    async def refresh(cls, db: AsyncSession) -> PasswordRuntimeConfig:
        global _runtime_config
        from core.ui_config.service import UIConfigService

        prefs = await UIConfigService.get_preferences_config(db, None)
        password_config = (prefs or {}).get("passwordConfig")
        _runtime_config = cls._normalize(password_config)
        await cls._write_redis(_runtime_config)
        return _runtime_config

    @classmethod
    async def get_password_config(cls, db: AsyncSession) -> Dict[str, Any]:
        from core.ui_config.service import UIConfigService

        prefs = await UIConfigService.get_preferences_config(db, None)
        return (prefs or {}).get("passwordConfig") or {}
