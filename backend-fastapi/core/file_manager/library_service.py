#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""按媒体/文档类型浏览「我的」文件库（扁平列表，主流网盘分类）"""
from __future__ import annotations

from typing import Dict, List, Optional, Set, Tuple

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.file_manager.access_service import AccessService, AccessResult
from core.file_manager.model import FileManager
from core.file_manager.search_service import FILE_KIND_EXTS, FileSearchService

# API kind → 扩展名集合（与搜索 fileKind 对齐；document 对应 doc）
LIBRARY_KIND_EXTS: Dict[str, Set[str]] = {
    "video": set(FILE_KIND_EXTS["video"]),
    "image": set(FILE_KIND_EXTS["image"]),
    "audio": set(FILE_KIND_EXTS["audio"]),
    "document": set(FILE_KIND_EXTS["doc"]),
}

VALID_LIBRARY_KINDS = frozenset(LIBRARY_KIND_EXTS.keys())

# 兼容复数路径别名
LIBRARY_KIND_ALIASES: Dict[str, str] = {
    "video": "video",
    "videos": "video",
    "image": "image",
    "images": "image",
    "audio": "audio",
    "document": "document",
    "documents": "document",
    "doc": "document",
}


class FileLibraryService:
    """当前用户「我的空间」内文件按类型扁平浏览"""

    @classmethod
    def normalize_kind(cls, kind: str) -> Optional[str]:
        key = (kind or "").strip().lower()
        return LIBRARY_KIND_ALIASES.get(key)

    @classmethod
    def _ext_clause(cls, kind: str):
        exts = list(LIBRARY_KIND_EXTS[kind])
        dotted = [f".{e}" for e in exts]
        return and_(
            FileManager.type == "file",
            or_(
                func.lower(FileManager.file_ext).in_(exts),
                func.lower(FileManager.file_ext).in_(dotted),
            ),
        )

    @classmethod
    async def list_mine(
        cls,
        db: AsyncSession,
        *,
        user_id: str,
        kind: str,
        is_superuser: bool = False,
        name: Optional[str] = None,
        page: int = 1,
        page_size: int = 50,
        sort_by: str = "default",
        sort_order: str = "desc",
    ) -> Tuple[
        List[FileManager],
        int,
        Dict[str, AccessResult],
        Dict[str, List[Dict[str, str]]],
        Dict[str, str],
    ]:
        from core.file_manager.browse_query import build_browse_order_by, parse_sort

        # 「我的*」始终按当前用户隔离；无 user_id 时不返回（含超管未登录态）
        if not user_id:
            return [], 0, {}, {}, {}

        normalized = cls.normalize_kind(kind)
        if not normalized:
            return [], 0, {}, {}, {}

        page = max(1, page)
        page_size = max(1, min(page_size, 100))
        field, order = parse_sort(sort_by, sort_order)

        # 与搜索 scope=mine 一致：我创建的 + 我拥有文件夹子树（含协作者上传）
        visibility = await FileSearchService._build_visibility_clause(
            db, user_id=user_id, scope="mine"
        )
        if visibility is None:
            return [], 0, {}, {}, {}

        conditions = [
            FileManager.is_deleted == False,  # noqa: E712
            FileManager.deleted_at.is_(None),
            cls._ext_clause(normalized),
            visibility,
        ]
        if name and name.strip():
            from app.db_dialect import case_insensitive_like, escape_like

            escaped = escape_like(name.strip())
            conditions.append(
                case_insensitive_like(
                    FileManager.name, f"%{escaped}%", already_escaped=True
                )
            )

        where = and_(*conditions)
        count_result = await db.execute(
            select(func.count(FileManager.id)).where(where)
        )
        total = int(count_result.scalar() or 0)

        result = await db.execute(
            select(FileManager)
            .where(where)
            .order_by(*build_browse_order_by(field, order))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list(result.scalars().all())

        access_map = await AccessService.batch_resolve(
            db, items, user_id, is_superuser=is_superuser
        )
        breadcrumbs, layout_hints = (
            await FileSearchService._build_breadcrumbs_and_hints(
                db,
                items,
                user_id=user_id,
                is_superuser=is_superuser,
                access_map=access_map,
            )
        )
        # 保留面包屑算出的 mine|shared，供「定位到文件夹」切到正确视图
        return items, total, access_map, breadcrumbs, layout_hints
