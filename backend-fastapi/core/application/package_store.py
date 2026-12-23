#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""应用包临时存储与导入任务状态（Redis，多 worker 共享；失败时回退内存）"""
from __future__ import annotations

import base64
import json
import logging
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

from app.config import settings

logger = logging.getLogger(__name__)

PACKAGE_TTL_SECONDS = 30 * 60
TASK_TTL_SECONDS = 60 * 60
_KEY_PREFIX = f"{settings.CACHE_PREFIX}app_import:"


@dataclass
class StoredPackage:
    data: bytes
    created_at: float = field(default_factory=time.time)


@dataclass
class ImportTask:
    task_id: str
    status: str = "pending"
    progress: int = 0
    total: int = 0
    current_ref: str = ""
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    items: list = field(default_factory=list)
    logs: list = field(default_factory=list)
    success_count: int = 0
    skipped_count: int = 0
    failed_count: int = 0


_packages: Dict[str, StoredPackage] = {}
_tasks: Dict[str, ImportTask] = {}


def _pkg_key(token: str) -> str:
    return f"{_KEY_PREFIX}pkg:{token}"


def _task_key(task_id: str) -> str:
    return f"{_KEY_PREFIX}task:{task_id}"


async def _redis():
    from utils.redis import RedisClient

    return await RedisClient.get_client()


def _cleanup_expired_memory() -> None:
    now = time.time()
    for k in [k for k, v in _packages.items() if now - v.created_at > PACKAGE_TTL_SECONDS]:
        _packages.pop(k, None)


async def store_package(data: bytes) -> str:
    token = str(uuid.uuid4())
    encoded = base64.b64encode(data).decode("ascii")
    try:
        redis = await _redis()
        await redis.set(_pkg_key(token), encoded, ex=PACKAGE_TTL_SECONDS)
        return token
    except Exception as exc:
        logger.warning("Redis 不可用，应用包回退到进程内存: %s", exc)
        _cleanup_expired_memory()
        _packages[token] = StoredPackage(data=data)
        return token


async def get_package(token: str) -> Optional[bytes]:
    try:
        redis = await _redis()
        encoded = await redis.get(_pkg_key(token))
        if encoded:
            return base64.b64decode(encoded)
    except Exception as exc:
        logger.warning("Redis 读取应用包失败，尝试内存回退: %s", exc)

    _cleanup_expired_memory()
    stored = _packages.get(token)
    if not stored:
        return None
    if time.time() - stored.created_at > PACKAGE_TTL_SECONDS:
        _packages.pop(token, None)
        return None
    return stored.data


async def remove_package(token: str) -> None:
    try:
        redis = await _redis()
        await redis.delete(_pkg_key(token))
    except Exception as exc:
        logger.warning("Redis 删除应用包失败: %s", exc)
    _packages.pop(token, None)


def _task_to_dict(task: ImportTask) -> Dict[str, Any]:
    return asdict(task)


def _task_from_dict(data: Dict[str, Any]) -> ImportTask:
    return ImportTask(
        task_id=data.get("task_id") or "",
        status=data.get("status") or "pending",
        progress=int(data.get("progress") or 0),
        total=int(data.get("total") or 0),
        current_ref=data.get("current_ref") or "",
        result=data.get("result"),
        error=data.get("error"),
        items=list(data.get("items") or []),
        logs=list(data.get("logs") or []),
        success_count=int(data.get("success_count") or 0),
        skipped_count=int(data.get("skipped_count") or 0),
        failed_count=int(data.get("failed_count") or 0),
    )


async def _save_task(task: ImportTask) -> None:
    payload = json.dumps(_task_to_dict(task), ensure_ascii=False, default=str)
    try:
        redis = await _redis()
        await redis.set(_task_key(task.task_id), payload, ex=TASK_TTL_SECONDS)
        return
    except Exception as exc:
        logger.warning("Redis 写入导入任务失败，回退内存: %s", exc)
    _tasks[task.task_id] = task


async def create_task() -> str:
    task_id = str(uuid.uuid4())
    task = ImportTask(task_id=task_id)
    await _save_task(task)
    return task_id


async def get_task(task_id: str) -> Optional[ImportTask]:
    try:
        redis = await _redis()
        raw = await redis.get(_task_key(task_id))
        if raw:
            return _task_from_dict(json.loads(raw))
    except Exception as exc:
        logger.warning("Redis 读取导入任务失败，尝试内存回退: %s", exc)
    return _tasks.get(task_id)


async def update_task(task_id: str, **kwargs) -> None:
    task = await get_task(task_id)
    if not task:
        return
    for key, value in kwargs.items():
        if hasattr(task, key):
            setattr(task, key, value)
    await _save_task(task)


async def append_task_log(
    task_id: str,
    *,
    ref: str,
    status: str,
    message: str = "",
) -> None:
    """追加或更新任务日志。

    同一 ref 从 running → success/failed/skipped 时覆盖原 running 行，
    避免前端同时出现「处理中」与「成功」。
    """
    task = await get_task(task_id)
    if not task:
        return
    entry = {
        "ref": ref,
        "status": status,
        "message": message,
        "ts": time.time(),
    }
    replaced = False
    for i in range(len(task.logs) - 1, -1, -1):
        prev = task.logs[i]
        if prev.get("ref") != ref:
            continue
        # 终态覆盖 running；重复 running 更新同一行
        if prev.get("status") == "running":
            task.logs[i] = entry
            replaced = True
            break
    if not replaced:
        task.logs.append(entry)
    if len(task.logs) > 500:
        task.logs = task.logs[-500:]
    await _save_task(task)


async def append_task_item(task_id: str, item: Dict[str, Any]) -> None:
    task = await get_task(task_id)
    if not task:
        return
    task.items.append(item)
    status = item.get("status")
    if status == "success":
        task.success_count += 1
    elif status == "skipped":
        task.skipped_count += 1
    elif status == "failed":
        task.failed_count += 1
    await _save_task(task)
