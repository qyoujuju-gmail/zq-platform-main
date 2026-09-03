#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
限流错误响应工具
"""
import math

from fastapi import HTTPException, status


def normalize_retry_after(ttl: int, fallback: int) -> int:
    """将 Redis TTL 规范为有效的剩余秒数"""
    if ttl is None or ttl < 0:
        return max(fallback, 1)
    return max(int(ttl), 1)


def format_retry_message(retry_after_seconds: int) -> str:
    """生成带剩余等待时间的提示文案"""
    if retry_after_seconds >= 60:
        minutes = max(1, math.ceil(retry_after_seconds / 60))
        return f"请求过于频繁，请 {minutes} 分钟后再试"
    return f"请求过于频繁，请 {retry_after_seconds} 秒后再试"


def raise_rate_limit(retry_after_seconds: int, *, fallback_window: int) -> None:
    """抛出带 Retry-After 与结构化 detail 的 429 响应"""
    retry_after = normalize_retry_after(retry_after_seconds, fallback_window)
    message = format_retry_message(retry_after)
    raise HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail={
            "message": message,
            "retryAfterSeconds": retry_after,
            "retryAfterMinutes": max(1, math.ceil(retry_after / 60))
            if retry_after >= 60
            else 0,
        },
        headers={"Retry-After": str(retry_after)},
    )
