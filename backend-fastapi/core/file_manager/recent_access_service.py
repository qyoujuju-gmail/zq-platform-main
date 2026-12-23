#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""用户最近打开服务"""
import logging
from datetime import datetime
from typing import Dict, List, Optional, Sequence, Tuple

from sqlalchemy import or_, select, update as sa_update, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.timezone import APP_TIMEZONE
from core.file_manager.access_service import AccessService
from core.file_manager.model import FileManager
from core.file_manager.recent_access_model import FileRecentAccess

logger = logging.getLogger(__name__)


def _now_naive() -> datetime:
    """应用时区墙钟时间（naive），与 CSTDatetime 序列化一致。"""
    return datetime.now(APP_TIMEZONE).replace(tzinfo=None)


class FileRecentAccessService:
    """记录并查询当前用户最近打开的文件"""

    MAX_PER_USER = 100

    @classmethod
    async def touch(
        cls,
        db: AsyncSession,
        *,
        user_id: str,
        file_id: str,
        commit: bool = True,
    ) -> Optional[FileRecentAccess]:
        """记录一次打开；失败不阻断主流程（调用方可吞异常）。"""
        if not user_id or not file_id:
            return None

        try:
            row = await cls._upsert_touch(db, user_id=user_id, file_id=file_id)
            if row is None:
                return None

            # prune 前先清孤儿，避免已删文件占槽挤掉有效记录
            await cls._cleanup_orphan_rows(db, user_id, commit=False)
            await cls._prune(db, user_id, commit=False)
            if commit:
                await db.commit()
                await db.refresh(row)
            return row
        except Exception:
            logger.exception("记录最近打开失败 file_id=%s user_id=%s", file_id, user_id)
            if commit:
                try:
                    await db.rollback()
                except Exception:
                    pass
            return None

    @classmethod
    async def _upsert_touch(
        cls,
        db: AsyncSession,
        *,
        user_id: str,
        file_id: str,
    ) -> Optional[FileRecentAccess]:
        """插入或更新；并发唯一约束冲突时重试一次。"""
        now = _now_naive()
        for attempt in range(2):
            result = await db.execute(
                select(FileRecentAccess).where(
                    FileRecentAccess.user_id == user_id,
                    FileRecentAccess.file_id == file_id,
                ).limit(1)
            )
            row = result.scalar_one_or_none()
            if row:
                row.is_deleted = False
                row.last_accessed_at = now
                row.access_count = (row.access_count or 0) + 1
                row.sys_modifier_id = user_id
                await db.flush()
                return row

            row = FileRecentAccess(
                user_id=user_id,
                file_id=file_id,
                last_accessed_at=now,
                access_count=1,
                sys_creator_id=user_id,
                sys_modifier_id=user_id,
            )
            db.add(row)
            try:
                await db.flush()
                return row
            except IntegrityError:
                await db.rollback()
                if attempt == 0:
                    continue
                logger.warning(
                    "最近打开并发写入冲突 file_id=%s user_id=%s",
                    file_id,
                    user_id,
                )
                return None
        return None

    @classmethod
    async def _cleanup_orphan_rows(
        cls,
        db: AsyncSession,
        user_id: str,
        *,
        commit: bool = False,
    ) -> None:
        """软删：文件已删/不存在/非 file 的最近记录，避免占满 100 槽位却不展示。"""
        result = await db.execute(
            select(FileRecentAccess.id)
            .outerjoin(FileManager, FileManager.id == FileRecentAccess.file_id)
            .where(
                FileRecentAccess.user_id == user_id,
                FileRecentAccess.is_deleted == False,  # noqa: E712
                or_(
                    FileManager.id.is_(None),
                    FileManager.is_deleted == True,  # noqa: E712
                    FileManager.deleted_at.isnot(None),
                    FileManager.type != "file",
                ),
            )
        )
        orphan_ids = [row[0] for row in result.all()]
        if not orphan_ids:
            return

        await db.execute(
            sa_update(FileRecentAccess)
            .where(FileRecentAccess.id.in_(orphan_ids))
            .values(is_deleted=True, sys_modifier_id=user_id)
        )
        if commit:
            await db.commit()

    @classmethod
    async def _prune(
        cls,
        db: AsyncSession,
        user_id: str,
        *,
        commit: bool = False,
    ) -> None:
        """每用户最多保留 MAX_PER_USER 条，超出按最旧软删。"""
        count_result = await db.execute(
            select(func.count(FileRecentAccess.id)).where(
                FileRecentAccess.user_id == user_id,
                FileRecentAccess.is_deleted == False,  # noqa: E712
            )
        )
        total = count_result.scalar() or 0
        overflow = total - cls.MAX_PER_USER
        if overflow <= 0:
            return

        old_result = await db.execute(
            select(FileRecentAccess.id)
            .where(
                FileRecentAccess.user_id == user_id,
                FileRecentAccess.is_deleted == False,  # noqa: E712
            )
            .order_by(
                FileRecentAccess.last_accessed_at.asc(),
                FileRecentAccess.sys_create_datetime.asc(),
            )
            .limit(overflow)
        )
        old_ids = [row[0] for row in old_result.all()]
        if not old_ids:
            return

        await db.execute(
            sa_update(FileRecentAccess)
            .where(FileRecentAccess.id.in_(old_ids))
            .values(is_deleted=True, sys_modifier_id=user_id)
        )
        if commit:
            await db.commit()

    @classmethod
    def _filter_and_sort_pairs(
        cls,
        pairs: List[Tuple[FileRecentAccess, FileManager]],
        *,
        file_kinds: Optional[Sequence[str]] = None,
        sort_by: str = "default",
        sort_order: str = "desc",
    ) -> List[Tuple[FileRecentAccess, FileManager]]:
        """按类型筛选后排序。default = 按最近打开时间。"""
        from core.file_manager.browse_query import (
            filter_items_by_kinds,
            sort_items_in_memory,
        )

        rows = list(pairs)
        if file_kinds:
            allowed = {fm.id for fm in filter_items_by_kinds(
                (fm for _, fm in rows), file_kinds
            )}
            rows = [(r, fm) for r, fm in rows if fm.id in allowed]

        ascending = sort_order == "asc"
        if sort_by == "default":
            rows.sort(
                key=lambda p: (
                    p[0].last_accessed_at or datetime.min,
                    (p[1].name or "").lower(),
                ),
                reverse=not ascending,
            )
            return rows

        sorted_files = sort_items_in_memory(
            [fm for _, fm in rows], sort_by, sort_order
        )
        recent_by_id = {fm.id: recent for recent, fm in rows}
        return [
            (recent_by_id[fm.id], fm)
            for fm in sorted_files
            if fm.id in recent_by_id
        ]

    @classmethod
    async def list_for_user(
        cls,
        db: AsyncSession,
        *,
        user_id: str,
        is_superuser: bool = False,
        page: int = 1,
        page_size: int = 50,
        file_kinds: Optional[Sequence[str]] = None,
        sort_by: str = "default",
        sort_order: str = "desc",
    ) -> Tuple[List[Tuple[FileRecentAccess, FileManager]], int, Dict[str, str], Dict[str, List[Dict[str, str]]], Dict[str, str]]:
        """
        返回:
          items: [(recent_row, file_obj), ...]
          total
          access_map: file_id -> permission
          breadcrumbs: file_id -> [{id,name}, ...]
          layout_hints: file_id -> mine|shared
        """
        if not user_id and not is_superuser:
            return [], 0, {}, {}, {}

        page = max(1, page)
        page_size = max(1, min(page_size, 100))

        # 先清掉已删/孤儿记录，避免占满槽位却列表为空
        if user_id:
            try:
                await cls._cleanup_orphan_rows(db, user_id, commit=True)
            except Exception:
                logger.exception("清理孤儿最近打开记录失败")
                try:
                    await db.rollback()
                except Exception:
                    pass

        # 多取一批，过滤无权限/已删后再分页，避免空洞；上限 100 条所以可一次取全
        fetch_limit = cls.MAX_PER_USER
        result = await db.execute(
            select(FileRecentAccess, FileManager)
            .join(
                FileManager,
                FileManager.id == FileRecentAccess.file_id,
            )
            .where(
                FileRecentAccess.user_id == user_id,
                FileRecentAccess.is_deleted == False,  # noqa: E712
                FileManager.is_deleted == False,  # noqa: E712
                FileManager.deleted_at.is_(None),
                FileManager.type == "file",
            )
            .order_by(FileRecentAccess.last_accessed_at.desc())
            .limit(fetch_limit)
        )
        pairs = list(result.all())

        # 清理已删文件残留（join 已过滤，这里处理 file 不存在的孤儿）
        # join 内连接即可；额外清理无权项
        files = [fm for _, fm in pairs]
        access_map = await AccessService.batch_resolve(
            db, files, user_id, is_superuser=is_superuser
        )

        visible_pairs: List[Tuple[FileRecentAccess, FileManager]] = []
        stale_ids: List[str] = []
        for recent, fm in pairs:
            access = access_map.get(fm.id)
            if access and access.can_view:
                visible_pairs.append((recent, fm))
            else:
                stale_ids.append(recent.id)

        if stale_ids:
            try:
                await db.execute(
                    sa_update(FileRecentAccess)
                    .where(FileRecentAccess.id.in_(stale_ids))
                    .values(is_deleted=True, sys_modifier_id=user_id)
                )
                await db.commit()
            except Exception:
                logger.exception("清理无权最近打开记录失败")
                try:
                    await db.rollback()
                except Exception:
                    pass

        visible_pairs = cls._filter_and_sort_pairs(
            visible_pairs,
            file_kinds=file_kinds,
            sort_by=sort_by,
            sort_order=sort_order,
        )

        total = len(visible_pairs)
        start = (page - 1) * page_size
        end = start + page_size
        page_pairs = visible_pairs[start:end]

        page_files = [fm for _, fm in page_pairs]
        page_access = {
            fid: access_map[fid]
            for fid in (f.id for f in page_files)
            if fid in access_map
        }

        breadcrumbs, layout_hints = await cls._build_breadcrumbs_and_hints(
            db,
            page_files,
            user_id=user_id,
            is_superuser=is_superuser,
            access_map=page_access,
        )

        perm_map = {
            fid: (acc.permission or "view")
            for fid, acc in page_access.items()
        }

        return page_pairs, total, perm_map, breadcrumbs, layout_hints

    @classmethod
    async def _build_breadcrumbs_and_hints(
        cls,
        db: AsyncSession,
        items: Sequence[FileManager],
        *,
        user_id: Optional[str],
        is_superuser: bool,
        access_map: dict,
    ) -> Tuple[Dict[str, List[Dict[str, str]]], Dict[str, str]]:
        if not items:
            return {}, {}

        by_id = await AccessService._load_ancestors(db, list(items))
        breadcrumbs: Dict[str, List[Dict[str, str]]] = {}
        hints: Dict[str, str] = {}

        for item in items:
            chain_ids = AccessService._ancestor_chain_ids(item, by_id)
            crumbs: List[Dict[str, str]] = []
            for nid in reversed(chain_ids[1:]):
                node = by_id.get(nid)
                if node:
                    crumbs.append({"id": node.id, "name": node.name})
            breadcrumbs[item.id] = crumbs

            if is_superuser:
                hints[item.id] = "mine"
                continue
            access = access_map.get(item.id)
            if access and access.permission == "owner":
                hints[item.id] = "mine"
                continue
            if user_id and item.sys_creator_id == user_id:
                hints[item.id] = "mine"
                continue
            if user_id and any(
                (by_id.get(nid) and by_id[nid].sys_creator_id == user_id)
                for nid in chain_ids[1:]
            ):
                hints[item.id] = "mine"
                continue
            hints[item.id] = "shared"

        return breadcrumbs, hints

    @classmethod
    async def remove(
        cls,
        db: AsyncSession,
        *,
        user_id: str,
        file_id: str,
    ) -> bool:
        result = await db.execute(
            sa_update(FileRecentAccess)
            .where(
                FileRecentAccess.user_id == user_id,
                FileRecentAccess.file_id == file_id,
                FileRecentAccess.is_deleted == False,  # noqa: E712
            )
            .values(is_deleted=True, sys_modifier_id=user_id)
        )
        await db.commit()
        return (result.rowcount or 0) > 0

    @classmethod
    async def clear(
        cls,
        db: AsyncSession,
        *,
        user_id: str,
    ) -> int:
        result = await db.execute(
            sa_update(FileRecentAccess)
            .where(
                FileRecentAccess.user_id == user_id,
                FileRecentAccess.is_deleted == False,  # noqa: E712
            )
            .values(is_deleted=True, sys_modifier_id=user_id)
        )
        await db.commit()
        return result.rowcount or 0
