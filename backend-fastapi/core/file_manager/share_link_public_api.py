#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""文件分享链接公开 API（无需登录）"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from core.file_manager.activity_service import FileActivityActions, FileActivityService
from core.file_manager.onlyoffice_service import OnlyOfficeService
from core.file_manager.schema import OnlyOfficeConfigResponse, OnlyOfficeStatusResponse
from core.file_manager.service import FileManagerService
from core.file_manager.share_link_service import FileShareLinkService, ShareLinkError

router = APIRouter(prefix="/file-public", tags=["文件公开分享"])


class UnlockShareLinkIn(BaseModel):
    password: Optional[str] = Field(None, description="提取码")


def _http_from_share_error(exc: ShareLinkError) -> HTTPException:
    return HTTPException(
        status_code=exc.status_code,
        detail={"code": exc.code, "message": str(exc)},
    )


def _root_type(file_obj) -> str:
    return "folder" if getattr(file_obj, "type", None) == "folder" else "file"


@router.get(
    "/onlyoffice/status",
    response_model=OnlyOfficeStatusResponse,
    summary="分享页查询 OnlyOffice 是否可用（无需登录）",
)
async def share_onlyoffice_status(request: Request):
    origin = request.headers.get("origin")
    if not origin:
        referer = request.headers.get("referer") or ""
        if referer.startswith("http"):
            from urllib.parse import urlparse

            parsed = urlparse(referer)
            origin = (
                f"{parsed.scheme}://{parsed.netloc}"
                if parsed.scheme and parsed.netloc
                else None
            )
    return OnlyOfficeStatusResponse(
        enabled=OnlyOfficeService.is_enabled(),
        dsPublicUrl=OnlyOfficeService.ds_public_url(origin),
    )


@router.get("/{token}", summary="获取分享链接元信息")
async def get_share_meta(
    token: str,
    db: AsyncSession = Depends(get_db),
):
    try:
        link, file_obj = await FileShareLinkService.get_meta(db, token)
    except ShareLinkError as exc:
        raise _http_from_share_error(exc) from exc

    return {
        "token": link.token,
        "fileId": file_obj.id,
        "rootType": _root_type(file_obj),
        "name": file_obj.name,
        "fileExt": file_obj.file_ext,
        "mimeType": file_obj.mime_type,
        "fileSize": file_obj.size or 0,
        "needPassword": bool(link.password_hash),
        "expiresAt": FileShareLinkService.dt_iso_utc(link.expires_at),
        "status": FileShareLinkService.link_status(link),
    }


@router.post("/{token}/unlock", summary="解锁分享链接并获取临时访问令牌")
async def unlock_share(
    token: str,
    request: Request,
    data: Optional[UnlockShareLinkIn] = None,
    db: AsyncSession = Depends(get_db),
):
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    body = data or UnlockShareLinkIn()
    try:
        link, file_obj, access_token = await FileShareLinkService.unlock(
            db,
            token,
            password=body.password,
            ip_address=ip,
            user_agent=ua,
        )
    except ShareLinkError as exc:
        raise _http_from_share_error(exc) from exc

    await FileActivityService.log(
        db,
        file_id=file_obj.id,
        action=FileActivityActions.SHARE_LINK_ACCESS,
        operator_id=None,
        operator_name="",
        extra_data={"link_id": link.id, "root_type": _root_type(file_obj)},
        ip_address=ip or "",
    )

    root_type = _root_type(file_obj)
    is_file = root_type == "file"
    return {
        "accessToken": access_token.token,
        "fileId": file_obj.id,
        "rootType": root_type,
        "expiresAt": FileShareLinkService.dt_iso_utc(access_token.expires_at),
        "name": file_obj.name,
        "fileExt": file_obj.file_ext,
        "mimeType": file_obj.mime_type,
        "fileSize": file_obj.size or 0,
        "streamPath": (
            f"/api/core/file_manager/stream/{file_obj.id}?token={access_token.token}"
            if is_file
            else None
        ),
        "downloadPath": (
            f"/api/core/file_manager/stream/{file_obj.id}"
            f"?token={access_token.token}&download=true"
            if is_file
            else None
        ),
        "childrenPath": (
            f"/api/core/file-public/{link.token}/children?accessToken={access_token.token}"
            if not is_file
            else None
        ),
    }


@router.get("/{token}/children", summary="浏览分享文件夹内容")
async def list_share_children(
    token: str,
    accessToken: str = Query(..., description="unlock 后的临时访问令牌"),
    parentId: Optional[str] = Query(None, description="子文件夹 ID，默认分享根"),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await FileShareLinkService.list_children(
            db,
            token,
            access_token=accessToken,
            parent_id=parentId,
        )
    except ShareLinkError as exc:
        raise _http_from_share_error(exc) from exc


@router.get(
    "/{token}/onlyoffice/config",
    response_model=OnlyOfficeConfigResponse,
    summary="分享外链获取 OnlyOffice 只读配置（无需登录）",
)
async def share_onlyoffice_config(
    token: str,
    request: Request,
    accessToken: str = Query(..., description="unlock 后的临时访问令牌"),
    fileId: Optional[str] = Query(
        None, description="文件 ID；文件夹分享时必填，单文件分享可省略"
    ),
    lang: str = Query(default="zh-CN", description="界面语言"),
    theme: str = Query(default="light", description="light|dark"),
    db: AsyncSession = Depends(get_db),
):
    if not OnlyOfficeService.is_enabled():
        raise HTTPException(status_code=503, detail="OnlyOffice 未启用")

    try:
        _link, root, _token_obj = await FileShareLinkService.resolve_share_session(
            db, token, accessToken
        )
    except ShareLinkError as exc:
        raise _http_from_share_error(exc) from exc

    target_id = (fileId or "").strip() or root.id
    file_obj = await FileManagerService.get_by_id(db, target_id)
    if (
        not file_obj
        or file_obj.type != "file"
        or getattr(file_obj, "deleted_at", None)
        or file_obj.is_deleted
    ):
        raise HTTPException(status_code=404, detail="文件不存在")

    if not await FileShareLinkService.is_under_share_root(db, root, file_obj):
        raise HTTPException(status_code=403, detail="文件不在分享范围内")

    if not OnlyOfficeService.is_office_file(file_obj.file_ext, file_obj.name):
        raise HTTPException(status_code=400, detail="不支持的文件类型")

    origin = request.headers.get("origin")
    if not origin:
        referer = request.headers.get("referer") or ""
        if referer.startswith("http"):
            from urllib.parse import urlparse

            parsed = urlparse(referer)
            origin = (
                f"{parsed.scheme}://{parsed.netloc}"
                if parsed.scheme and parsed.netloc
                else None
            )

    try:
        result = await OnlyOfficeService.build_editor_config(
            db,
            file_obj,
            user_id="share-guest",
            username="Guest",
            can_edit=False,
            mode="view",
            lang=lang,
            avatar_url=None,
            request_origin=origin,
            theme=theme,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    return OnlyOfficeConfigResponse(
        config=result["config"],
        mode=result["mode"],
        dsPublicUrl=result["dsPublicUrl"],
        documentType=result["documentType"],
        canEdit=False,
        canManageCollaborators=False,
    )
