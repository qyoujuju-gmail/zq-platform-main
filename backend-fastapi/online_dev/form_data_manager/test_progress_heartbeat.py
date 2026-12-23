#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""SSE 进度心跳单测"""
from __future__ import annotations

import asyncio

from online_dev.form_data_manager.progress_heartbeat import ProgressHeartbeat


def test_progress_heartbeat_fires_while_idle():
    async def _run():
        calls: list[tuple] = []

        async def on_progress(*args):
            calls.append(args)

        async with ProgressHeartbeat(on_progress, interval=5.0) as hb:
            # __init__ 会把 interval 抬到 ≥5，测试中覆盖为短间隔
            hb.interval = 0.05
            hb.update(1, 10, "packing_files")
            await asyncio.sleep(0.18)

        assert len(calls) >= 2
        assert calls[0] == (1, 10, "packing_files")

    asyncio.run(_run())


def test_progress_heartbeat_noop_without_callback():
    async def _run():
        async with ProgressHeartbeat(None, interval=5.0) as hb:
            hb.update(1, 2, "generating")
            await asyncio.sleep(0.05)

    asyncio.run(_run())
