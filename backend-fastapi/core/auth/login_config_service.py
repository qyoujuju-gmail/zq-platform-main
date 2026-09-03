#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
登录配置读取 - 从 UI 偏好配置读取 loginConfig
"""
from typing import Any, Dict, Optional, TypedDict

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.ui_config.service import UIConfigService


class SmsLoginConfig(TypedDict):
    enable_sms_login: bool
    sms_login_policy: str
    sms_auto_register_role_id: Optional[str]


DEFAULT_CAPTCHA_FAIL_THRESHOLD = 3
SMS_AUTO_REGISTER_SUPERUSER = "__system_superuser__"


class LoginConfigService:
    """登录策略配置"""

    @classmethod
    async def get_login_config(cls, db: AsyncSession) -> Dict[str, Any]:
        prefs = await UIConfigService.get_preferences_config(db)
        return (prefs or {}).get("loginConfig") or {}

    @classmethod
    def normalize_captcha_fail_threshold(cls, raw: Any) -> int:
        """
        解析图形验证码触发失败次数。

        - 0：始终需要图形验证码
        - N > 0：连续失败 N 次后需要图形验证码
        """
        if raw is None:
            return DEFAULT_CAPTCHA_FAIL_THRESHOLD
        try:
            value = int(raw)
        except (TypeError, ValueError):
            return DEFAULT_CAPTCHA_FAIL_THRESHOLD
        if value < 0:
            return DEFAULT_CAPTCHA_FAIL_THRESHOLD
        return value

    @classmethod
    async def get_captcha_fail_threshold(cls, db: AsyncSession) -> int:
        login_config = await cls.get_login_config(db)
        return cls.normalize_captcha_fail_threshold(
            login_config.get("loginCaptchaFailThreshold"),
        )

    @classmethod
    async def get_sms_login_config(cls, db: AsyncSession) -> SmsLoginConfig:
        login_config = await cls.get_login_config(db)
        return {
            "enable_sms_login": bool(login_config.get("enableSmsLogin", False)),
            "sms_login_policy": login_config.get("smsLoginPolicy") or "bound_only",
            "sms_auto_register_role_id": login_config.get("smsAutoRegisterRoleId") or None,
        }

    @classmethod
    async def assert_sms_login_enabled(cls, db: AsyncSession) -> SmsLoginConfig:
        config = await cls.get_sms_login_config(db)
        if not config["enable_sms_login"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="短信登录未开启",
            )
        return config

    @classmethod
    def is_superuser_auto_register(cls, role_id: Optional[str]) -> bool:
        return role_id == SMS_AUTO_REGISTER_SUPERUSER

    @classmethod
    def validate_auto_register_config(cls, config: SmsLoginConfig) -> None:
        if config["sms_login_policy"] != "auto_register":
            return
        if not config["sms_auto_register_role_id"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="自动注册策略未配置默认角色",
            )
