#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
编码生成器 API
"""
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from core.code_generator.reserved_service import CodeReservedService
from core.code_generator.schema import (
    CodeCurrentSeqRequest,
    CodeCurrentSeqResponse,
    CodeGenerateRequest,
    CodeGenerateResponse,
    CodePreviewRequest,
    CodePreviewResponse,
    CodeReservedCreate,
    CodeReservedResponse,
    CodeReservedUpdate,
)
from core.code_generator.segment_engine import SegmentCodeEngine
from core.code_generator.service import CodeGeneratorService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/code-generator", tags=["编码生成器"])


def _segments_to_dict(segments) -> list:
    result = []
    for s in segments:
        if isinstance(s, dict):
            result.append(s)
        elif hasattr(s, "model_dump"):
            result.append(s.model_dump(by_alias=True))
        else:
            result.append(dict(s))
    return result


def _to_reserved_response(row) -> CodeReservedResponse:
    return CodeReservedResponse(
        id=row.id,
        form_code=row.form_code,
        field_code=row.field_code,
        composition_key=row.composition_key,
        reserved_numbers=row.reserved_numbers,
        description=row.description or "",
        sys_create_datetime=(
            row.sys_create_datetime.isoformat() if row.sys_create_datetime else None
        ),
    )


@router.post("/generate", response_model=CodeGenerateResponse, summary="生成编码")
async def generate_code(
    request: CodeGenerateRequest,
    db: AsyncSession = Depends(get_db),
):
    try:
        if request.rule_version == 2 and request.segments:
            if not request.form_code or not request.field_code:
                raise HTTPException(status_code=400, detail="form_code 和 field_code 不能为空")

            segments = _segments_to_dict(request.segments)
            result = await SegmentCodeEngine.generate(
                db=db,
                segments=segments,
                form_code=request.form_code,
                field_code=request.field_code,
                form_context=request.form_context,
                separator=request.separator,
                field_labels=request.field_labels,
                reserved_enabled=request.reserved_enabled,
                consume_serial=True,
            )
            return CodeGenerateResponse(**result)

        code = await CodeGeneratorService.generate_code(
            db=db,
            prefix=request.prefix,
            separator=request.separator,
            generate_mode=request.generate_mode,
            date_format=request.date_format,
            seq_length=request.seq_length,
            seq_reset_rule=request.seq_reset_rule,
            random_length=request.random_length,
            custom_template=request.custom_template,
            business_type=request.business_type,
        )
        return CodeGenerateResponse(code=code)
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.exception("生成编码失败")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/preview", response_model=CodePreviewResponse, summary="预览编码")
async def preview_code(request: CodePreviewRequest):
    segments = _segments_to_dict(request.segments)
    resolved = SegmentCodeEngine.build_preview_code(
        segments,
        form_context=request.form_context,
        separator=request.separator,
        field_labels=request.field_labels,
    )

    code = request.separator.join(resolved.parts)
    return CodePreviewResponse(
        code=code,
        composition_key=resolved.composition_key,
        incomplete=resolved.incomplete,
        missing_fields=resolved.missing_fields,
        segment_values=resolved.segment_values,
    )


@router.post("/current-seq", response_model=CodeCurrentSeqResponse, summary="查询当前流水号")
async def current_seq(
    request: CodeCurrentSeqRequest,
    db: AsyncSession = Depends(get_db),
):
    segments = _segments_to_dict(request.segments)
    result = await SegmentCodeEngine.get_current_seq_info(
        db=db,
        segments=segments,
        form_code=request.form_code,
        field_code=request.field_code,
        form_context=request.form_context,
        separator=request.separator,
        field_labels=request.field_labels,
    )
    return CodeCurrentSeqResponse(**result)


@router.get("/reserved", response_model=List[CodeReservedResponse], summary="预留编号列表")
async def list_reserved(
    form_code: str = Query(...),
    field_code: str = Query(...),
    composition_key: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    rows = await CodeReservedService.list_reserved(
        db, form_code, field_code, composition_key
    )
    return [_to_reserved_response(r) for r in rows]


@router.post("/reserved", response_model=CodeReservedResponse, summary="创建预留编号")
async def create_reserved(
    request: CodeReservedCreate,
    db: AsyncSession = Depends(get_db),
):
    try:
        row = await CodeReservedService.create_reserved(db, request)
        return _to_reserved_response(row)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.put("/reserved/{reserved_id}", response_model=CodeReservedResponse, summary="更新预留编号")
async def update_reserved(
    reserved_id: str,
    request: CodeReservedUpdate,
    db: AsyncSession = Depends(get_db),
):
    try:
        row = await CodeReservedService.update_reserved(db, reserved_id, request)
        return _to_reserved_response(row)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.delete("/reserved/{reserved_id}", summary="删除预留编号")
async def delete_reserved(
    reserved_id: str,
    db: AsyncSession = Depends(get_db),
):
    try:
        await CodeReservedService.delete_reserved(db, reserved_id)
        return {"success": True}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
