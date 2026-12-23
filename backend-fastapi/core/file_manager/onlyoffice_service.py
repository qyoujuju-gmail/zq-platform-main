#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""社区版 OnlyOffice 桩：功能已移除，保留 ACL 与类型判断兼容。"""
from __future__ import annotations

import os
from typing import Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from core.file_manager.access_service import AccessService
from core.file_manager.model import FileManager

OFFICE_BINARY_EXTS = frozenset({
    'doc', 'docx', 'docm', 'dot', 'dotx', 'odt', 'rtf', 'txt',
    'xls', 'xlsx', 'xlsm', 'xlsb', 'csv', 'ods',
    'ppt', 'pptx', 'pptm', 'odp',
    'pdf',
})


class OnlyOfficeService:
    @staticmethod
    def is_enabled() -> bool:
        return False

    @staticmethod
    def ds_public_url(origin: Optional[str] = None) -> str:
        return ""

    @staticmethod
    def is_office_file(file_ext: Optional[str], file_name: Optional[str] = None) -> bool:
        ext = (file_ext or "").lower().lstrip(".")
        if not ext and file_name:
            ext = os.path.splitext(file_name)[1].lower().lstrip(".")
        return ext in OFFICE_BINARY_EXTS

    @staticmethod
    async def resolve_access(
        db: AsyncSession,
        node: Optional[FileManager],
        user_id: Optional[str],
        is_superuser: bool = False,
    ) -> Tuple[bool, bool, bool]:
        return await AccessService.resolve_access_tuple(
            db, node, user_id, is_superuser=is_superuser
        )

    @staticmethod
    async def build_editor_config(*_args, **_kwargs):
        raise RuntimeError("社区版不支持 OnlyOffice 在线编辑")
