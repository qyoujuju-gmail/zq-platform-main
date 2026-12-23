#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
密码复杂度策略校验（企业主流规则组合）
"""
from __future__ import annotations

import json
import re
from typing import List, Optional

from fastapi import HTTPException, status

from core.auth.password_config_service import (
    BASIC_MAX_LENGTH,
    BASIC_MIN_LENGTH,
    PasswordConfigService,
    PasswordRuntimeConfig,
)

# 常见特殊字符集合（与多数 IdP / AD 策略兼容）
SPECIAL_CHAR_PATTERN = re.compile(r"""[!@#$%^&*()_+\-=\[\]{}|;:,.<>?/~`\\"'¥]""")

# bcrypt 仅使用前 72 字节；超过后等价截断，必须在设密时拦截
BCRYPT_MAX_BYTES = 72
# 与 password_crypto_service / 前端 login-password-crypto 对齐
RSA_OAEP_MAX_PLAINTEXT = 190


def estimate_login_encrypt_payload_bytes(password: str) -> int:
    """估算登录 RSA 明文载荷字节数（与前端 JSON.stringify({p,t}) 对齐）"""
    payload = json.dumps(
        {"p": password, "t": 9_999_999_999_999},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return len(payload.encode("utf-8"))


class PasswordPolicyService:
    """密码策略校验"""

    @classmethod
    def collect_errors(
        cls,
        password: str,
        config: PasswordRuntimeConfig,
        *,
        username: Optional[str] = None,
    ) -> List[str]:
        errors: List[str] = []
        if password is None or not str(password).strip():
            return ["密码不能为空"]

        if config.enable_password_complexity:
            min_len = config.min_length
            max_len = config.max_length
            if len(password) < min_len:
                errors.append(f"密码长度不能少于 {min_len} 位")
            if len(password) > max_len:
                errors.append(f"密码长度不能超过 {max_len} 位")
            if config.require_lowercase and not re.search(r"[a-z]", password):
                errors.append("密码须包含小写字母")
            if config.require_uppercase and not re.search(r"[A-Z]", password):
                errors.append("密码须包含大写字母")
            if config.require_digit and not re.search(r"\d", password):
                errors.append("密码须包含数字")
            if config.require_special_char and not SPECIAL_CHAR_PATTERN.search(password):
                errors.append("密码须包含特殊字符")
            if (
                config.forbid_username
                and username
                and len(username.strip()) >= 3
                and username.strip().lower() in password.lower()
            ):
                errors.append("密码不能包含用户名")
        else:
            if len(password) < BASIC_MIN_LENGTH:
                errors.append(f"密码长度不能少于 {BASIC_MIN_LENGTH} 位")
            if len(password) > BASIC_MAX_LENGTH:
                errors.append(f"密码长度不能超过 {BASIC_MAX_LENGTH} 位")

        # 存储层：bcrypt 有效长度
        if len(password.encode("utf-8")) > BCRYPT_MAX_BYTES:
            errors.append("密码过长（存储加密有效长度限制），请缩短后重试")

        # 登录传输加密开启时，设密必须保证后续可加密登录
        if config.enable_login_password_encrypt:
            if estimate_login_encrypt_payload_bytes(password) > RSA_OAEP_MAX_PLAINTEXT:
                errors.append("密码过长，无法加密传输登录，请缩短后重试")

        return errors

    @classmethod
    async def assert_password_valid(
        cls,
        password: str,
        *,
        username: Optional[str] = None,
    ) -> PasswordRuntimeConfig:
        config = await PasswordConfigService.get_runtime_config_async()
        errors = cls.collect_errors(password, config, username=username)
        if errors:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="；".join(errors),
            )
        return config

    @classmethod
    async def get_policy_public(cls) -> dict:
        config = await PasswordConfigService.get_runtime_config_async()
        data = config.to_public_dict()
        # 未开启复杂度时，对外仍给出基础长度，便于前端提示
        if not config.enable_password_complexity:
            data["minLength"] = BASIC_MIN_LENGTH
            data["maxLength"] = BASIC_MAX_LENGTH
        return data
