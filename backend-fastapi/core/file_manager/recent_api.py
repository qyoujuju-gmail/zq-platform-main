#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""最近打开 API"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.base_schema import PaginatedResponse
from app.database import get_db
from core.file_manager.access_service import AccessService
from core.file_manager.recent_access_service import FileRecentAccessService
from core.file_manager.schema import FileRecentOpenedItem
from core.file_manager.service import FileManagerService

router = APIRouter(prefix="/file_manager", tags=["最近打开"])


def _build_recent_item(
    recent,
    item,
    *,
    path_breadcrumb=None,
    my_permission: Optional[str] = None,
    layout_hint: str = "mine",
    creator_name: Optional[str] = None,
    modifier_name: Optional[str] = None,
) -> dict:
    """只写 snake_case 字段名，由 Pydantic alias 统一序列化为 camelCase。"""
    updated = item.sys_update_datetime or item.sys_create_datetime
    return {
        "id": item.id,
        "name": item.name,
        "file_type": item.type,
        "parent_id": item.parent_id,
        "parent_name": None,
        "path": item.path,
        "file_size": item.size or 0,
        "file_ext": item.file_ext,
        "mime_type": item.mime_type,
        "storage_type": item.storage_type,
        "storage_path": item.storage_path,
        "url": item.url,
        "thumbnail_url": item.thumbnail_url,
        "md5": item.md5,
        "is_public": item.is_public,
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
        "path_breadcrumb": path_breadcrumb or [],
        "layout_hint": layout_hint,
        "last_accessed_at": recent.last_accessed_at,
        "access_count": recent.access_count or 1,
    }


@router.get(
    "/recent/opened",
    response_model=PaginatedResponse[FileRecentOpenedItem],
    summary="最近打开的文件列表",
)
async def list_recent_opened(
    request: Request,
    page: int = Query(1, ge=1),
    pageSize: int = Query(50, ge=1, le=100, alias="pageSize"),
    file_kinds: Optional[str] = Query(
        None,
        alias="fileKinds",
        description="文件类型筛选，逗号分隔: video,image,audio,doc,archive,torrent",
    ),
    sort_by: Optional[str] = Query(
        "default",
        alias="sortBy",
        description="排序字段: default(打开时间)/name/type/updated/created/size",
    ),
    sort_order: Optional[str] = Query(
        "desc", alias="sortOrder", description="排序方向: asc/desc"
    ),
    db: AsyncSession = Depends(get_db),
):
    from core.file_manager.browse_query import parse_file_kinds, parse_sort

    user_id = getattr(request.state, "user_id", None)
    is_superuser = getattr(request.state, "is_superuser", False)
    if not user_id and not is_superuser:
        raise HTTPException(status_code=401, detail="未登录")

    field, order = parse_sort(sort_by, sort_order)
    kinds = parse_file_kinds(file_kinds)
    pairs, total, perm_map, breadcrumbs, hints = (
        await FileRecentAccessService.list_for_user(
            db,
            user_id=user_id or "",
            is_superuser=is_superuser,
            page=page,
            page_size=pageSize,
            file_kinds=kinds,
            sort_by=field,
            sort_order=order,
        )
    )

    from core.file_manager.user_names import batch_user_display_names, collect_user_ids

    name_map = await batch_user_display_names(
        db, collect_user_ids(fm for _, fm in pairs)
    )
    items = [
        _build_recent_item(
            recent,
            fm,
            path_breadcrumb=breadcrumbs.get(fm.id, []),
            my_permission=perm_map.get(fm.id),
            layout_hint=hints.get(fm.id, "mine"),
            creator_name=name_map.get(fm.sys_creator_id),
            modifier_name=name_map.get(getattr(fm, "sys_modifier_id", None)),
        )
        for recent, fm in pairs
    ]
    return PaginatedResponse(items=items, total=total)


@router.post(
    "/recent/opened/{file_id}",
    summary="记录一次打开",
)
async def record_recent_opened(
    file_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    user_id = getattr(request.state, "user_id", None)
    is_superuser = getattr(request.state, "is_superuser", False)
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    file_obj = await FileManagerService.get_by_id(db, file_id)
    if not file_obj or file_obj.type != "file":
        raise HTTPException(status_code=404, detail="文件不存在")
    if getattr(file_obj, "is_deleted", False) or getattr(file_obj, "deleted_at", None):
        raise HTTPException(status_code=404, detail="文件不存在")

    access = await AccessService.resolve(
        db, file_obj, user_id, is_superuser=is_superuser
    )
    if not access.can_view:
        raise HTTPException(status_code=403, detail="无权访问该文件")

    await FileRecentAccessService.touch(db, user_id=user_id, file_id=file_id)
    return {"success": True}


@router.delete(
    "/recent/opened",
    summary="清空最近打开",
)
async def clear_recent_opened(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    user_id = getattr(request.state, "user_id", None)
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    count = await FileRecentAccessService.clear(db, user_id=user_id)
    return {"success": True, "count": count}


@router.delete(
    "/recent/opened/{file_id}",
    summary="从最近打开中移除",
)
async def remove_recent_opened(
    file_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    user_id = getattr(request.state, "user_id", None)
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    await FileRecentAccessService.remove(db, user_id=user_id, file_id=file_id)
    return {"success": True}
