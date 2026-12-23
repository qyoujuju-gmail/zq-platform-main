#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""文件库分类浏览 API（我的视频/图片/音频/文档）"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.base_schema import PaginatedResponse
from app.database import get_db
from core.file_manager.access_service import AccessService
from core.file_manager.library_service import FileLibraryService, VALID_LIBRARY_KINDS
from core.file_manager.schema import FileSearchResultItem

router = APIRouter(prefix="/file_manager", tags=["文件库分类"])


def _build_library_item(
    item,
    *,
    path_breadcrumb=None,
    my_permission: Optional[str] = None,
    layout_hint: str = "mine",
    creator_name: Optional[str] = None,
    modifier_name: Optional[str] = None,
) -> dict:
    updated = item.sys_update_datetime or item.sys_create_datetime
    crumbs = path_breadcrumb or []
    parent_name = crumbs[-1]["name"] if crumbs else None
    return {
        "id": item.id,
        "name": item.name,
        "file_type": item.type,
        "parent_id": item.parent_id,
        "parent_name": parent_name,
        "path": item.path or "",
        "file_size": item.size or 0,
        "file_ext": item.file_ext,
        "mime_type": item.mime_type,
        "storage_type": item.storage_type or "local",
        "storage_path": item.storage_path or "",
        "url": item.url,
        "thumbnail_url": item.thumbnail_url,
        "md5": item.md5,
        "is_public": bool(item.is_public),
        "download_count": item.download_count or 0,
        "is_system": item.is_system or False,
        "source": item.source,
        "sys_creator_id": item.sys_creator_id,
        "sys_modifier_id": getattr(item, "sys_modifier_id", None),
        "creator_name": creator_name,
        "modifier_name": modifier_name,
        "has_children": False,
        "my_permission": my_permission,
        "updated_time": updated.isoformat() if updated else None,
        "sys_create_datetime": item.sys_create_datetime,
        "sys_update_datetime": item.sys_update_datetime,
        "path_breadcrumb": crumbs,
        "layout_hint": layout_hint,
    }


@router.get(
    "/library/{kind}",
    response_model=PaginatedResponse[FileSearchResultItem],
    summary="按类型浏览我的文件（视频/图片/音频/文档）",
)
async def list_library(
    kind: str,
    request: Request,
    page: int = Query(1, ge=1),
    pageSize: int = Query(50, ge=1, le=100, alias="pageSize"),
    name: Optional[str] = Query(None, description="按文件名筛选"),
    sort_by: Optional[str] = Query(
        "default", alias="sortBy", description="排序字段"
    ),
    sort_order: Optional[str] = Query(
        "desc", alias="sortOrder", description="排序方向"
    ),
    db: AsyncSession = Depends(get_db),
):
    from core.file_manager.browse_query import parse_sort

    user_id = getattr(request.state, "user_id", None)
    is_superuser = getattr(request.state, "is_superuser", False)
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    normalized = FileLibraryService.normalize_kind(kind)
    if not normalized or normalized not in VALID_LIBRARY_KINDS:
        raise HTTPException(
            status_code=400,
            detail="无效的分类，支持: video/image/audio/document",
        )

    field, order = parse_sort(sort_by, sort_order)
    items, total, access_map, breadcrumbs, hints = await FileLibraryService.list_mine(
        db,
        user_id=user_id,
        kind=normalized,
        is_superuser=is_superuser,
        name=name,
        page=page,
        page_size=pageSize,
        sort_by=field,
        sort_order=order,
    )

    from core.file_manager.user_names import batch_user_display_names, collect_user_ids

    name_map = await batch_user_display_names(db, collect_user_ids(items))
    result = [
        _build_library_item(
            item,
            path_breadcrumb=breadcrumbs.get(item.id, []),
            my_permission=AccessService.my_permission_label(access_map.get(item.id))
            or "owner",
            layout_hint=hints.get(item.id, "mine"),
            creator_name=name_map.get(item.sys_creator_id),
            modifier_name=name_map.get(getattr(item, "sys_modifier_id", None)),
        )
        for item in items
    ]
    return PaginatedResponse(items=result, total=total)
