#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
系统字体 API - 获取服务器可用字体列表（PDF/HTML 导出等场景共用）
"""
from fastapi import APIRouter

from core.fonts.font_service import FontService

router = APIRouter(tags=["系统字体"])


@router.get("/fonts", summary="获取服务器支持的字体列表")
async def get_available_fonts():
    """获取服务器上可用的字体列表"""
    return FontService.get_available_fonts()
