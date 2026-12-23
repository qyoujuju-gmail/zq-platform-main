#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""文件版本历史服务"""
import io
import logging
from typing import List, Optional, Tuple

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from core.file_manager.model import FileManager
from core.file_manager.storage_backends import get_storage_backend
from core.file_manager.version_model import FileVersion
from utils.context import get_current_user_id_from_context

logger = logging.getLogger(__name__)


class FileVersionService:
    """文件内容版本快照"""

    MAX_VERSIONS_PER_FILE = 50

    @classmethod
    async def get_next_version(cls, db: AsyncSession, file_id: str) -> int:
        # 含软删行：避免 (file_id, version) 唯一约束冲突
        result = await db.execute(
            select(func.coalesce(func.max(FileVersion.version), 0)).where(
                FileVersion.file_id == file_id,
            )
        )
        return (result.scalar() or 0) + 1

    @classmethod
    async def get_latest(cls, db: AsyncSession, file_id: str) -> Optional[FileVersion]:
        result = await db.execute(
            select(FileVersion)
            .where(
                FileVersion.file_id == file_id,
                FileVersion.is_deleted == False,  # noqa: E712
            )
            .order_by(FileVersion.version.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    @classmethod
    async def create_from_snapshot(
        cls,
        db: AsyncSession,
        *,
        file_id: str,
        name: str,
        storage_type: str,
        storage_path: str,
        size: int,
        md5: Optional[str],
        mime_type: Optional[str],
        file_ext: Optional[str],
        source: str,
        operator_id: Optional[str] = None,
        change_summary: Optional[str] = None,
        skip_same_md5: bool = True,
        commit: bool = True,
    ) -> Optional[FileVersion]:
        """将已存在的物理文件登记为历史版本（不复制 blob）"""
        if not storage_path:
            return None

        if skip_same_md5 and md5:
            latest = await cls.get_latest(db, file_id)
            if latest and latest.md5 == md5 and latest.size == size:
                logger.info(
                    "Skip version snapshot (same md5): file_id=%s md5=%s",
                    file_id,
                    md5,
                )
                return None

        if not operator_id:
            operator_id = get_current_user_id_from_context()

        def _is_version_conflict(exc: Exception) -> bool:
            msg = str(exc).lower()
            return "uq_file_version" in msg or "unique" in msg

        # 并发下可能撞 (file_id, version) 唯一约束：用 savepoint 重试，避免毁掉外层事务
        last_error: Optional[Exception] = None
        row: Optional[FileVersion] = None
        for _ in range(3):
            version_num = await cls.get_next_version(db, file_id)
            candidate = FileVersion(
                file_id=file_id,
                version=version_num,
                name=name,
                storage_type=storage_type or "local",
                storage_path=storage_path,
                size=size or 0,
                md5=md5,
                mime_type=mime_type,
                file_ext=file_ext,
                source=source,
                change_summary=change_summary,
                operator_id=operator_id,
                sys_creator_id=operator_id,
                sys_modifier_id=operator_id,
            )
            try:
                async with db.begin_nested():
                    db.add(candidate)
                    await db.flush()
                row = candidate
                last_error = None
                break
            except Exception as e:
                last_error = e
                row = None
                if not _is_version_conflict(e):
                    raise

        if last_error is not None or row is None:
            raise last_error or RuntimeError("create version failed")

        if commit:
            await db.commit()
            await db.refresh(row)

        await cls.prune(db, file_id, commit=commit)
        return row

    @classmethod
    async def create_from_current_file(
        cls,
        db: AsyncSession,
        file_obj: FileManager,
        *,
        source: str,
        operator_id: Optional[str] = None,
        change_summary: Optional[str] = None,
        skip_same_md5: bool = True,
        commit: bool = True,
    ) -> Optional[FileVersion]:
        return await cls.create_from_snapshot(
            db,
            file_id=file_obj.id,
            name=file_obj.name,
            storage_type=file_obj.storage_type,
            storage_path=file_obj.storage_path,
            size=int(file_obj.size or 0),
            md5=file_obj.md5,
            mime_type=file_obj.mime_type,
            file_ext=file_obj.file_ext,
            source=source,
            operator_id=operator_id,
            change_summary=change_summary,
            skip_same_md5=skip_same_md5,
            commit=commit,
        )

    @classmethod
    async def list_versions(
        cls,
        db: AsyncSession,
        file_id: str,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[FileVersion], int]:
        conditions = [
            FileVersion.file_id == file_id,
            FileVersion.is_deleted == False,  # noqa: E712
        ]
        total = (
            await db.execute(select(func.count(FileVersion.id)).where(*conditions))
        ).scalar() or 0
        offset = max(page - 1, 0) * page_size
        result = await db.execute(
            select(FileVersion)
            .where(*conditions)
            .order_by(FileVersion.version.desc())
            .offset(offset)
            .limit(page_size)
        )
        return list(result.scalars().all()), total

    @classmethod
    async def get_version(
        cls,
        db: AsyncSession,
        file_id: str,
        version: int,
    ) -> Optional[FileVersion]:
        result = await db.execute(
            select(FileVersion).where(
                FileVersion.file_id == file_id,
                FileVersion.version == version,
                FileVersion.is_deleted == False,  # noqa: E712
            )
        )
        return result.scalar_one_or_none()

    @classmethod
    async def prune(cls, db: AsyncSession, file_id: str, commit: bool = True) -> None:
        result = await db.execute(
            select(FileVersion)
            .where(
                FileVersion.file_id == file_id,
                FileVersion.is_deleted == False,  # noqa: E712
            )
            .order_by(FileVersion.version.desc())
            .offset(cls.MAX_VERSIONS_PER_FILE)
        )
        old_rows = list(result.scalars().all())
        if not old_rows:
            return

        storage = get_storage_backend()
        for row in old_rows:
            row.is_deleted = True
        await db.flush()
        for row in old_rows:
            await cls._maybe_delete_version_storage(db, storage, row.storage_path)

        if commit:
            await db.commit()
        else:
            await db.flush()

    @classmethod
    async def _maybe_delete_version_storage(
        cls,
        db: AsyncSession,
        storage,
        storage_path: str,
    ) -> None:
        if not storage_path:
            return
        # 仍被任意文件记录引用（含回收站，避免秒传共享 path 被误删导致无法恢复）
        live = await db.execute(
            select(func.count(FileManager.id)).where(
                FileManager.storage_path == storage_path,
                FileManager.type == "file",
            )
        )
        if (live.scalar() or 0) > 0:
            return
        # 仍被其他未删版本引用
        other = await db.execute(
            select(func.count(FileVersion.id)).where(
                FileVersion.storage_path == storage_path,
                FileVersion.is_deleted == False,  # noqa: E712
            )
        )
        if (other.scalar() or 0) > 0:
            return
        try:
            storage.delete(storage_path)
        except Exception:
            logger.warning("Failed to delete version storage: %s", storage_path, exc_info=True)

    @classmethod
    async def rollback(
        cls,
        db: AsyncSession,
        file_obj: FileManager,
        target_version: int,
        *,
        operator_id: Optional[str] = None,
    ) -> FileManager:
        """
        回滚：先把当前内容存为版本，再将目标版本内容复制为新 blob 写回当前行。
        """
        ver = await cls.get_version(db, file_obj.id, target_version)
        if not ver:
            raise ValueError("版本不存在")

        if not operator_id:
            operator_id = get_current_user_id_from_context()

        # 1) 当前内容打快照
        await cls.create_from_current_file(
            db,
            file_obj,
            source="rollback",
            operator_id=operator_id,
            change_summary=f"rollback to v{target_version}",
            skip_same_md5=False,
            commit=False,
        )

        storage = get_storage_backend()
        # 2) 读取目标版本内容并保存为新 path（避免与历史版本共享 path）
        content = cls._read_storage_bytes(storage, ver.storage_type, ver.storage_path)
        folder_path = ""
        if file_obj.parent_id:
            parent = await db.execute(
                select(FileManager).where(
                    FileManager.id == file_obj.parent_id,
                    FileManager.is_deleted == False,  # noqa: E712
                )
            )
            parent_obj = parent.scalar_one_or_none()
            if parent_obj and parent_obj.type == "folder":
                folder_path = parent_obj.path or ""

        bio = io.BytesIO(content)
        new_path, new_url = storage.save(bio, ver.name or file_obj.name, folder_path)

        file_obj.storage_path = new_path
        file_obj.url = new_url
        file_obj.size = ver.size or len(content)
        file_obj.md5 = ver.md5
        file_obj.mime_type = ver.mime_type or file_obj.mime_type
        file_obj.file_ext = ver.file_ext or file_obj.file_ext
        file_obj.office_key_version = (file_obj.office_key_version or 0) + 1
        file_obj.sys_modifier_id = operator_id

        await db.commit()
        await db.refresh(file_obj)
        return file_obj

    @classmethod
    def _read_storage_bytes(cls, storage, storage_type: str, storage_path: str) -> bytes:
        # 仅本地存储走文件系统；勿因 backend 碰巧有 get_full_path 而误读对象存储
        st = (storage_type or "local").lower()
        if st == "local" and hasattr(storage, "get_full_path"):
            try:
                full_path = storage.get_full_path(storage_path)
                with open(full_path, "rb") as f:
                    return f.read()
            except Exception:
                logger.warning(
                    "Local version read failed, fallback get_file_content: %s",
                    storage_path,
                    exc_info=True,
                )
        if hasattr(storage, "get_file_content"):
            resp = storage.get_file_content(storage_path)
            try:
                data = resp.read()
                return data
            finally:
                try:
                    resp.close()
                except Exception:
                    pass
                try:
                    resp.release_conn()
                except Exception:
                    pass
        raise FileNotFoundError(f"无法读取版本文件: {storage_path}")

    @classmethod
    async def soft_delete_by_file(cls, db: AsyncSession, file_id: str, commit: bool = True) -> None:
        result = await db.execute(
            select(FileVersion).where(
                FileVersion.file_id == file_id,
                FileVersion.is_deleted == False,  # noqa: E712
            )
        )
        rows = list(result.scalars().all())
        if not rows:
            return
        storage = get_storage_backend()
        for row in rows:
            row.is_deleted = True
        await db.flush()
        for row in rows:
            await cls._maybe_delete_version_storage(db, storage, row.storage_path)
        if commit:
            await db.commit()
        else:
            await db.flush()
