#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""文件活动日志服务"""
import logging
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select, func, update as sa_update
from sqlalchemy.ext.asyncio import AsyncSession

from core.file_manager.activity_model import FileActivity
from utils.context import get_current_user_id_from_context

logger = logging.getLogger(__name__)


class FileActivityActions:
    UPLOAD = "upload"
    UPLOAD_REPLACE = "upload_replace"
    DOWNLOAD = "download"
    RENAME = "rename"
    MOVE = "move"
    DELETE = "delete"
    RESTORE = "restore"
    PURGE = "purge"
    SET_PUBLIC = "set_public"
    COLLABORATOR_ADD = "collaborator_add"
    COLLABORATOR_UPDATE = "collaborator_update"
    COLLABORATOR_REMOVE = "collaborator_remove"
    OFFICE_SAVE = "office_save"
    CODE_SAVE = "code_save"
    VERSION_ROLLBACK = "version_rollback"
    SHARE_LINK_CREATE = "share_link_create"
    SHARE_LINK_REVOKE = "share_link_revoke"
    SHARE_LINK_ACCESS = "share_link_access"


class FileActivityService:
    """文件活动日志（失败不阻断主流程）"""

    MAX_ACTIVITIES_PER_FILE = 500

    @classmethod
    async def log(
        cls,
        db: AsyncSession,
        *,
        file_id: str,
        action: str,
        operator_id: Optional[str] = None,
        operator_name: Optional[str] = None,
        comment: str = "",
        extra_data: Optional[Dict[str, Any]] = None,
        ip_address: str = "",
        commit: bool = True,
    ) -> Optional[FileActivity]:
        try:
            if not operator_id:
                operator_id = get_current_user_id_from_context()
            if not operator_name and operator_id:
                operator_name = await cls._resolve_operator_name(db, operator_id)

            async def _write() -> FileActivity:
                row = FileActivity(
                    file_id=file_id,
                    action=action,
                    operator_id=operator_id,
                    operator_name=operator_name or "",
                    comment=comment or "",
                    extra_data=extra_data or {},
                    ip_address=ip_address or "",
                    sys_creator_id=operator_id,
                    sys_modifier_id=operator_id,
                )
                db.add(row)
                await db.flush()
                await cls._prune(db, file_id, commit=False)
                return row

            if commit:
                row = await _write()
                await db.commit()
                await db.refresh(row)
                return row

            # 嵌套事务：失败只回滚本条活动，不破坏外层业务事务
            async with db.begin_nested():
                row = await _write()
            return row
        except Exception:
            logger.exception("Failed to write file activity: file_id=%s action=%s", file_id, action)
            if commit:
                try:
                    await db.rollback()
                except Exception:
                    pass
            return None

    @classmethod
    async def _resolve_operator_name(cls, db: AsyncSession, user_id: str) -> str:
        try:
            from core.user.model import User

            result = await db.execute(
                select(User.name, User.username).where(
                    User.id == user_id,
                    User.is_deleted == False,  # noqa: E712
                )
            )
            row = result.first()
            if not row:
                return ""
            return row[0] or row[1] or ""
        except Exception:
            return ""

    @classmethod
    async def _prune(cls, db: AsyncSession, file_id: str, commit: bool = True) -> None:
        result = await db.execute(
            select(FileActivity.id)
            .where(
                FileActivity.file_id == file_id,
                FileActivity.is_deleted == False,  # noqa: E712
            )
            .order_by(FileActivity.sys_create_datetime.desc())
            .offset(cls.MAX_ACTIVITIES_PER_FILE)
        )
        old_ids = [r[0] for r in result.all()]
        if not old_ids:
            return
        await db.execute(
            sa_update(FileActivity)
            .where(FileActivity.id.in_(old_ids))
            .values(is_deleted=True)
        )
        if commit:
            await db.commit()
        else:
            await db.flush()

    @classmethod
    async def list_by_file(
        cls,
        db: AsyncSession,
        file_id: str,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[FileActivity], int]:
        conditions = [
            FileActivity.file_id == file_id,
            FileActivity.is_deleted == False,  # noqa: E712
        ]
        total = (
            await db.execute(select(func.count(FileActivity.id)).where(*conditions))
        ).scalar() or 0
        offset = max(page - 1, 0) * page_size
        result = await db.execute(
            select(FileActivity)
            .where(*conditions)
            .order_by(FileActivity.sys_create_datetime.desc())
            .offset(offset)
            .limit(page_size)
        )
        return list(result.scalars().all()), total

    @classmethod
    async def soft_delete_by_file(cls, db: AsyncSession, file_id: str, commit: bool = True) -> None:
        await db.execute(
            sa_update(FileActivity)
            .where(
                FileActivity.file_id == file_id,
                FileActivity.is_deleted == False,  # noqa: E712
            )
            .values(is_deleted=True)
        )
        if commit:
            await db.commit()
        else:
            await db.flush()
