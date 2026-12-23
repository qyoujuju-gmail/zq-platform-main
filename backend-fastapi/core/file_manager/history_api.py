#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""文件版本历史与活动日志 API"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.base_schema import PaginatedResponse, ResponseModel
from app.database import get_db, release_db
from core.file_manager.activity_service import (
    FileActivityActions,
    FileActivityService,
)
from core.file_manager.model import FileManager
from core.file_manager.schema import FileActivityResponse, FileVersionResponse
from core.file_manager.service import FileManagerService
from core.file_manager.streaming_response import serve_file_streaming
from core.file_manager.version_service import FileVersionService

router = APIRouter(prefix="/file_manager", tags=["文件版本与活动"])


async def _require_view(
    request: Request,
    file_id: str,
    db: AsyncSession,
) -> FileManager:
    from core.file_manager.access_service import AccessService

    file_obj = await FileManagerService.get_by_id(db, file_id)
    if not file_obj:
        raise HTTPException(status_code=404, detail="文件不存在")
    user_id = getattr(request.state, "user_id", None)
    is_superuser = getattr(request.state, "is_superuser", False)
    access = await AccessService.resolve(
        db, file_obj, user_id, is_superuser=is_superuser
    )
    if not access.can_view:
        raise HTTPException(status_code=403, detail="无权查看")
    return file_obj


async def _require_edit(
    request: Request,
    file_id: str,
    db: AsyncSession,
) -> FileManager:
    from core.file_manager.access_service import AccessService

    file_obj = await FileManagerService.get_by_id(db, file_id)
    if not file_obj:
        raise HTTPException(status_code=404, detail="文件不存在")
    if file_obj.is_system:
        raise HTTPException(status_code=403, detail="系统文件不允许此操作")
    user_id = getattr(request.state, "user_id", None)
    is_superuser = getattr(request.state, "is_superuser", False)
    access = await AccessService.resolve(
        db, file_obj, user_id, is_superuser=is_superuser
    )
    if not access.can_edit:
        raise HTTPException(status_code=403, detail="无权编辑")
    return file_obj


def _version_to_response(row, operator_name: Optional[str] = None) -> dict:
    return {
        "id": row.id,
        "file_id": row.file_id,
        "version": row.version,
        "name": row.name,
        "size": row.size or 0,
        "md5": row.md5,
        "mime_type": row.mime_type,
        "file_ext": row.file_ext,
        "source": row.source,
        "change_summary": row.change_summary,
        "operator_id": row.operator_id,
        "operator_name": operator_name or "",
        "sys_create_datetime": row.sys_create_datetime,
    }


def _activity_to_response(row) -> dict:
    return {
        "id": row.id,
        "file_id": row.file_id,
        "action": row.action,
        "operator_id": row.operator_id,
        "operator_name": row.operator_name or "",
        "comment": row.comment or "",
        "extra_data": row.extra_data or {},
        "ip_address": row.ip_address or "",
        "sys_create_datetime": row.sys_create_datetime,
    }


@router.get(
    "/{file_id}/versions",
    response_model=PaginatedResponse[FileVersionResponse],
    summary="文件版本列表",
)
async def list_file_versions(
    request: Request,
    file_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100, alias="pageSize"),
    db: AsyncSession = Depends(get_db),
):
    file_obj = await _require_view(request, file_id, db)
    if file_obj.type != "file":
        raise HTTPException(status_code=400, detail="仅文件支持版本历史")
    items, total = await FileVersionService.list_versions(
        db, file_id, page=page, page_size=page_size
    )
    # 批量补操作人名称
    name_map = {}
    op_ids = list({i.operator_id for i in items if i.operator_id})
    if op_ids:
        from core.user.model import User
        from sqlalchemy import select

        result = await db.execute(
            select(User.id, User.name, User.username).where(User.id.in_(op_ids))
        )
        for uid, name, username in result.all():
            name_map[uid] = name or username or ""

    return PaginatedResponse(
        items=[
            _version_to_response(i, name_map.get(i.operator_id or ""))
            for i in items
        ],
        total=total,
    )


@router.get(
    "/{file_id}/versions/{version}",
    response_model=FileVersionResponse,
    summary="文件版本详情",
)
async def get_file_version(
    request: Request,
    file_id: str,
    version: int,
    db: AsyncSession = Depends(get_db),
):
    file_obj = await _require_view(request, file_id, db)
    if file_obj.type != "file":
        raise HTTPException(status_code=400, detail="仅文件支持版本历史")
    row = await FileVersionService.get_version(db, file_id, version)
    if not row:
        raise HTTPException(status_code=404, detail="版本不存在")
    return _version_to_response(row)


@router.get(
    "/{file_id}/versions/{version}/download",
    summary="下载指定版本",
)
async def download_file_version(
    request: Request,
    file_id: str,
    version: int,
    db: AsyncSession = Depends(get_db),
):
    file_obj = await _require_view(request, file_id, db)
    if file_obj.type != "file":
        raise HTTPException(status_code=400, detail="仅文件支持版本下载")
    row = await FileVersionService.get_version(db, file_id, version)
    if not row:
        raise HTTPException(status_code=404, detail="版本不存在")

    # 构造临时 FileManager 视图供流式响应
    snap = FileManager(
        id=file_obj.id,
        name=row.name,
        type="file",
        storage_type=row.storage_type,
        storage_path=row.storage_path,
        size=row.size or 0,
        md5=row.md5,
        mime_type=row.mime_type,
        file_ext=row.file_ext,
        is_public=file_obj.is_public,
        is_deleted=False,
    )
    await release_db(db)
    return serve_file_streaming(request, snap, download=True)


@router.post(
    "/{file_id}/versions/{version}/rollback",
    response_model=ResponseModel,
    summary="回滚到指定版本",
)
async def rollback_file_version(
    request: Request,
    file_id: str,
    version: int,
    db: AsyncSession = Depends(get_db),
):
    file_obj = await _require_edit(request, file_id, db)
    if file_obj.type != "file":
        raise HTTPException(status_code=400, detail="仅文件支持版本回滚")
    user_id = getattr(request.state, "user_id", None)
    try:
        await FileVersionService.rollback(
            db, file_obj, version, operator_id=user_id
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=str(e))

    await FileActivityService.log(
        db,
        file_id=file_id,
        action=FileActivityActions.VERSION_ROLLBACK,
        operator_id=user_id,
        extra_data={"version": version},
        ip_address=request.client.host if request.client else "",
    )
    return ResponseModel(message="回滚成功")


@router.get(
    "/{file_id}/activities",
    response_model=PaginatedResponse[FileActivityResponse],
    summary="文件活动日志",
)
async def list_file_activities(
    request: Request,
    file_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100, alias="pageSize"),
    db: AsyncSession = Depends(get_db),
):
    await _require_view(request, file_id, db)
    items, total = await FileActivityService.list_by_file(
        db, file_id, page=page, page_size=page_size
    )
    return PaginatedResponse(
        items=[_activity_to_response(i) for i in items],
        total=total,
    )
