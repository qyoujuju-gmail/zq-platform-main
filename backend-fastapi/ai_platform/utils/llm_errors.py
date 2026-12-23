"""将 LLM 供应商异常转成可展示给普通用户的文案。"""
from __future__ import annotations

from typing import Optional


def llm_error_to_user_message(exc: BaseException) -> str:
    """把模型调用失败转成用户可读说明，避免泄露供应商原始 JSON。"""
    text = str(exc) or ""
    lowered = text.lower()
    status = getattr(exc, "status_code", None)
    try:
        status = int(status) if status is not None else None
    except (TypeError, ValueError):
        status = None

    if (
        status == 402
        or "insufficient balance" in lowered
        or "insufficient_quota" in lowered
        or "exceeded your current quota" in lowered
    ):
        return "模型服务余额不足，请联系管理员充值后再试。"
    if (
        status in (401, 403)
        or "invalid api key" in lowered
        or "incorrect api key" in lowered
        or "authentication" in lowered
    ):
        return "模型服务认证失败，请联系管理员检查配置。"
    if status == 429 or "rate limit" in lowered or "too many requests" in lowered:
        return "模型服务请求过于频繁，请稍后再试。"
    if status is not None and status >= 500:
        return "模型服务暂时不可用，请稍后再试。"
    if "timeout" in lowered or "timed out" in lowered:
        return "模型服务响应超时，请稍后再试。"
    if "connect" in lowered or "connection" in lowered:
        return "无法连接模型服务，请稍后再试。"
    return "助手暂时无法回答，请稍后再试。"


def llm_error_code(exc: BaseException) -> Optional[str]:
    status = getattr(exc, "status_code", None)
    if status is None:
        return None
    return str(status)
