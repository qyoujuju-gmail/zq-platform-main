#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
表单公开分享 API（无需登录）
"""
import logging
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from online_dev.form_data_manager.db_error_handler import handle_db_error
from online_dev.form_data_manager.form_view_submit import FormViewSubmitError
from online_dev.form_manager.form_public_service import (
    PUBLIC_SUBMIT_CLIENT_HEADER,
    FormPublicShareError,
    effective_public_submit_policy,
    get_public_share_schema,
    is_client_already_submitted,
    resolve_public_share,
    submit_public_share,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/form-public", tags=["表单公开分享"])


class FormPublicSubmitIn(BaseModel):
    main: Dict[str, Any] = Field(default_factory=dict, description="主表数据")
    sub_tables: Dict[str, Any] = Field(default_factory=dict, description="子表数据")


def _client_id_from_request(
    request: Request,
    x_form_client_id: Optional[str] = None,
) -> Optional[str]:
    header_name = PUBLIC_SUBMIT_CLIENT_HEADER
    return (
        (x_form_client_id or "").strip()
        or (request.headers.get(header_name) or "").strip()
        or None
    )


@router.get("/{token}", summary="获取公开分享表单配置")
async def get_form_public_share(
    token: str,
    db: AsyncSession = Depends(get_db),
):
    try:
        return await get_public_share_schema(db, token)
    except FormPublicShareError as e:
        raise HTTPException(
            status_code=e.status_code,
            detail={"code": e.code, "message": str(e)},
        )


@router.get("/{token}/submitted", summary="查询当前浏览器是否已提交")
async def get_form_public_submitted(
    token: str,
    request: Request,
    x_form_client_id: Optional[str] = Header(None, alias="X-Form-Client-Id"),
    db: AsyncSession = Depends(get_db),
):
    try:
        _form, view = await resolve_public_share(db, token)
        policy = effective_public_submit_policy(view)
        client_id = _client_id_from_request(request, x_form_client_id)
        if policy != "once_per_browser":
            return {"submitted": False, "submit_policy": policy}
        submitted = await is_client_already_submitted(token, client_id)
        return {"submitted": submitted, "submit_policy": policy}
    except FormPublicShareError as e:
        raise HTTPException(
            status_code=e.status_code,
            detail={"code": e.code, "message": str(e)},
        )


@router.post("/{token}/submit", summary="公开分享提交表单")
async def post_form_public_submit(
    token: str,
    data: FormPublicSubmitIn,
    request: Request,
    x_form_client_id: Optional[str] = Header(None, alias="X-Form-Client-Id"),
    db: AsyncSession = Depends(get_db),
):
    client_id = _client_id_from_request(request, x_form_client_id)
    try:
        return await submit_public_share(
            db,
            token,
            data.model_dump(),
            client_id=client_id,
        )
    except FormViewSubmitError as e:
        raise HTTPException(
            status_code=409,
            detail={"code": e.code, "message": str(e)},
        )
    except FormPublicShareError as e:
        raise HTTPException(
            status_code=e.status_code,
            detail={"code": e.code, "message": str(e)},
        )
    except Exception as e:
        raise handle_db_error(e)
