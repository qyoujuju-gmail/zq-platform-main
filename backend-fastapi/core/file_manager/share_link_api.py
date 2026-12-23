#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""文件分享链接管理 API（需登录 + manage）"""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.base_schema import ResponseModel
from app.database import get_db
from core.file_manager.activity_service import FileActivityActions, FileActivityService
from core.file_manager.share_link_service import FileShareLinkService, ShareLinkError

router = APIRouter(prefix="/file_manager", tags=["文件分享链接"])


class CreateShareLinkIn(BaseModel):
    password: Optional[str] = Field(None, description="提取码（可选）")
    expires_in: Optional[str] = Field(
        None,
        alias="expiresIn",
        description="过期预设: 1d/7d/30d/never 或秒数字符串",
    )
    expires_at: Optional[datetime] = Field(
        None, alias="expiresAt", description="自定义过期时间"
    )
    max_access_count: Optional[int] = Field(
        None, alias="maxAccessCount", description="最大访问次数"
    )

    model_config = {"populate_by_name": True}


async def _require_manage(
    request: Request,
    file_id: str,
    db: AsyncSession,
):
    from core.file_manager.access_service import AccessService
    from core.file_manager.service import FileManagerService

    file_obj = await FileManagerService.get_by_id(db, file_id)
    if not file_obj:
        raise HTTPException(status_code=404, detail="文件不存在")
    if file_obj.type not in ("file", "folder"):
        raise HTTPException(status_code=400, detail="不支持的资源类型")
    if getattr(file_obj, "is_system", False):
        raise HTTPException(status_code=400, detail="系统文件夹不支持分享")
    user_id = getattr(request.state, "user_id", None)
    is_superuser = getattr(request.state, "is_superuser", False)
    access = await AccessService.resolve(
        db, file_obj, user_id, is_superuser=is_superuser
    )
    if not access.can_manage:
        raise HTTPException(status_code=403, detail="无权管理此资源")
    return file_obj


def _http_from_share_error(exc: ShareLinkError) -> HTTPException:
    return HTTPException(
        status_code=exc.status_code,
        detail={"code": exc.code, "message": str(exc)},
    )


@router.get("/{file_id}/share-links", summary="列出文件分享链接")
async def list_share_links(
    file_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    await _require_manage(request, file_id, db)
    links = await FileShareLinkService.list_by_file(db, file_id)
    return {
        "items": [FileShareLinkService.to_manage_dict(link) for link in links],
    }


@router.post("/{file_id}/share-links", summary="创建文件分享链接")
async def create_share_link(
    file_id: str,
    data: CreateShareLinkIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    file_obj = await _require_manage(request, file_id, db)
    user_id = getattr(request.state, "user_id", None)
    try:
        link = await FileShareLinkService.create(
            db,
            file_obj=file_obj,
            created_by=user_id,
            password=data.password,
            expires_in=data.expires_in,
            expires_at=data.expires_at,
            max_access_count=data.max_access_count,
        )
    except ShareLinkError as exc:
        raise _http_from_share_error(exc) from exc

    ip = request.client.host if request.client else ""
    await FileActivityService.log(
        db,
        file_id=file_id,
        action=FileActivityActions.SHARE_LINK_CREATE,
        operator_id=user_id,
        extra_data={
            "link_id": link.id,
            "has_password": bool(link.password_hash),
            "expires_at": FileShareLinkService.to_manage_dict(link).get("expiresAt"),
        },
        ip_address=ip or "",
    )
    result = FileShareLinkService.to_manage_dict(link)
    # 仅创建响应附带明文密码便于复制（列表不再返回）
    if data.password and str(data.password).strip():
        result["password"] = str(data.password).strip()
    return result


@router.delete(
    "/{file_id}/share-links/{link_id}",
    response_model=ResponseModel,
    summary="撤销文件分享链接",
)
async def revoke_share_link(
    file_id: str,
    link_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    await _require_manage(request, file_id, db)
    try:
        await FileShareLinkService.revoke(db, file_id=file_id, link_id=link_id)
    except ShareLinkError as exc:
        raise _http_from_share_error(exc) from exc

    user_id = getattr(request.state, "user_id", None)
    ip = request.client.host if request.client else ""
    await FileActivityService.log(
        db,
        file_id=file_id,
        action=FileActivityActions.SHARE_LINK_REVOKE,
        operator_id=user_id,
        extra_data={"link_id": link_id},
        ip_address=ip or "",
    )
    return ResponseModel(message="分享链接已撤销")
