#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
文件管理路由
"""
from fastapi import APIRouter

from core.file_manager.api import router as file_manager_router
from core.file_manager.chunk_upload_api import router as chunk_upload_router
from core.file_manager.history_api import router as history_router
from core.file_manager.library_api import router as library_router
from core.file_manager.recent_api import router as recent_router
from core.file_manager.search_api import router as search_router
from core.file_manager.share_link_api import router as share_link_router
from core.file_manager.share_link_public_api import router as share_link_public_router

router = APIRouter()

# 公开分享（匿名白名单路径 /api/core/file-public/...）
router.include_router(share_link_public_router)

# search / recent / library 须在带 /{file_id} 的路由之前注册，避免被路径参数吞掉
router.include_router(search_router)
router.include_router(recent_router)
router.include_router(library_router)
router.include_router(share_link_router)
router.include_router(file_manager_router)
router.include_router(chunk_upload_router)
router.include_router(history_router)
