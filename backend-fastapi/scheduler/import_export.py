#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""定时任务 JSON 导入/导出"""
from __future__ import annotations

import logging
from typing import Any, Dict

from sqlalchemy.ext.asyncio import AsyncSession

from scheduler.model import SchedulerJob

logger = logging.getLogger(__name__)


class SchedulerImportExportException(Exception):
    pass


EXPORT_FIELDS = [
    "name", "code", "description", "group", "trigger_type",
    "cron_expression", "interval_seconds", "run_date",
    "task_func", "task_args", "task_kwargs",
    "priority", "max_instances", "max_retries", "timeout",
    "coalesce", "allow_concurrent", "remark", "sort",
]


def _job_to_export_dict(job: SchedulerJob) -> Dict[str, Any]:
    data = {field: getattr(job, field, None) for field in EXPORT_FIELDS}
    data["status"] = 0  # 导出时标记为禁用，导入后默认禁用
    return data


async def export_config(db: AsyncSession, job_id: str) -> Dict[str, Any]:
    from sqlalchemy import select
    result = await db.execute(
        select(SchedulerJob).where(
            SchedulerJob.id == job_id,
            SchedulerJob.is_deleted == False,  # noqa: E712
        )
    )
    job = result.scalar_one_or_none()
    if not job:
        raise SchedulerImportExportException("定时任务不存在")
    return _job_to_export_dict(job)


async def check_import(db: AsyncSession, code: str) -> Dict[str, Any]:
    from sqlalchemy import select
    code_exists = False
    if code:
        result = await db.execute(
            select(SchedulerJob.id).where(
                SchedulerJob.code == code,
                SchedulerJob.is_deleted == False,  # noqa: E712
            )
        )
        code_exists = result.scalar_one_or_none() is not None
    return {
        "code_exists": code_exists,
        "can_import": not code_exists,
    }


async def import_config(db: AsyncSession, data: Dict[str, Any]) -> SchedulerJob:
    code = (data.get("code") or "").strip()
    if not code or not data.get("name") or not data.get("task_func"):
        raise SchedulerImportExportException("缺少必要字段: name, code 或 task_func")

    check = await check_import(db, code)
    if check["code_exists"]:
        raise SchedulerImportExportException(f"定时任务编码已存在: {code}")

    job = SchedulerJob(
        application_id=data.get("application_id"),
        name=data["name"],
        code=code,
        description=data.get("description"),
        group=data.get("group") or "default",
        trigger_type=data.get("trigger_type") or "cron",
        cron_expression=data.get("cron_expression"),
        interval_seconds=data.get("interval_seconds"),
        run_date=data.get("run_date"),
        task_func=data["task_func"],
        task_args=data.get("task_args"),
        task_kwargs=data.get("task_kwargs"),
        status=0,
        priority=data.get("priority", 0),
        max_instances=data.get("max_instances", 1),
        max_retries=data.get("max_retries", 0),
        timeout=data.get("timeout"),
        coalesce=data.get("coalesce", True),
        allow_concurrent=data.get("allow_concurrent", False),
        remark=data.get("remark"),
        sort=data.get("sort", 0),
    )
    from app.base_service import BaseService
    BaseService.apply_create_audit_fields(job)
    db.add(job)
    await db.flush()
    await db.refresh(job)
    logger.info("定时任务导入成功（默认禁用）: %s", job.code)
    return job
