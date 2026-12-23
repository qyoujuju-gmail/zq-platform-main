#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
SSE 进度心跳：长时间无业务进度推送时周期性重发，避免反向代理空闲断开。
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any, Awaitable, Callable, Optional, Tuple

logger = logging.getLogger(__name__)

# 须明显小于常见反向代理 proxy_read_timeout（如 60s）
DEFAULT_HEARTBEAT_INTERVAL = 15.0

ProgressCallback = Callable[..., Awaitable[Any]]


class ProgressHeartbeat:
    """
    异步上下文：每隔 interval 秒若仍在运行，则用最近一次 update 的参数调用 on_progress。
    on_progress 为 None 时为空操作。
    """

    def __init__(
        self,
        on_progress: Optional[ProgressCallback],
        interval: float = DEFAULT_HEARTBEAT_INTERVAL,
    ) -> None:
        self.on_progress = on_progress
        self.interval = max(5.0, float(interval))
        self._args: Tuple[Any, ...] = ()
        self._stop = asyncio.Event()
        self._task: Optional[asyncio.Task] = None

    def update(self, *args: Any) -> None:
        """更新心跳时推送的进度参数（与 on_progress 签名一致）。"""
        self._args = args

    async def _loop(self) -> None:
        while True:
            try:
                await asyncio.wait_for(self._stop.wait(), timeout=self.interval)
                return
            except asyncio.TimeoutError:
                if not self.on_progress or not self._args:
                    continue
                try:
                    await self.on_progress(*self._args)
                except Exception:
                    logger.debug("SSE progress heartbeat failed", exc_info=True)

    async def __aenter__(self) -> "ProgressHeartbeat":
        if self.on_progress:
            self._task = asyncio.create_task(self._loop())
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        self._stop.set()
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
