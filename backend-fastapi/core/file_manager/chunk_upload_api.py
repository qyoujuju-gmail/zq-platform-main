#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
分块上传API
"""
import hashlib
import mimetypes
import os
import shutil
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from utils.redis import CacheManager, RedisClient
from app.base_schema import ResponseModel
from core.file_manager.model import FileManager
from core.file_manager.onlyoffice_service import OnlyOfficeService
from core.file_manager.schema import (
    InitChunkUploadIn,
    InitChunkUploadOut,
    UploadChunkOut,
    MergeChunksIn,
    ChunkUploadStatusOut,
    FileManagerResponse,
)
from core.file_manager.service import FileManagerService, NameConflictError
from core.file_manager.storage_backends import get_storage_backend
from core.file_manager.version_service import FileVersionService

router = APIRouter(prefix="/file_manager/chunk", tags=["分块上传"])

# 分块上传临时目录
CHUNK_UPLOAD_DIR = os.path.join('media', 'chunk_uploads')
os.makedirs(CHUNK_UPLOAD_DIR, exist_ok=True)

# 缓存过期时间（7天）
CACHE_EXPIRE_SECONDS = 7 * 24 * 3600

# 分片上传会话信息走 CacheManager；已上传分块集合仍用原生 Redis Set
chunk_cache = CacheManager(prefix="file_manager:")


def get_chunk_upload_key(upload_id: str) -> str:
    """获取分块上传的缓存键"""
    return f'chunk_upload:{upload_id}'


def get_chunk_set_key(upload_id: str) -> str:
    """获取分块上传的已上传分块集合键（使用Redis Set保证原子性）"""
    return f'chunk_upload_set:{upload_id}'


def get_chunk_dir(upload_id: str) -> str:
    """获取分块存储目录"""
    chunk_dir = os.path.join(CHUNK_UPLOAD_DIR, upload_id)
    os.makedirs(chunk_dir, exist_ok=True)
    return chunk_dir


def get_chunk_path(upload_id: str, chunk_index: int) -> str:
    """获取分块文件路径"""
    return os.path.join(get_chunk_dir(upload_id), f'chunk_{chunk_index}')


def _build_file_response(item: FileManager) -> dict:
    """构建文件响应"""
    return {
        "id": item.id,
        "name": item.name,
        "file_type": item.type,
        "parent_id": item.parent_id,
        "parent_name": None,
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
        "has_children": False,
        "updated_time": item.sys_update_datetime.isoformat() if item.sys_update_datetime else (
            item.sys_create_datetime.isoformat() if item.sys_create_datetime else None
        ),
        "sys_create_datetime": item.sys_create_datetime,
        "sys_update_datetime": item.sys_update_datetime,
    }


async def _ensure_replace_permission(
    request: Request,
    db: AsyncSession,
    replace_file_id: str,
) -> FileManager:
    target = await FileManagerService.get_by_id(db, replace_file_id)
    if not target or target.type != 'file':
        raise HTTPException(status_code=404, detail="替换目标文件不存在")
    user_id = getattr(request.state, 'user_id', None)
    is_superuser = getattr(request.state, 'is_superuser', False)
    _, can_edit, _ = await OnlyOfficeService.resolve_access(
        db, target, user_id, is_superuser=is_superuser
    )
    if not can_edit:
        raise HTTPException(status_code=403, detail="无权覆盖此文件")
    return target


@router.post("/init", response_model=InitChunkUploadOut, summary="初始化分块上传")
async def init_chunk_upload(
    request: Request,
    data: InitChunkUploadIn,
    db: AsyncSession = Depends(get_db),
):
    """
    初始化分块上传
    
    - 检查文件是否已存在（秒传功能）
    - 生成上传ID
    - 计算分块数量
    - 返回上传配置信息
    """
    # 与普通上传保持一致的扩展名黑名单
    file_ext = os.path.splitext(data.filename or '')[1].lower()
    if file_ext in FileManagerService.BLOCKED_EXTENSIONS:
        raise HTTPException(
            status_code=400, detail=f"不允许上传此类型文件: {file_ext}"
        )

    user_id = getattr(request.state, "user_id", None)
    try:
        resolved_name, resolved_replace = await FileManagerService.resolve_upload_filename(
            db,
            parent_id=data.parent_id,
            filename=data.filename,
            name_conflict_policy=data.name_conflict_policy,
            source=None,
            replace_file_id=data.replace_file_id,
            creator_id=user_id,
        )
    except NameConflictError as e:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "NAME_CONFLICT",
                "message": str(e),
                "existingFileId": e.existing_file_id,
                "existingName": e.existing_name,
            },
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if resolved_replace:
        await _ensure_replace_permission(request, db, resolved_replace)
    elif data.parent_id:
        from core.file_manager.access_service import AccessService

        parent = await FileManagerService.get_by_id(db, data.parent_id)
        if not parent or parent.type != 'folder':
            raise HTTPException(status_code=404, detail="父文件夹不存在")
        user_id = getattr(request.state, 'user_id', None)
        is_superuser = getattr(request.state, 'is_superuser', False)
        access = await AccessService.resolve(
            db, parent, user_id, is_superuser=is_superuser
        )
        if not access.can_edit:
            raise HTTPException(status_code=403, detail="无权上传到此文件夹")

    # 检查文件是否已存在（秒传）：复用存储路径，但在当前目录创建新记录
    if data.file_hash:
        existing_file = await FileManagerService.get_by_md5(db, data.file_hash, data.total_size)
        storage = get_storage_backend()

        if existing_file and storage.exists(existing_file.storage_path):
            from utils.context import get_current_user_id_from_context
            from core.file_manager.activity_service import (
                FileActivityActions,
                FileActivityService,
            )

            creator_id = get_current_user_id_from_context()
            folder_path = ''
            if data.parent_id:
                parent = await FileManagerService.get_by_id(db, data.parent_id)
                if parent and parent.type == 'folder':
                    folder_path = parent.path

            # 覆盖上传秒传：复用已有 blob，先快照旧内容再更新目标行
            if resolved_replace:
                file_ext = os.path.splitext(resolved_name)[1].lower()
                mime_type = mimetypes.guess_type(resolved_name)[0] or 'application/octet-stream'
                full_path = (
                    os.path.join(folder_path, resolved_name).replace('\\', '/')
                    if folder_path else resolved_name
                )
                target = await FileManagerService.get_by_id(db, resolved_replace)
                if not target or target.type != 'file':
                    raise HTTPException(status_code=404, detail="替换目标文件不存在")
                if not (
                    target.md5 == data.file_hash
                    and int(target.size or 0) == data.total_size
                ):
                    await FileVersionService.create_from_current_file(
                        db,
                        target,
                        source='upload_replace',
                        operator_id=creator_id,
                        change_summary='upload replace (instant)',
                        skip_same_md5=False,
                        commit=False,
                    )
                    target.storage_type = existing_file.storage_type
                    target.storage_path = existing_file.storage_path
                    target.url = existing_file.url
                    target.size = data.total_size
                    target.md5 = data.file_hash
                    target.mime_type = mime_type
                    target.file_ext = file_ext
                    target.office_key_version = (target.office_key_version or 0) + 1
                target.name = resolved_name or target.name
                if data.parent_id is not None and data.parent_id != target.parent_id:
                    raise HTTPException(
                        status_code=400,
                        detail="覆盖上传不能更改父目录，请使用移动功能",
                    )
                target.is_public = data.is_public
                target.sys_modifier_id = creator_id
                await db.commit()
                await db.refresh(target)
                await FileActivityService.log(
                    db,
                    file_id=target.id,
                    action=FileActivityActions.UPLOAD_REPLACE,
                    operator_id=creator_id,
                    extra_data={'size': target.size, 'md5': target.md5, 'name': target.name},
                )
                return {
                    'upload_id': str(uuid.uuid4()),
                    'chunk_size': data.chunk_size,
                    'total_chunks': 0,
                    'uploaded_chunks': [],
                    'file_exists': True,
                    'file_id': target.id,
                }

            # 新建秒传：再次确保同级唯一
            resolved_name = await FileManagerService.allocate_unique_filename(
                db, data.parent_id, resolved_name, creator_id=creator_id
            )
            file_ext = os.path.splitext(resolved_name)[1].lower()
            mime_type = mimetypes.guess_type(resolved_name)[0] or 'application/octet-stream'
            full_path = (
                os.path.join(folder_path, resolved_name).replace('\\', '/')
                if folder_path else resolved_name
            )

            file_record = FileManager(
                name=resolved_name,
                type='file',
                parent_id=data.parent_id,
                path=full_path,
                size=data.total_size,
                file_ext=file_ext,
                mime_type=mime_type,
                storage_type=existing_file.storage_type,
                storage_path=existing_file.storage_path,
                url=existing_file.url,
                md5=data.file_hash,
                is_public=data.is_public,
                sys_creator_id=creator_id,
                sys_modifier_id=creator_id,
            )
            db.add(file_record)
            await db.commit()
            await db.refresh(file_record)
            await FileActivityService.log(
                db,
                file_id=file_record.id,
                action=FileActivityActions.UPLOAD,
                operator_id=creator_id,
                extra_data={'size': file_record.size, 'name': file_record.name},
            )

            return {
                'upload_id': str(uuid.uuid4()),
                'chunk_size': data.chunk_size,
                'total_chunks': 0,
                'uploaded_chunks': [],
                'file_exists': True,
                'file_id': file_record.id,
            }
    
    # 生成上传ID
    upload_id = str(uuid.uuid4())
    
    # 计算总分块数
    total_chunks = (data.total_size + data.chunk_size - 1) // data.chunk_size
    
    # 在缓存中保存上传信息（文件名/替换目标已按策略解析）
    upload_info = {
        'upload_id': upload_id,
        'filename': resolved_name,
        'total_size': data.total_size,
        'chunk_size': data.chunk_size,
        'total_chunks': total_chunks,
        'uploaded_chunks': [],
        'parent_id': data.parent_id,
        'is_public': data.is_public,
        'replace_file_id': resolved_replace,
        # 非覆盖：合并阶段用 rename 抵御 init→merge 间的同名竞态，避免分片白传后 409
        'name_conflict_policy': (
            (data.name_conflict_policy or 'replace')
            if resolved_replace
            else 'rename'
        ),
        'created_at': datetime.now().isoformat(),
    }
    
    cache_key = get_chunk_upload_key(upload_id)
    await chunk_cache.set(cache_key, upload_info, expire=CACHE_EXPIRE_SECONDS)
    
    # 初始化已上传分块集合（使用Redis Set保证并发安全）
    set_key = get_chunk_set_key(upload_id)
    client = await RedisClient.get_client()
    await client.delete(set_key)
    await client.expire(set_key, CACHE_EXPIRE_SECONDS)
    
    return {
        'upload_id': upload_id,
        'chunk_size': data.chunk_size,
        'total_chunks': total_chunks,
        'uploaded_chunks': [],
        'file_exists': False,
        'file_id': None,
    }


@router.post("/upload", response_model=UploadChunkOut, summary="上传分块")
async def upload_chunk(
    upload_id: str = Form(..., alias="uploadId"),
    chunk_index: int = Form(..., alias="chunkIndex"),
    chunk: UploadFile = File(...),
):
    """
    上传单个分块
    
    - 接收分块数据
    - 保存到临时目录
    - 更新上传进度
    """
    # 获取上传信息
    cache_key = get_chunk_upload_key(upload_id)
    upload_info = await chunk_cache.get(cache_key)
    
    if not upload_info:
        raise HTTPException(status_code=404, detail="上传会话不存在或已过期")
    
    # 验证分块索引
    if chunk_index < 0 or chunk_index >= upload_info['total_chunks']:
        raise HTTPException(status_code=400, detail=f"无效的分块索引: {chunk_index}")
    
    # 保存分块文件
    chunk_path = get_chunk_path(upload_id, chunk_index)
    
    try:
        chunk_content = await chunk.read()
        with open(chunk_path, 'wb') as f:
            f.write(chunk_content)
        
        # 使用 Redis SADD 原子操作更新已上传分块集合，保证并发安全
        set_key = get_chunk_set_key(upload_id)
        client = await RedisClient.get_client()
        await client.sadd(set_key, str(chunk_index))
        await client.expire(set_key, CACHE_EXPIRE_SECONDS)
        
        return {
            'chunk_index': chunk_index,
            'uploaded': True,
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分块上传失败: {str(e)}")


@router.get("/status", response_model=ChunkUploadStatusOut, summary="获取分块上传状态")
async def get_chunk_upload_status(
    upload_id: str = Query(..., alias="uploadId"),
):
    """
    获取分块上传状态
    
    - 查询已上传的分块
    - 返回上传进度
    """
    cache_key = get_chunk_upload_key(upload_id)
    upload_info = await chunk_cache.get(cache_key)
    
    if not upload_info:
        raise HTTPException(status_code=404, detail="上传会话不存在或已过期")
    
    # 从 Redis Set 获取已上传分块列表
    set_key = get_chunk_set_key(upload_id)
    client = await RedisClient.get_client()
    uploaded_set = await client.smembers(set_key)
    uploaded_chunks = sorted([int(x) for x in uploaded_set])
    
    completed = len(uploaded_chunks) == upload_info['total_chunks']
    
    return {
        'upload_id': upload_id,
        'filename': upload_info['filename'],
        'total_size': upload_info['total_size'],
        'total_chunks': upload_info['total_chunks'],
        'uploaded_chunks': uploaded_chunks,
        'completed': completed,
    }


@router.post("/merge", response_model=FileManagerResponse, summary="合并分块")
async def merge_chunks(
    request: Request,
    data: MergeChunksIn,
    db: AsyncSession = Depends(get_db),
):
    """
    合并分块文件
    
    - 验证所有分块已上传
    - 按顺序合并分块
    - 计算文件MD5
    - 保存到存储后端
    - 创建数据库记录
    - 清理临时文件
    """
    upload_id = data.upload_id
    cache_key = get_chunk_upload_key(upload_id)
    upload_info = await chunk_cache.get(cache_key)
    
    if not upload_info:
        raise HTTPException(status_code=404, detail="上传会话不存在或已过期")
    
    # 从 Redis Set 获取已上传分块列表
    set_key = get_chunk_set_key(upload_id)
    client = await RedisClient.get_client()
    uploaded_set = await client.smembers(set_key)
    uploaded_chunks = [int(x) for x in uploaded_set]
    
    # 验证所有分块已上传
    if len(uploaded_chunks) != upload_info['total_chunks']:
        missing_chunks = [
            i for i in range(upload_info['total_chunks'])
            if i not in uploaded_chunks
        ]
        raise HTTPException(status_code=400, detail=f"分块上传未完成，缺少分块: {missing_chunks}")
    
    try:
        # 获取父文件夹路径
        folder_path = ''
        if upload_info['parent_id']:
            parent = await FileManagerService.get_by_id(db, upload_info['parent_id'])
            if parent and parent.type == 'folder':
                folder_path = parent.path
        
        # 创建临时合并文件
        temp_merged_path = os.path.join(get_chunk_dir(upload_id), 'merged_file')
        md5_hash = hashlib.md5()
        
        # 按顺序合并分块
        with open(temp_merged_path, 'wb') as merged_file:
            for chunk_index in range(upload_info['total_chunks']):
                chunk_path = get_chunk_path(upload_id, chunk_index)
                
                if not os.path.exists(chunk_path):
                    raise HTTPException(status_code=500, detail=f"分块 {chunk_index} 不存在")
                
                with open(chunk_path, 'rb') as chunk_file:
                    chunk_data = chunk_file.read()
                    merged_file.write(chunk_data)
                    md5_hash.update(chunk_data)
        
        # 计算MD5
        file_md5 = md5_hash.hexdigest()
        
        with open(temp_merged_path, 'rb') as merged_file:
            file_content = merged_file.read()

        replace_file_id = upload_info.get('replace_file_id')
        if replace_file_id:
            await _ensure_replace_permission(request, db, replace_file_id)
        elif upload_info.get('parent_id'):
            # merge 时复验：init 后 ACL 可能被降权/撤销（TOCTOU）
            from core.file_manager.access_service import AccessService

            parent = await FileManagerService.get_by_id(db, upload_info['parent_id'])
            if not parent or parent.type != 'folder':
                raise HTTPException(status_code=404, detail="父文件夹不存在")
            user_id = getattr(request.state, 'user_id', None)
            is_superuser = getattr(request.state, 'is_superuser', False)
            access = await AccessService.resolve(
                db, parent, user_id, is_superuser=is_superuser
            )
            if not access.can_edit:
                raise HTTPException(status_code=403, detail="无权上传到此文件夹")

        try:
            file_obj = await FileManagerService.upload_file(
                db=db,
                file_content=file_content,
                filename=upload_info['filename'],
                file_size=upload_info['total_size'],
                parent_id=upload_info.get('parent_id'),
                is_public=bool(upload_info.get('is_public')),
                replace_file_id=replace_file_id,
                # init 已解析过一次；非覆盖合并默认 rename，避免竞态 409
                name_conflict_policy=(
                    upload_info.get('name_conflict_policy')
                    or ('replace' if replace_file_id else 'rename')
                ),
            )
        except NameConflictError as e:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "NAME_CONFLICT",
                    "message": str(e),
                    "existingFileId": e.existing_file_id,
                    "existingName": e.existing_name,
                },
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        
        # 清理临时文件和缓存
        shutil.rmtree(get_chunk_dir(upload_id), ignore_errors=True)
        await chunk_cache.delete(cache_key)
        await client.delete(set_key)
        
        return _build_file_response(file_obj)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"合并文件失败: {str(e)}")


@router.delete("/cancel", response_model=ResponseModel, summary="取消分块上传")
async def cancel_chunk_upload(
    upload_id: str = Query(..., alias="uploadId"),
):
    """
    取消分块上传
    
    - 清理临时文件
    - 删除缓存信息
    """
    try:
        # 清理临时文件
        shutil.rmtree(get_chunk_dir(upload_id), ignore_errors=True)
        
        # 删除缓存和Set
        cache_key = get_chunk_upload_key(upload_id)
        await chunk_cache.delete(cache_key)
        set_key = get_chunk_set_key(upload_id)
        client = await RedisClient.get_client()
        await client.delete(set_key)
        
        return ResponseModel(message="上传已取消")
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"取消上传失败: {str(e)}")
