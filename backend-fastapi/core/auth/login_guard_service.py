#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
账号密码登录防护 - 失败次数统计与图形验证码触发
"""
from utils.redis import RedisClient

DEFAULT_LOGIN_FAIL_THRESHOLD = 3
LOGIN_FAIL_TTL = 86400  # 24h，成功登录后清除


def _redis_key(username: str) -> str:
    return f"auth:login_fail:{username.strip().lower()}"


class LoginGuardService:
    """登录失败计数与验证码触发判断"""

    @classmethod
    def is_captcha_required_for_count(cls, fail_count: int, threshold: int) -> bool:
        """根据失败次数与阈值判断是否需要图形验证码。threshold<=0 表示始终需要。"""
        if threshold <= 0:
            return True
        return fail_count >= threshold

    @classmethod
    async def get_failure_count(cls, username: str) -> int:
        if not username:
            return 0
        redis = await RedisClient.get_client()
        raw = await redis.get(_redis_key(username))
        return int(raw or 0)

    @classmethod
    async def is_captcha_required(
        cls,
        username: str,
        threshold: int = DEFAULT_LOGIN_FAIL_THRESHOLD,
    ) -> bool:
        if not username.strip():
            return False
        if threshold <= 0:
            return True
        count = await cls.get_failure_count(username)
        return count >= threshold

    @classmethod
    async def record_failure(cls, username: str) -> int:
        if not username:
            return 0
        redis = await RedisClient.get_client()
        key = _redis_key(username)
        count = await redis.incr(key)
        if count == 1:
            await redis.expire(key, LOGIN_FAIL_TTL)
        return count

    @classmethod
    async def clear_failures(cls, username: str) -> None:
        if not username:
            return
        redis = await RedisClient.get_client()
        await redis.delete(_redis_key(username))
