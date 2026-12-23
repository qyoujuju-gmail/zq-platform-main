#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""文件管理全局搜索 API"""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.base_schema import PaginatedResponse
from app.database import get_db
from core.file_manager.access_service import AccessService
from core.file_manager.schema import FileSearchResultItem
from core.file_manager.search_service import FileSearchService, SearchParams

router = APIRouter(prefix="/file_manager", tags=["文件搜索"])


def _build_search_item(
    item,
    *,
    path_breadcrumb=None,
    my_permission: Optional[str] = None,
    layout_hint: str = "mine",
    creator_name: Optional[str] = None,
    modifier_name: Optional[str] = None,
) -> dict:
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
        "myPermission": my_permission,
        "updated_time": updated.isoformat() if updated else None,
        "sys_create_datetime": item.sys_create_datetime,
        "sys_update_datetime": item.sys_update_datetime,
        "path_breadcrumb": path_breadcrumb or [],
        "pathBreadcrumb": path_breadcrumb or [],
        "layout_hint": layout_hint,
        "layoutHint": layout_hint,
    }


@router.get(
    "/search",
    response_model=PaginatedResponse[FileSearchResultItem],
    summary="全局文件搜索",
)
async def search_files(
    request: Request,
    q: str = Query(..., min_length=1, max_length=200, description="搜索关键词"),
    scope: str = Query(default="all", description="范围: all/mine/shared"),
    type: Optional[str] = Query(None, description="类型: file/folder"),
    file_kind: Optional[str] = Query(
        None, alias="fileKind", description="类型分组: image/video/audio/doc/code/archive/other"
    ),
    updated_after: Optional[datetime] = Query(
        None, alias="updatedAfter", description="更新时间起"
    ),
    updated_before: Optional[datetime] = Query(
        None, alias="updatedBefore", description="更新时间止"
    ),
    size_min: Optional[int] = Query(None, alias="sizeMin", ge=0),
    size_max: Optional[int] = Query(None, alias="sizeMax", ge=0),
    sort: str = Query(
        default="relevance",
        description="排序: relevance/updated_desc/name_asc/size_desc",
    ),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100, alias="pageSize"),
    db: AsyncSession = Depends(get_db),
):
    user_id = getattr(request.state, "user_id", None)
    is_superuser = getattr(request.state, "is_superuser", False)
    if not user_id and not is_superuser:
        raise HTTPException(status_code=401, detail="未登录")

    params = SearchParams(
        q=q,
        scope=scope,
        type=type,
        file_kind=file_kind,
        updated_after=updated_after,
        updated_before=updated_before,
        size_min=size_min,
        size_max=size_max,
        sort=sort,
        page=page,
        page_size=page_size,
    )
    items, total, breadcrumbs_map, access_map, layout_hints = (
        await FileSearchService.search(
            db,
            user_id=user_id,
            is_superuser=is_superuser,
            params=params,
        )
    )

    from core.file_manager.user_names import batch_user_display_names, collect_user_ids

    name_map = await batch_user_display_names(db, collect_user_ids(items))

    result_items = []
    for item in items:
        perm = AccessService.my_permission_label(access_map.get(item.id))
        if is_superuser and not perm:
            perm = "owner"
        crumbs = breadcrumbs_map.get(item.id) or []
        parent_name = crumbs[-1]["name"] if crumbs else None
        payload = _build_search_item(
            item,
            path_breadcrumb=crumbs,
            my_permission=perm,
            layout_hint=layout_hints.get(item.id, "mine"),
            creator_name=name_map.get(item.sys_creator_id),
            modifier_name=name_map.get(getattr(item, "sys_modifier_id", None)),
        )
        payload["parent_name"] = parent_name
        result_items.append(payload)

    return PaginatedResponse(items=result_items, total=total)
