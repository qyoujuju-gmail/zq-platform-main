#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""导入任务日志：running 应被终态覆盖"""
import asyncio
from unittest.mock import AsyncMock, patch

from core.application import package_store as ps


def test_append_task_log_replaces_running_with_success():
    async def _run():
        with patch.object(ps, "_redis", AsyncMock(side_effect=RuntimeError("no redis"))):
            task_id = await ps.create_task()
            await ps.append_task_log(task_id, ref="menu:_all", status="running")
            await ps.append_task_log(
                task_id, ref="menu:_all", status="success", message="导入 16 条菜单"
            )
            task = await ps.get_task(task_id)
            assert task is not None
            menu_logs = [x for x in task.logs if x.get("ref") == "menu:_all"]
            assert len(menu_logs) == 1
            assert menu_logs[0]["status"] == "success"
            assert menu_logs[0]["message"] == "导入 16 条菜单"

    asyncio.run(_run())
