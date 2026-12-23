#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
文件管理API
"""
import os
import hashlib
import logging
import re
import asyncio
from typing import Optional, List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Request, Form
from fastapi.responses import FileResponse, Response, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db, release_db
from app.base_schema import PaginatedResponse, ResponseModel
from core.file_manager.model import FileManager
from core.file_manager.schema import (
    FileManagerResponse,
    FileManagerSimpleResponse,
    CreateFolderIn,
    MoveItemsIn,
    RenameItemIn,
    BatchDeleteIn,
    TrashActionIn,
    FileStorageConfigResponse,
    FileStorageConfigUpdate,
    FileUrlResponse,
    CreateAccessTokenIn,
    AccessTokenResponse,
    AccessTokenUrlResponse,
    OcrRecognizeRequest,
    OcrRecognizeResponse,
    CheckFileNameOut,
    SaveFileContentIn,
    FileAccessResponse,
    MarkPdfExportIn,
)
from core.file_manager.service import FileManagerService, NameConflictError
from core.file_manager.storage_backends import get_storage_backend
from core.file_manager.streaming_response import serve_file_streaming
from core.file_manager.temp_token_service import FileAccessTokenService
from core.file_manager.signature_token_service import SignatureTokenService

router = APIRouter(prefix="/file_manager", tags=["文件管理"])

# 配置日志
logger = logging.getLogger(__name__)


def _build_file_response(
    item: FileManager,
    has_children: bool = False,
    parent_name: str = None,
    my_permission: str = None,
    creator_name: str = None,
    modifier_name: str = None,
) -> dict:
    """构建文件响应"""
    return {
        "id": item.id,
        "name": item.name,
        "file_type": item.type,
        "parent_id": item.parent_id,
        "parent_name": parent_name,
        "path": item.path,
        "file_size": item.size,
        "file_ext": item.file_ext,
        "mime_type": item.mime_type,
        "storage_type": item.storage_type,
        "storage_path": item.storage_path,
        "url": item.url,
        "thumbnail_url": item.thumbnail_url,
        "md5": item.md5,
        "is_public": item.is_public,
        "download_count": item.download_count,
        "is_system": item.is_system or False,
        "source": item.source,
        "sys_creator_id": item.sys_creator_id,
        "sys_modifier_id": getattr(item, "sys_modifier_id", None),
        "creator_name": creator_name,
        "modifier_name": modifier_name,
        "has_children": has_children,
        "my_permission": my_permission,
        "myPermission": my_permission,
        "updated_time": item.sys_update_datetime.isoformat() if item.sys_update_datetime else (
            item.sys_create_datetime.isoformat() if item.sys_create_datetime else None
        ),
        "deleted_at": item.deleted_at.isoformat() if getattr(item, 'deleted_at', None) else None,
        "original_parent_id": getattr(item, 'original_parent_id', None),
        "sys_create_datetime": item.sys_create_datetime,
        "sys_update_datetime": item.sys_update_datetime,
    }


# 上传限制配置
MAX_UPLOAD_SIZE = getattr(settings, 'FILE_MAX_UPLOAD_SIZE', 500 * 1024 * 1024)  # 默认500MB
BLOCKED_EXTENSIONS = FileManagerService.BLOCKED_EXTENSIONS


def _name_conflict_http(exc: NameConflictError) -> HTTPException:
    return HTTPException(
        status_code=409,
        detail={
            "code": "NAME_CONFLICT",
            "message": str(exc),
            "existingFileId": exc.existing_file_id,
            "existingName": exc.existing_name,
        },
    )


async def _ensure_node_access(
    request: Request,
    db: AsyncSession,
    file_id: str,
    *,
    need_view: bool = False,
    need_edit: bool = False,
    need_manage: bool = False,
    allow_folder: bool = True,
) -> FileManager:
    """统一节点权限校验"""
    from core.file_manager.access_service import AccessService

    file_obj = await FileManagerService.get_by_id(db, file_id)
    if not file_obj:
        raise HTTPException(status_code=404, detail="文件不存在")
    if not allow_folder and file_obj.type != 'file':
        raise HTTPException(status_code=404, detail="文件不存在")
    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)
    access = await AccessService.resolve(
        db, file_obj, user_id, is_superuser=is_superuser
    )
    if need_manage and not access.can_manage:
        raise HTTPException(status_code=403, detail="无权管理此文件")
    if need_edit and not access.can_edit:
        raise HTTPException(status_code=403, detail="无权编辑此文件")
    if need_view and not access.can_view:
        raise HTTPException(status_code=403, detail="无权查看此文件")
    return file_obj


async def _is_user_avatar_file(db: AsyncSession, file_id: str) -> bool:
    """文件是否被用作某个用户的头像（头像应对登录用户可读）。"""
    from sqlalchemy import select

    from core.user.model import User

    result = await db.execute(
        select(User.id)
        .where(User.avatar == file_id, User.is_deleted == False)  # noqa: E712
        .limit(1)
    )
    return result.scalar_one_or_none() is not None


async def _ensure_file_view_permission(
    request: Request,
    db: AsyncSession,
    file_id: str,
) -> FileManager:
    """校验当前用户对文件有查看权限。

    用户头像：已登录用户可读（甘特/列表卡片 UserAvatar 等场景），
    与 OnlyOffice build_avatar_url 策略一致。
    """
    try:
        return await _ensure_node_access(
            request, db, file_id, need_view=True, allow_folder=False
        )
    except HTTPException as e:
        if e.status_code != 403:
            raise
        user_id = getattr(request.state, 'user_id', None)
        is_superuser = getattr(request.state, 'is_superuser', False)
        if not user_id and not is_superuser:
            raise
        if not await _is_user_avatar_file(db, file_id):
            raise
        file_obj = await FileManagerService.get_by_id(db, file_id)
        if not file_obj or file_obj.type != 'file':
            raise HTTPException(status_code=404, detail="文件不存在")
        return file_obj


async def _ensure_replace_edit_permission(
    request: Request,
    db: AsyncSession,
    replace_file_id: str,
):
    return await _ensure_node_access(
        request, db, replace_file_id, need_edit=True, allow_folder=False
    )


async def _ensure_parent_edit_permission(
    request: Request,
    db: AsyncSession,
    parent_id: Optional[str],
) -> None:
    """上传/新建到某目录时校验对父目录的 edit；根目录允许"""
    if not parent_id:
        return
    await _ensure_node_access(
        request, db, parent_id, need_edit=True, allow_folder=True
    )


@router.get(
    "/check-name",
    response_model=CheckFileNameOut,
    summary="检查同目录文件名是否冲突",
)
async def check_file_name(
    request: Request,
    name: str = Query(..., description="文件名"),
    parent_id: Optional[str] = Query(None, alias="parentId", description="父文件夹ID"),
    db: AsyncSession = Depends(get_db),
):
    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)
    # 需对目标目录有至少查看权，避免探测任意目录文件名
    if parent_id:
        await _ensure_node_access(
            request, db, parent_id, need_view=True, allow_folder=True
        )
    elif not user_id and not is_superuser:
        raise HTTPException(status_code=401, detail="未登录")

    # 根目录按创建者隔离，避免探测/误报他人同名；同时检测同名文件夹
    sibling = await FileManagerService.find_sibling_file(
        db, parent_id, name, creator_id=user_id
    )
    folder_sibling = await FileManagerService.find_sibling_folder(
        db, parent_id, name, creator_id=user_id
    )
    target = sibling or folder_sibling
    if not target:
        return CheckFileNameOut(conflict=False)

    # 子目录内理论上可见；仍做一次权限兜底，避免异常数据泄露
    if parent_id is not None and not is_superuser:
        from core.file_manager.access_service import AccessService

        access = await AccessService.resolve(
            db, target, user_id, is_superuser=False
        )
        if not access.can_view:
            return CheckFileNameOut(conflict=False)

    return CheckFileNameOut(
        conflict=True,
        existing_file_id=target.id,
        existing_name=target.name,
    )


@router.post("/upload", response_model=FileManagerResponse, summary="上传文件")
async def upload_file(
    request: Request,
    file: UploadFile = File(...),
    parent_id: Optional[str] = Form(None, alias="parent_id"),
    is_public: bool = Form(False, alias="is_public"),
    source: Optional[str] = Form(None, description="来源模块标识，如 announcement/workflow/chat 等"),
    replace_file_id: Optional[str] = Form(
        None, alias="replace_file_id", description="覆盖上传目标文件ID"
    ),
    name_conflict_policy: Optional[str] = Form(
        None,
        alias="name_conflict_policy",
        description="同名策略: rename/replace/reject",
    ),
    db: AsyncSession = Depends(get_db),
):
    """上传文件"""
    # 文件扩展名校验
    file_ext = os.path.splitext(file.filename or '')[1].lower()
    if file_ext in BLOCKED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"不允许上传此类型文件: {file_ext}")
    
    # 读取文件内容
    file_content = await file.read()
    file_size = len(file_content)
    
    # 文件大小校验
    if file_size > MAX_UPLOAD_SIZE:
        max_mb = MAX_UPLOAD_SIZE / (1024 * 1024)
        raise HTTPException(status_code=400, detail=f"文件大小超过限制（最大 {max_mb:.0f}MB）")

    user_id = getattr(request.state, 'user_id', None)

    # 预解析 replace（含 policy=replace 指向同名文件；根目录按创建者隔离）
    resolved_replace = replace_file_id
    if not resolved_replace and (name_conflict_policy or "").lower() == "replace":
        sibling = await FileManagerService.find_sibling_file(
            db, parent_id, file.filename or "", creator_id=user_id
        )
        if sibling:
            resolved_replace = sibling.id
    if resolved_replace:
        await _ensure_replace_edit_permission(request, db, resolved_replace)
    else:
        await _ensure_parent_edit_permission(request, db, parent_id)

    try:
        file_obj = await FileManagerService.upload_file(
            db=db,
            file_content=file_content,
            filename=file.filename,
            file_size=file_size,
            parent_id=parent_id,
            is_public=is_public,
            creator_id=user_id,
            source=source,
            # 使用预解析结果，与权限校验目标一致
            replace_file_id=resolved_replace,
            name_conflict_policy=name_conflict_policy,
        )
    except NameConflictError as e:
        raise _name_conflict_http(e)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    return _build_file_response(file_obj)


@router.post("/folder", response_model=FileManagerResponse, summary="创建文件夹")
async def create_folder(
    data: CreateFolderIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """创建文件夹"""
    await _ensure_parent_edit_permission(request, db, data.parent_id)
    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)
    try:
        folder = await FileManagerService.create_folder(
            db=db,
            name=data.name,
            parent_id=data.parent_id,
            creator_id=user_id,
            exist_ok=bool(data.exist_ok),
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    if not folder:
        raise HTTPException(status_code=422, detail="同名文件夹或文件已存在")

    # 新建 / exist_ok 复用均需对目标文件夹有写权限（防复用他人目录或只读协作目录）
    from core.file_manager.access_service import AccessService

    access = await AccessService.resolve(
        db, folder, user_id, is_superuser=is_superuser
    )
    if not access.can_edit:
        raise HTTPException(status_code=403, detail="无权写入该文件夹")

    return _build_file_response(
        folder, my_permission=access.permission or 'edit'
    )


@router.get("/recent/images", summary="获取最近上传的图片")
async def get_recent_images(
    request: Request,
    limit: int = Query(default=20, ge=1, le=50, description="数量"),
    db: AsyncSession = Depends(get_db),
):
    """获取当前用户最近上传的图片文件（跨所有文件夹，按时间倒序）"""
    user_id = getattr(request.state, 'user_id', None)
    if not user_id:
        return []
    items = await FileManagerService.get_recent_images(db=db, creator_id=user_id, limit=limit)
    return [_build_file_response(item) for item in items]


@router.get("/recent/files", summary="获取最近上传的文件")
async def get_recent_files(
    request: Request,
    limit: int = Query(default=20, ge=1, le=50, description="数量"),
    db: AsyncSession = Depends(get_db),
):
    """获取当前用户最近上传的文件（跨所有文件夹，按时间倒序）"""
    user_id = getattr(request.state, 'user_id', None)
    if not user_id:
        return []
    items = await FileManagerService.get_recent_files(db=db, creator_id=user_id, limit=limit)
    return [_build_file_response(item) for item in items]


@router.get("", response_model=PaginatedResponse[FileManagerResponse], summary="获取文件列表")
async def list_files(
    request: Request,
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, alias="pageSize", description="每页数量"),
    parent_id: Optional[str] = Query(None, description="父文件夹ID"),
    name: Optional[str] = Query(None, description="文件名搜索"),
    type: Optional[str] = Query(None, description="类型: file/folder"),
    storage_type: Optional[str] = Query(None, alias="storageType", description="存储类型"),
    file_ext: Optional[str] = Query(None, alias="fileExt", description="文件扩展名"),
    is_public: Optional[bool] = Query(None, alias="isPublic", description="是否公开"),
    file_kinds: Optional[str] = Query(
        None, alias="fileKinds", description="文件类型筛选，逗号分隔: video,image,audio,doc,archive,torrent"
    ),
    file_exts: Optional[str] = Query(
        None,
        alias="fileExts",
        description="编辑器树用：逗号分隔扩展名；仍返回文件夹",
    ),
    file_basenames: Optional[str] = Query(
        None,
        alias="fileBasenames",
        description="编辑器树用：逗号分隔无扩展名文件名（如 dockerfile,makefile）",
    ),
    sort_by: Optional[str] = Query(
        "default", alias="sortBy", description="排序字段: default/name/type/updated/created/size"
    ),
    sort_order: Optional[str] = Query(
        "desc", alias="sortOrder", description="排序方向: asc/desc"
    ),
    db: AsyncSession = Depends(get_db),
):
    """获取文件列表（分页）"""
    from core.file_manager.access_service import AccessService
    from core.file_manager.browse_query import (
        parse_file_basenames,
        parse_file_exts,
        parse_file_kinds,
        parse_sort,
    )

    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)

    # 进入子目录前校验对父文件夹的查看权限
    if parent_id:
        await _ensure_node_access(
            request, db, parent_id, need_view=True, allow_folder=True
        )

    field, order = parse_sort(sort_by, sort_order)
    kinds = parse_file_kinds(file_kinds)
    exts = parse_file_exts(file_exts)
    basenames = parse_file_basenames(file_basenames)
    items, total = await FileManagerService.get_list(
        db=db,
        page=page,
        page_size=page_size,
        parent_id=parent_id,
        name=name,
        type=type,
        storage_type=storage_type,
        file_ext=file_ext,
        is_public=is_public,
        creator_id=user_id,
        is_superuser=is_superuser,
        file_kinds=kinds,
        file_exts=exts,
        file_basenames=basenames,
        sort_by=field,
        sort_order=order,
    )

    # 批量查询 has_children 和 parent_name，避免 N+1 查询
    folder_ids = [item.id for item in items if item.type == 'folder']
    parent_ids = list({item.parent_id for item in items if item.parent_id})

    # 如果是文件夹树请求(type=folder)，只检查是否有子文件夹；否则检查所有子项
    if type == 'folder':
        children_map = await FileManagerService.batch_has_sub_folders(db, folder_ids) if folder_ids else {}
    else:
        children_map = await FileManagerService.batch_has_children(db, folder_ids) if folder_ids else {}
    parent_names_map = await FileManagerService.batch_get_names(db, parent_ids) if parent_ids else {}

    access_map = await AccessService.batch_resolve(
        db, items, user_id, is_superuser=is_superuser
    )

    # 进入目录后仍按子项有效权限过滤（兼容历史「公开文件夹」数据，避免列出无权私有子项）
    visible_items = [
        item
        for item in items
        if is_superuser
        or (access_map.get(item.id) and access_map[item.id].can_view)
    ]
    if len(visible_items) != len(items):
        total = max(0, total - (len(items) - len(visible_items)))

    from core.file_manager.user_names import batch_user_display_names, collect_user_ids

    name_map = await batch_user_display_names(db, collect_user_ids(visible_items))

    # 构建响应
    result_items = []
    for item in visible_items:
        has_children = children_map.get(item.id, False) if item.type == 'folder' else False
        parent_name = parent_names_map.get(item.parent_id) if item.parent_id else None
        perm = AccessService.my_permission_label(access_map.get(item.id))
        result_items.append(
            _build_file_response(
                item,
                has_children,
                parent_name,
                my_permission=perm,
                creator_name=name_map.get(item.sys_creator_id),
                modifier_name=name_map.get(getattr(item, "sys_modifier_id", None)),
            )
        )

    return PaginatedResponse(items=result_items, total=total)


@router.get(
    "/shared",
    response_model=PaginatedResponse[FileManagerResponse],
    summary="与我共享（共享根列表）",
)
async def list_shared_with_me(
    request: Request,
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=50, ge=1, le=100, alias="pageSize", description="每页数量"),
    name: Optional[str] = Query(None, description="文件名搜索"),
    type: Optional[str] = Query(None, description="类型: file/folder"),
    file_kinds: Optional[str] = Query(
        None, alias="fileKinds", description="文件类型筛选，逗号分隔"
    ),
    sort_by: Optional[str] = Query("default", alias="sortBy"),
    sort_order: Optional[str] = Query("desc", alias="sortOrder"),
    db: AsyncSession = Depends(get_db),
):
    """返回当前用户被直接授权且父级不可见的共享根节点"""
    from core.file_manager.access_service import AccessService
    from core.file_manager.browse_query import parse_file_kinds, parse_sort

    user_id = getattr(request.state, 'user_id', None)
    if not user_id:
        raise HTTPException(status_code=401, detail="未登录")

    is_superuser = getattr(request.state, 'is_superuser', False)
    field, order = parse_sort(sort_by, sort_order)
    kinds = parse_file_kinds(file_kinds)
    items, total = await AccessService.get_shared_roots(
        db,
        user_id=user_id,
        page=page,
        page_size=page_size,
        name=name,
        type_filter=type,
        file_kinds=kinds,
        sort_by=field,
        sort_order=order,
    )

    folder_ids = [item.id for item in items if item.type == 'folder']
    if type == 'folder':
        children_map = await FileManagerService.batch_has_sub_folders(db, folder_ids) if folder_ids else {}
    else:
        children_map = await FileManagerService.batch_has_children(db, folder_ids) if folder_ids else {}

    access_map = await AccessService.batch_resolve(
        db, items, user_id, is_superuser=is_superuser
    )
    from core.file_manager.user_names import batch_user_display_names, collect_user_ids

    name_map = await batch_user_display_names(db, collect_user_ids(items))
    result_items = []
    for item in items:
        has_children = children_map.get(item.id, False) if item.type == 'folder' else False
        perm = AccessService.my_permission_label(access_map.get(item.id))
        result_items.append(
            _build_file_response(
                item,
                has_children,
                my_permission=perm,
                creator_name=name_map.get(item.sys_creator_id),
                modifier_name=name_map.get(getattr(item, "sys_modifier_id", None)),
            )
        )
    return PaginatedResponse(items=result_items, total=total)


@router.get("/tree", response_model=List[FileManagerResponse], summary="获取文件夹树结构")
async def get_folder_tree(request: Request, db: AsyncSession = Depends(get_db)):
    """获取文件夹树结构"""
    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)
    
    folders = await FileManagerService.get_folder_tree(db, creator_id=user_id, is_superuser=is_superuser)
    
    # 批量查询 has_children
    folder_ids = [f.id for f in folders]
    children_map = await FileManagerService.batch_has_children(db, folder_ids) if folder_ids else {}
    
    result = []
    for folder in folders:
        has_children = children_map.get(folder.id, False)
        result.append(_build_file_response(folder, has_children))
    
    return result


@router.get("/file_info/{file_id}", response_model=FileManagerSimpleResponse, summary="获取文件信息")
async def get_file_info(
    file_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """获取文件/文件夹信息（需查看权限）。

    工作区树根、面包屑等会用此接口查目录元数据，因此允许 folder。
    """
    file_obj = await _ensure_node_access(
        request, db, file_id, need_view=True, allow_folder=True
    )

    return {
        "id": file_obj.id,
        "name": file_obj.name,
        "type": file_obj.type,
        "size": file_obj.size,
        "parent_id": file_obj.parent_id,
        "mime_type": file_obj.mime_type,
        "md5": file_obj.md5,
        "file_ext": file_obj.file_ext,
        "sys_create_datetime": file_obj.sys_create_datetime.isoformat() if file_obj.sys_create_datetime else None,
    }


@router.get(
    "/{file_id}/access",
    response_model=FileAccessResponse,
    summary="获取文件访问权限",
)
async def get_file_access(
    file_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """返回当前用户对文件/文件夹的 view/edit/manage 权限"""
    from core.file_manager.access_service import AccessService

    file_obj = await FileManagerService.get_by_id(db, file_id)
    if not file_obj:
        raise HTTPException(status_code=404, detail="文件不存在")

    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)
    access = await AccessService.resolve(
        db, file_obj, user_id, is_superuser=is_superuser
    )
    if not access.can_view:
        # 避免枚举无权文件存在性
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileAccessResponse(
        canView=access.can_view,
        canEdit=access.can_edit,
        canManageCollaborators=access.can_manage,
        permission=access.permission,
    )


@router.put(
    "/{file_id}/content",
    response_model=FileManagerResponse,
    summary="保存代码/文本文件内容",
)
async def save_file_content(
    file_id: str,
    data: SaveFileContentIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """在线代码编辑写回：需 edit 权限，成功后写入版本快照与活动日志"""
    from core.file_manager.onlyoffice_service import OnlyOfficeService

    file_obj = await FileManagerService.get_by_id(db, file_id)
    if not file_obj or file_obj.type != 'file':
        raise HTTPException(status_code=404, detail="文件不存在")

    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)
    _, can_edit, _ = await OnlyOfficeService.resolve_access(
        db, file_obj, user_id, is_superuser=is_superuser,
    )
    if not can_edit:
        raise HTTPException(status_code=403, detail="无权编辑此文件")

    try:
        updated = await FileManagerService.save_text_content(
            db,
            file_obj,
            data.content,
            operator_id=user_id,
            expected_md5=data.expected_md5,
            ip_address=request.client.host if request.client else '',
        )
    except FileExistsError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return _build_file_response(updated)


@router.put("/{file_id}/rename", response_model=FileManagerResponse, summary="重命名文件/文件夹")
async def rename_item(
    file_id: str,
    data: RenameItemIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """重命名文件/文件夹"""
    await _ensure_node_access(
        request, db, file_id, need_manage=True, allow_folder=True
    )
    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)

    item = await FileManagerService.rename_item(
        db, file_id, data.name, creator_id=user_id, is_superuser=is_superuser
    )

    if not item:
        raise HTTPException(status_code=400, detail="重命名失败，可能同名文件/文件夹已存在")

    return _build_file_response(item)


@router.put("/{file_id}/public", response_model=FileManagerResponse, summary="设置文件公开状态")
async def set_file_public(
    file_id: str,
    request: Request,
    is_public: bool = Query(..., alias="isPublic", description="是否公开"),
    db: AsyncSession = Depends(get_db),
):
    """
    设置文件的公开状态
    
    - 公开文件(is_public=True)：任何人都可以通过URL直接访问，无需认证
    - 私有文件(is_public=False)：需要临时访问令牌才能访问
    """
    user_id = getattr(request.state, 'user_id', None)

    file_obj = await _ensure_node_access(
        request, db, file_id, need_manage=True, allow_folder=True
    )

    # 文件夹公开会配合列表「进入即可见全部子项」造成私有文件名/内容泄露；
    # 目录协作请用协作者 ACL，公开仅允许文件级。
    if is_public and file_obj.type == 'folder':
        raise HTTPException(
            status_code=400,
            detail="文件夹不支持设为公开，请使用「协作」分享目录",
        )

    file_obj.is_public = is_public
    await db.commit()
    await db.refresh(file_obj)

    from core.file_manager.activity_service import (
        FileActivityActions,
        FileActivityService,
    )

    await FileActivityService.log(
        db,
        file_id=file_obj.id,
        action=FileActivityActions.SET_PUBLIC,
        operator_id=user_id,
        extra_data={'is_public': is_public},
        ip_address=request.client.host if request.client else '',
    )

    return _build_file_response(file_obj)


@router.put("/move", response_model=ResponseModel, summary="移动文件/文件夹")
async def move_items(
    data: MoveItemsIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """移动文件/文件夹"""
    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)
    
    success = await FileManagerService.move_items(db, data.ids, data.target_folder_id, creator_id=user_id, is_superuser=is_superuser)
    
    if not success:
        raise HTTPException(status_code=400, detail="移动失败：目标非法、存在同名项或无权操作")
    
    return ResponseModel(message="移动成功")


@router.delete("/{file_id}", response_model=ResponseModel, summary="删除文件/文件夹")
async def delete_item(
    file_id: str,
    request: Request,
    hard: bool = Query(default=False, description="是否物理删除，默认软删除"),
    db: AsyncSession = Depends(get_db),
):
    """删除文件/文件夹"""
    await _ensure_node_access(
        request, db, file_id, need_manage=True, allow_folder=True
    )
    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)

    success = await FileManagerService.delete_item(
        db, file_id, hard, creator_id=user_id, is_superuser=is_superuser
    )

    if not success:
        raise HTTPException(status_code=400, detail="删除失败（系统文件或操作冲突）")

    return ResponseModel(message="删除成功")


@router.post("/batch/delete", response_model=ResponseModel, summary="批量删除文件/文件夹")
async def batch_delete(
    data: BatchDeleteIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """批量删除文件/文件夹"""
    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)
    
    deleted_count = await FileManagerService.batch_delete(
        db, data.ids, hard=data.hard, creator_id=user_id, is_superuser=is_superuser,
    )
    return ResponseModel(message=f"成功删除 {deleted_count} 个文件/文件夹")


@router.get("/trash", response_model=PaginatedResponse[FileManagerResponse], summary="获取回收站列表")
async def get_trash_list(
    request: Request,
    page: int = Query(1, ge=1, description="页码"),
    pageSize: int = Query(20, ge=1, le=100, alias="pageSize", description="每页数量"),
    db: AsyncSession = Depends(get_db),
):
    """获取回收站列表"""
    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)

    items, total = await FileManagerService.get_trash_list(
        db=db,
        page=page,
        page_size=pageSize,
        creator_id=user_id,
        is_superuser=is_superuser,
    )
    from core.file_manager.user_names import batch_user_display_names, collect_user_ids

    name_map = await batch_user_display_names(db, collect_user_ids(items))
    return PaginatedResponse(
        items=[
            _build_file_response(
                item,
                creator_name=name_map.get(item.sys_creator_id),
                modifier_name=name_map.get(getattr(item, "sys_modifier_id", None)),
            )
            for item in items
        ],
        total=total,
    )


@router.post("/trash/restore", response_model=ResponseModel, summary="从回收站恢复")
async def restore_trash_items(
    data: TrashActionIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """从回收站恢复文件/文件夹"""
    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)

    count = await FileManagerService.restore_items(
        db, data.ids, creator_id=user_id, is_superuser=is_superuser,
    )
    return ResponseModel(message=f"成功恢复 {count} 个文件/文件夹")


@router.post("/trash/purge", response_model=ResponseModel, summary="彻底删除回收站项目")
async def purge_trash_items(
    data: TrashActionIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """彻底删除回收站中的文件/文件夹"""
    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)

    count = await FileManagerService.purge_items(
        db, data.ids, creator_id=user_id, is_superuser=is_superuser,
    )
    return ResponseModel(message=f"成功彻底删除 {count} 个文件/文件夹")


@router.post("/trash/empty", response_model=ResponseModel, summary="清空回收站")
async def empty_trash(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """清空当前用户回收站"""
    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)

    count = await FileManagerService.empty_trash(
        db, creator_id=user_id, is_superuser=is_superuser,
    )
    return ResponseModel(message=f"已清空回收站，共删除 {count} 个项目")


@router.get("/file/download", summary="下载文件")
async def download_file(
    request: Request,
    path: str = Query(..., description="文件存储路径"),
    db: AsyncSession = Depends(get_db),
):
    """下载文件"""
    # 查找文件记录
    file_obj = await FileManagerService.get_by_storage_path(db, path)
    if not file_obj:
        raise HTTPException(status_code=404, detail="文件不存在")

    # ACL：公开文件可下；否则需登录且有 view
    from core.file_manager.access_service import AccessService

    if not file_obj.is_public:
        user_id = getattr(request.state, 'user_id', None)
        is_superuser = getattr(request.state, 'is_superuser', False)
        if not user_id and not is_superuser:
            raise HTTPException(status_code=401, detail="未登录")
        access = await AccessService.resolve(
            db, file_obj, user_id, is_superuser=is_superuser
        )
        if not access.can_view:
            raise HTTPException(status_code=403, detail="无权下载此文件")

    # 更新下载次数
    await FileManagerService.increment_download_count(db, file_obj.id)

    from core.file_manager.activity_service import (
        FileActivityActions,
        FileActivityService,
    )

    await FileActivityService.log(
        db,
        file_id=file_obj.id,
        action=FileActivityActions.DOWNLOAD,
        operator_id=getattr(request.state, 'user_id', None),
        ip_address=request.client.host if request.client else '',
    )

    # 获取存储后端
    storage = get_storage_backend()

    # 如果是本地存储，直接返回文件
    if file_obj.storage_type == 'local':
        full_path = storage.get_full_path(path)
        if not os.path.exists(full_path):
            raise HTTPException(status_code=404, detail="文件不存在")

        filename = file_obj.name
        media_type = file_obj.mime_type or 'application/octet-stream'
        await release_db(db)
        return FileResponse(
            full_path,
            filename=filename,
            media_type=media_type,
        )

    # 其他存储类型，重定向到实际URL
    if file_obj.url:
        await release_db(db)
        return Response(status_code=302, headers={'Location': file_obj.url})
    raise HTTPException(status_code=400, detail="无法获取文件URL")


@router.get("/url/{file_id}", response_model=FileUrlResponse, summary="获取文件访问URL")
async def get_file_url(
    file_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """通过文件ID获取文件访问URL"""
    file_obj = await FileManagerService.get_by_id(db, file_id)
    if not file_obj or file_obj.type != 'file':
        raise HTTPException(status_code=404, detail="文件不存在")

    from core.file_manager.access_service import AccessService

    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)
    access = await AccessService.resolve(
        db, file_obj, user_id, is_superuser=is_superuser
    )
    if not access.can_view:
        raise HTTPException(status_code=403, detail="无权访问此文件")

    # Minio存储，返回临时URL
    if file_obj.storage_type == 'minio':
        storage = get_storage_backend()
        if hasattr(storage, 'get_presigned_url'):
            try:
                temp_url = storage.get_presigned_url(file_obj.storage_path)
                return {"url": temp_url}
            except Exception:
                pass
    
    # 如果文件有直接的URL（云存储）
    if file_obj.url:
        return {"url": file_obj.url}
    
    # 本地存储，构建访问URL
    if file_obj.storage_type == 'local':
        base_url = getattr(settings, 'BASE_URL', 'http://localhost:8000')
        file_url = f"{base_url}/api/file_manager/file/download?path={file_obj.storage_path}"
        return {"url": file_url}
    
    # 其他情况返回存储路径
    return {"url": file_obj.storage_path}


@router.get("/batch/urls", summary="批量获取文件访问URL")
async def get_batch_file_urls(
    request: Request,
    ids: str = Query(..., description="文件ID列表，逗号分隔"),
    db: AsyncSession = Depends(get_db),
):
    """批量获取文件访问URL"""
    from core.file_manager.access_service import AccessService

    file_ids = [id_str.strip() for id_str in ids.split(',') if id_str.strip()]
    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)

    storage = get_storage_backend()
    has_presigned_method = hasattr(storage, 'get_presigned_url')

    result = {}
    for file_id in file_ids:
        file_obj = await FileManagerService.get_by_id(db, file_id)
        if not file_obj or file_obj.type != 'file':
            continue

        access = await AccessService.resolve(
            db, file_obj, user_id, is_superuser=is_superuser
        )
        if not access.can_view:
            continue

        # Minio存储，返回临时URL
        if file_obj.storage_type == 'minio' and has_presigned_method:
            try:
                temp_url = storage.get_presigned_url(file_obj.storage_path)
                result[file_id] = temp_url
                continue
            except Exception:
                pass
        
        if file_obj.url:
            result[file_id] = file_obj.url
        elif file_obj.storage_type == 'local':
            base_url = getattr(settings, 'BASE_URL', 'http://localhost:8000')
            file_url = f"{base_url}/api/file_manager/file/download?path={file_obj.storage_path}"
            result[file_id] = file_url
        else:
            result[file_id] = file_obj.storage_path
    
    return result


async def _authorize_file_access(
    request: Request,
    file_id: str,
    token: Optional[str],
    db: AsyncSession,
) -> FileManager:
    """校验文件访问权限并返回文件对象

    优先级：公开 → 临时令牌 → 登录会话 ACL
    """
    from core.file_manager.access_service import AccessService

    file_obj = await FileManagerService.get_by_id(db, file_id)
    if not file_obj or file_obj.type != 'file':
        raise HTTPException(status_code=404, detail="文件不存在")

    if file_obj.is_public:
        return file_obj

    if token:
        token_obj = await FileAccessTokenService.verify_token(db, token)
        if not token_obj:
            raise HTTPException(status_code=401, detail="令牌无效或已过期")
        # stream 可读：stream / share；拒绝 onlyoffice 专用令牌
        purpose = (token_obj.purpose or "stream").lower()
        if purpose == "onlyoffice":
            raise HTTPException(status_code=403, detail="令牌用途不匹配")
        # 分享令牌：文件分享要求精确匹配；文件夹分享允许访问根下任意文件
        if purpose == "share":
            from core.file_manager.share_link_service import (
                FileShareLinkService,
                ShareLinkError,
            )

            share_link_id = getattr(token_obj, "share_link_id", None)
            if not share_link_id:
                raise HTTPException(status_code=403, detail="令牌用途不匹配")
            share_link = await FileShareLinkService.get_by_id(db, share_link_id)
            try:
                FileShareLinkService.assert_token_still_valid(share_link)
            except ShareLinkError as exc:
                raise HTTPException(
                    status_code=exc.status_code,
                    detail={"code": exc.code, "message": str(exc)},
                ) from exc
            # 令牌必须绑定到分享根，防止串链
            if not share_link or share_link.file_id != token_obj.file_id:
                raise HTTPException(status_code=403, detail="令牌与分享不匹配")
            if token_obj.file_id == file_id:
                return file_obj
            # 文件夹分享：允许访问根下任意文件（按 parent_id 祖先链校验）
            root = await FileManagerService.get_by_id(db, token_obj.file_id)
            if (
                not root
                or root.type != "folder"
                or not await FileShareLinkService.is_under_share_root(
                    db, root, file_obj
                )
            ):
                raise HTTPException(status_code=403, detail="令牌与文件不匹配")
            return file_obj
        if token_obj.file_id != file_id:
            raise HTTPException(status_code=403, detail="令牌与文件不匹配")
        return file_obj

    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)
    if not user_id and not is_superuser:
        raise HTTPException(status_code=401, detail="需要提供访问令牌或登录")
    access = await AccessService.resolve(
        db, file_obj, user_id, is_superuser=is_superuser
    )
    if not access.can_view:
        raise HTTPException(status_code=403, detail="无权访问此文件")
    return file_obj


def _etag_not_modified(request: Request, file_obj: FileManager) -> Optional[Response]:
    etag = f'"{file_obj.md5}"' if file_obj.md5 else None
    if not etag:
        return None
    if_none_match = request.headers.get('if-none-match')
    if if_none_match and if_none_match == etag:
        cache_ctrl = (
            'public, max-age=86400'
            if file_obj.is_public
            else 'private, no-store'
        )
        return Response(
            status_code=304,
            headers={'ETag': etag, 'Cache-Control': cache_ctrl},
        )
    return None


def _cache_headers(file_obj: FileManager) -> dict:
    # 私有/分享令牌访问禁止共享缓存，降低 token URL 被中间层缓存的风险
    if file_obj.is_public:
        headers = {'Cache-Control': 'public, max-age=86400'}
    else:
        headers = {'Cache-Control': 'private, no-store'}
    if file_obj.md5:
        headers['ETag'] = f'"{file_obj.md5}"'
    return headers


@router.get("/stream/{file_id}", summary="流式传输文件")
async def stream_file(
    request: Request,
    file_id: str,
    token: Optional[str] = Query(None, description="临时访问令牌"),
    download: bool = Query(default=False, description="是否作为附件下载"),
    db: AsyncSession = Depends(get_db),
):
    """
    通过后端流式传输文件（支持所有存储类型）

    访问控制逻辑：
    - 公开文件(is_public=True)：无需任何认证，直接访问
    - 私有文件(is_public=False)：需要提供有效的临时访问令牌

    支持：
    - ETag / If-None-Match 缓存协商
    - Range 断点续传（大文件）
    - download=true 时 Content-Disposition: attachment
    """
    file_obj = await _authorize_file_access(request, file_id, token, db)

    not_modified = _etag_not_modified(request, file_obj)
    if not_modified:
        return not_modified

    # Range 请求不重复累计下载次数
    if not request.headers.get('range'):
        await FileManagerService.increment_download_count(db, file_obj.id)
        if download:
            from core.file_manager.activity_service import (
                FileActivityActions,
                FileActivityService,
            )
            await FileActivityService.log(
                db,
                file_id=file_obj.id,
                action=FileActivityActions.DOWNLOAD,
                operator_id=getattr(request.state, 'user_id', None),
                ip_address=request.client.host if request.client else '',
            )

    headers = _cache_headers(file_obj)
    await release_db(db)
    return serve_file_streaming(
        request,
        file_obj,
        download=download,
        extra_headers=headers,
    )


@router.get("/proxy/{file_id}", summary="代理文件访问")
async def proxy_file(
    request: Request,
    file_id: str,
    download: bool = Query(default=False, description="是否作为附件下载"),
    token: Optional[str] = Query(None, description="临时访问令牌"),
    db: AsyncSession = Depends(get_db),
):
    """
    代理文件访问（强制通过后端流式转发，支持大文件与 Range）

    访问控制逻辑：
    - 公开文件(is_public=True)：无需任何认证，直接访问
    - 私有文件(is_public=False)：需要提供有效的临时访问令牌
    """
    file_obj = await _authorize_file_access(request, file_id, token, db)

    not_modified = _etag_not_modified(request, file_obj)
    if not_modified:
        return not_modified

    if not request.headers.get('range'):
        await FileManagerService.increment_download_count(db, file_obj.id)
        if download:
            from core.file_manager.activity_service import (
                FileActivityActions,
                FileActivityService,
            )
            await FileActivityService.log(
                db,
                file_id=file_obj.id,
                action=FileActivityActions.DOWNLOAD,
                operator_id=getattr(request.state, 'user_id', None),
                ip_address=request.client.host if request.client else '',
            )

    headers = _cache_headers(file_obj)
    await release_db(db)
    return serve_file_streaming(
        request,
        file_obj,
        download=download,
        extra_headers=headers,
    )


@router.get("/storage/config", response_model=FileStorageConfigResponse, summary="获取存储配置")
async def get_storage_config():
    """获取存储配置"""
    config = {
        'storage_type': getattr(settings, 'FILE_STORAGE_TYPE', 'local'),
        'local_base_path': getattr(settings, 'FILE_STORAGE_LOCAL_PATH', None),
    }
    return config


@router.put("/storage/config", response_model=ResponseModel, summary="更新存储配置")
async def update_storage_config(data: FileStorageConfigUpdate):
    """更新存储配置（需要管理员权限）"""
    # TODO: 实现配置更新逻辑，可能需要保存到数据库或配置文件
    return ResponseModel(message="配置更新成功")


@router.post("/access-token", response_model=AccessTokenResponse, summary="创建临时访问令牌")
async def create_access_token(
    data: CreateAccessTokenIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """创建文件临时访问令牌（需查看权限）"""
    await _ensure_file_view_permission(request, db, data.file_id)

    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get('user-agent')
    user_id = getattr(request.state, 'user_id', None)

    token_obj = await FileAccessTokenService.create_token(
        db=db,
        file_id=data.file_id,
        expires_in_seconds=data.expires_in,
        user_id=user_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )

    return AccessTokenResponse(
        token=token_obj.token,
        expires_at=token_obj.expires_at,
        file_id=token_obj.file_id,
    )


@router.get("/access-token/url/{file_id}", response_model=AccessTokenUrlResponse, summary="获取带临时令牌的文件URL")
async def get_file_url_with_token(
    file_id: str,
    request: Request,
    expires_in: int = Query(default=3600, alias="expiresIn", description="过期时间（秒）"),
    db: AsyncSession = Depends(get_db),
):
    """获取带临时令牌的文件访问URL（需查看权限）"""
    await _ensure_file_view_permission(request, db, file_id)

    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get('user-agent')
    user_id = getattr(request.state, 'user_id', None)

    token_obj = await FileAccessTokenService.create_token(
        db=db,
        file_id=file_id,
        expires_in_seconds=expires_in,
        user_id=user_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )

    file_url = f"/api/core/file_manager/stream/{file_id}?token={token_obj.token}"

    return AccessTokenUrlResponse(
        url=file_url,
        token=token_obj.token,
        expires_at=token_obj.expires_at,
    )


@router.delete("/access-token/{token}", response_model=ResponseModel, summary="撤销临时访问令牌")
async def revoke_access_token(
    token: str,
    db: AsyncSession = Depends(get_db),
):
    """撤销临时访问令牌"""
    success = await FileAccessTokenService.revoke_token(db, token)
    if not success:
        raise HTTPException(status_code=404, detail="令牌不存在")
    return ResponseModel(message="令牌已撤销")


@router.post("/access-token/cleanup", response_model=ResponseModel, summary="清理过期令牌")
async def cleanup_expired_tokens(
    db: AsyncSession = Depends(get_db),
):
    """清理过期的临时访问令牌"""
    count = await FileAccessTokenService.cleanup_expired_tokens(db)
    return ResponseModel(message=f"已清理 {count} 个过期令牌")


@router.post("/ocr/recognize", response_model=OcrRecognizeResponse, summary="AI文件智能识别")
async def ocr_recognize(
    data: OcrRecognizeRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    使用AI进行文件智能识别，支持多种文件类型。
    
    支持的文件类型：
    - 图片文件：使用 OCR 识别
    - 文本文件：txt, md, log, py, js, json, yaml 等
    - PDF 文件
    - Word 文档：docx, doc
    - Excel 文件：xlsx, xls
    
    参数：
    - **file_id**: 文件ID
    - **output_schema**: 结构化输出字段定义（可选）
    - **prompt**: 自定义提示词（可选）
    """
    await _ensure_file_view_permission(request, db, data.file_id)

    # 将 output_schema 转换为字典列表
    output_schema = None
    if data.output_schema:
        output_schema = [field.model_dump() for field in data.output_schema]
    
    result = await FileManagerService.recognize_file_with_function_calling(
        db=db,
        file_id=data.file_id,
        output_schema=output_schema,
        custom_prompt=data.prompt,
    )
    
    return OcrRecognizeResponse(
        success=result["success"],
        raw_text=result.get("raw_text"),
        extracted_data=result.get("extracted_data"),
        error=result.get("error"),
    )


@router.post("/export/markdown-pdf", summary="Markdown 导出 PDF（对齐 zq-md 纸张/边距）")
async def export_markdown_pdf(
    data: MarkPdfExportIn,
    request: Request,
):
    """接收 Mark 编辑器完整 HTML + PDF 设置，生成 PDF 下载流。

    与桌面端 zq-md 一致：页边距/纸张由引擎控制，HTML 使用 print 内容区样式。
    """
    import io
    from urllib.parse import quote

    from core.file_manager.mark_pdf_export import (
        WEASYPRINT_AVAILABLE,
        html_to_pdf_bytes,
    )

    user_id = getattr(request.state, "user_id", None)
    is_superuser = bool(getattr(request.state, "is_superuser", False))
    if not user_id and not is_superuser:
        raise HTTPException(status_code=401, detail="未登录")

    if not WEASYPRINT_AVAILABLE:
        raise HTTPException(status_code=500, detail="WeasyPrint 不可用，无法生成 PDF")

    settings_dict = data.settings.model_dump() if data.settings else None
    # 必须用 FastAPI 自身 origin，不能用浏览器 Host（Vite /basic-api 代理拉不到图）
    internal_base = str(request.base_url).rstrip("/")

    try:
        pdf_bytes = await asyncio.to_thread(
            html_to_pdf_bytes,
            data.html,
            settings=settings_dict,
            internal_base=internal_base,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Markdown PDF export failed")
        raise HTTPException(status_code=500, detail=f"PDF 生成失败: {e}")

    title = (data.title or "document").strip() or "document"
    safe_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", title)[:180] or "document"
    encoded_name = quote(f"{safe_name}.pdf")
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_name}",
        },
    )


@router.get("/{file_id}", response_model=FileManagerResponse, summary="获取文件详情")
async def get_file_detail(
    file_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """获取文件详情"""
    from core.file_manager.access_service import AccessService

    file_obj = await _ensure_node_access(
        request, db, file_id, need_view=True, allow_folder=True
    )

    has_children = False
    if file_obj.type == 'folder':
        has_children = await FileManagerService.has_children(db, file_obj.id)

    parent_name = None
    if file_obj.parent_id:
        parent = await FileManagerService.get_by_id(db, file_obj.parent_id)
        if parent:
            parent_name = parent.name

    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)
    access = await AccessService.resolve(
        db, file_obj, user_id, is_superuser=is_superuser
    )
    from core.file_manager.user_names import batch_user_display_names, collect_user_ids

    name_map = await batch_user_display_names(db, collect_user_ids([file_obj]))
    return _build_file_response(
        file_obj,
        has_children,
        parent_name,
        my_permission=access.permission,
        creator_name=name_map.get(file_obj.sys_creator_id),
        modifier_name=name_map.get(getattr(file_obj, "sys_modifier_id", None)),
    )


# ==================== 签名令牌相关 API ====================

@router.post("/signature/token", summary="创建签名令牌")
async def create_signature_token(
    source: str = Form(default="form", description="来源"),
    expire_minutes: int = Form(default=30, description="过期时间(分钟)"),
    request: Request = None,
    db: AsyncSession = Depends(get_db),
):
    """
    创建签名令牌，用于手机扫码签名
    
    返回:
    - token: 签名令牌（用于构建二维码URL）
    - callback_key: 回调标识（用于前端轮询签名状态）
    - expired_at: 过期时间
    """
    user_id = getattr(request.state, 'user_id', None) if request else None
    
    sign_token = await SignatureTokenService.create_token(
        db=db,
        source=source,
        expire_minutes=expire_minutes,
        user_id=user_id,
    )
    
    return {
        "token": sign_token.token,
        "callback_key": sign_token.callback_key,
        "expired_at": sign_token.expired_at.isoformat(),
    }


@router.get("/signature/status/{callback_key}", summary="检查签名状态")
async def check_signature_status(
    callback_key: str,
    db: AsyncSession = Depends(get_db),
):
    """
    检查签名状态（用于前端轮询）
    
    返回:
    - status: pending/completed/expired/not_found
    - message: 状态描述
    - file_id: 签名文件ID（仅当status=completed时）
    """
    return await SignatureTokenService.check_signature_status(db, callback_key)


@router.get("/signature/info/{token}", summary="获取签名令牌信息（无需登录）")
async def get_signature_token_info(
    token: str,
    db: AsyncSession = Depends(get_db),
):
    """
    根据令牌获取签名信息（移动端使用，无需登录）
    """
    sign_token = await SignatureTokenService.get_by_token(db, token)
    if not sign_token:
        raise HTTPException(status_code=404, detail="签名链接无效")
    
    is_valid, error_msg = SignatureTokenService.validate_token(sign_token)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    return {
        "token": sign_token.token,
        "source": sign_token.source,
        "expired_at": sign_token.expired_at.isoformat(),
    }


@router.post("/signature/upload/{token}", summary="上传签名图片（无需登录）")
async def upload_signature_image(
    token: str,
    file: UploadFile = File(..., description="签名图片文件"),
    request: Request = None,
    db: AsyncSession = Depends(get_db),
):
    """
    上传签名图片并完成签名（移动端使用，无需登录）
    
    参数:
    - token: 签名令牌
    - file: 签名图片文件（仅支持 PNG/JPEG）
    """
    # 验证令牌
    sign_token = await SignatureTokenService.get_by_token(db, token)
    if not sign_token:
        raise HTTPException(status_code=404, detail="签名链接无效")
    
    is_valid, error_msg = SignatureTokenService.validate_token(sign_token)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    # 验证文件类型
    if not file.content_type or not file.content_type.startswith('image/'):
        raise HTTPException(status_code=400, detail="只支持图片文件")
    
    allowed_types = ['image/png', 'image/jpeg', 'image/jpg']
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="只支持 PNG 或 JPEG 格式")
    
    # 验证文件大小（最大 5MB）
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="文件大小不能超过 5MB")
    
    try:
        # 上传文件
        uploaded_file = await FileManagerService.upload_file(
            db=db,
            file_content=content,
            filename=file.filename or f"signature_{datetime.now().strftime('%Y%m%d%H%M%S')}.png",
            file_size=len(content),
            source='form',  # 归类到表单附件
            parent_id=None,
            is_public=False,
        )
        
        # 获取客户端信息
        ip_address = None
        user_agent = None
        if request:
            ip_address = request.headers.get("X-Forwarded-For", request.client.host if request.client else None)
            user_agent = request.headers.get("User-Agent")
        
        # 完成签名
        sign_token = await SignatureTokenService.complete_signature(
            db=db,
            sign_token=sign_token,
            signature_file_id=uploaded_file.id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        
        return {
            "success": True,
            "message": "签名完成",
            "file_id": sign_token.signature_file_id,
        }
    except Exception as e:
        logger.exception("上传签名图片失败")
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")


@router.post("/signature/complete/{token}", summary="完成签名（无需登录）")
async def complete_signature(
    token: str,
    signature_file_id: str = Form(..., description="签名文件ID"),
    request: Request = None,
    db: AsyncSession = Depends(get_db),
):
    """
    完成签名（移动端使用，无需登录）
    
    参数:
    - token: 签名令牌
    - signature_file_id: 已上传的签名图片文件ID
    """
    sign_token = await SignatureTokenService.get_by_token(db, token)
    if not sign_token:
        raise HTTPException(status_code=404, detail="签名链接无效")
    
    is_valid, error_msg = SignatureTokenService.validate_token(sign_token)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    # 获取客户端信息
    ip_address = None
    user_agent = None
    if request:
        ip_address = request.headers.get("X-Forwarded-For", request.client.host if request.client else None)
        user_agent = request.headers.get("User-Agent")
    
    sign_token = await SignatureTokenService.complete_signature(
        db=db,
        sign_token=sign_token,
        signature_file_id=signature_file_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    
    return {
        "success": True,
        "message": "签名完成",
        "file_id": sign_token.signature_file_id,
    }

