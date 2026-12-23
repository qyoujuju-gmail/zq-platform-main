#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
报表设计器 API

与配套前端（report-manager 构建产物）的契约对齐，注意这里**故意混用**两种命名：
  - 读接口（详情/版本/列表/数据集）    → snake_case
  - 写设计数据（save/preview 的入参）  → camelCase
  - 元信息、设置、发布、导入          → snake_case
这是既有约定，不要"统一"掉。

路由顺序：字面量路径（/list、/categories、/code/{code}、/data/*、/version/*）
必须声明在 /{report_id} 之前。
"""
import json
import logging
from typing import Any, Dict, List, Optional
from urllib.parse import quote

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.base_schema import PaginatedResponse
from app.database import get_db
from app.db_dialect import format_datetime_value
from core.application.model import Application
from online_dev.report_manager import render_service
from online_dev.report_manager.model import ReportVersion
from online_dev.report_manager.schema import (
    ReportCreateIn,
    ReportImportCheckIn,
    ReportImportCheckOut,
    ReportImportIn,
    ReportListOut,
    ReportOut,
    ReportPublishIn,
    ReportUpdateIn,
)
from online_dev.report_manager.service import (
    ReportService,
    ReportServiceException,
    _json_dict,
    load_data_source_map,
    serialize_datasets,
    serialize_version_content,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/report", tags=["报表设计器"])


def _format_datetime(dt) -> str:
    return format_datetime_value(dt)


# ============ 出参构造（snake_case） ============

def _build_report_out(report, has_release_menu: bool = False) -> Dict[str, Any]:
    """
    报表（模板层）出参。

    设计数据不在这里返回：前端会另外调 /versions + /version/{id}。
    """
    return {
        "id": str(report.id),
        "application_id": report.application_id,
        "name": report.name,
        "code": report.code,
        "category": report.category or "",
        "description": report.description or "",
        "sort": report.sort or 0,
        "status": report.status or "draft",
        "allow_export": bool(report.allow_export) if report.allow_export is not None else True,
        "allow_print": bool(report.allow_print) if report.allow_print is not None else True,
        "allow_watermark": bool(report.allow_watermark) if report.allow_watermark is not None else False,
        "watermark_config": _json_dict(report.watermark_config),
        "has_release_menu": has_release_menu,
        "sys_create_datetime": _format_datetime(report.sys_create_datetime),
        "sys_update_datetime": _format_datetime(report.sys_update_datetime),
    }


def _build_list_out(report, application_name: str = "", application_code: str = "",
                    has_release_menu: bool = False) -> Dict[str, Any]:
    payload = _build_report_out(report, has_release_menu)
    payload.update({
        "application_name": application_name,
        "application_code": application_code,
    })
    return payload


def _build_version_out(version: ReportVersion) -> Dict[str, Any]:
    """版本列表元素（snake_case；前端用 id 做切换与删除）。"""
    return {
        "id": str(version.id),
        "version": version.version,
        "state": version.state,
        "sys_create_datetime": _format_datetime(version.sys_create_datetime),
        "sys_update_datetime": _format_datetime(version.sys_update_datetime),
    }


async def _detail_payload(db: AsyncSession, report) -> Dict[str, Any]:
    released = await ReportService.get_release_menu(db, str(report.id))
    return _build_report_out(report, has_release_menu=released is not None)


# ============ 列表与详情 ============

@router.get("/list", response_model=PaginatedResponse[ReportListOut], summary="报表列表")
async def list_reports(
        application_id: str = Query(None, alias="applicationId", description="所属应用ID"),
        name: str = Query(None, description="报表名称"),
        code: str = Query(None, description="报表编码"),
        category: str = Query(None, description="分类"),
        status: str = Query(None, description="状态"),
        page: int = Query(1, ge=1, description="页码"),
        page_size: int = Query(20, ge=1, le=100, alias="pageSize", description="每页数量"),
        db: AsyncSession = Depends(get_db),
):
    """分页查询报表（自动应用数据权限）"""
    result = await ReportService.list_with_data_scope(
        db=db, page=page, page_size=page_size,
        application_id=application_id, name=name, code=code,
        category=category, status=status,
    )

    items = result["items"]
    app_ids = list({r.application_id for r in items if r.application_id})
    app_info: Dict[str, Dict[str, str]] = {}
    if app_ids:
        rows = await db.execute(
            select(Application.id, Application.name, Application.code).where(Application.id.in_(app_ids))
        )
        app_info = {row.id: {"name": row.name, "code": row.code} for row in rows}

    released_codes = await ReportService.get_released_codes(db, items)

    return PaginatedResponse(
        items=[
            _build_list_out(
                item,
                app_info.get(item.application_id, {}).get("name", ""),
                app_info.get(item.application_id, {}).get("code", ""),
                has_release_menu=item.code in released_codes,
            )
            for item in items
        ],
        total=result["total"],
    )


@router.get("/categories", response_model=List[str], summary="报表分类列表")
async def list_categories(db: AsyncSession = Depends(get_db)):
    return await ReportService.get_categories(db)


@router.get("/code/{code}", summary="按编码获取报表")
async def get_report_by_code(code: str, db: AsyncSession = Depends(get_db)):
    try:
        report = await ReportService.get_by_code(db, code)
        return await _detail_payload(db, report)
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ============ 保存设计 ============

@router.post("/save", summary="保存报表设计")
async def save_report_design(
        request: Request,
        payload: Dict[str, Any] = Body(..., description="设计内容（snapshot/cells/dataSetList 等）"),
        db: AsyncSession = Depends(get_db),
):
    """
    设计器保存，返回 {version_id}。

    用宽松的 Dict 接收：设计内容字段随前端演进，严格校验会把合法请求挡在门外。
    """
    try:
        return await ReportService.save_design(db, payload, request.state.user_id)
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ============ 导入 / 导出配置 ============

@router.post("/import/check", response_model=ReportImportCheckOut, summary="导入预检查")
async def check_import(data: ReportImportCheckIn, db: AsyncSession = Depends(get_db)):
    try:
        return await ReportService.check_import(db, data.code)
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/import", summary="导入报表配置")
async def import_report(
        request: Request,
        data: ReportImportIn,
        db: AsyncSession = Depends(get_db),
):
    try:
        report = await ReportService.import_config(
            db, data.model_dump(exclude_none=True), request.state.user_id
        )
        return await _detail_payload(db, report)
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ============ 版本 ============

@router.get("/versions", summary="报表版本列表（query 参数）")
async def list_versions_by_query(
        report_id: str = Query(..., alias="reportId", description="报表ID"),
        db: AsyncSession = Depends(get_db),
):
    return await _versions_payload(db, report_id)


@router.get("/version/{version_id}", summary="版本详情（含设计数据）")
async def get_version(version_id: str, db: AsyncSession = Depends(get_db)):
    try:
        version = await ReportService.get_version(db, version_id)
        datasets = await ReportService.list_datasets(db, str(version.id))
        data_source_map = await load_data_source_map(db, datasets)

        payload = serialize_version_content(version)
        payload["datasets"] = serialize_datasets(datasets, data_source_map)
        payload["template_id"] = version.template_id
        payload["sys_create_datetime"] = _format_datetime(version.sys_create_datetime)
        payload["sys_update_datetime"] = _format_datetime(version.sys_update_datetime)
        return payload
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/version/{version_id}/copy", summary="复制版本")
async def copy_version(
        request: Request,
        version_id: str,
        db: AsyncSession = Depends(get_db),
):
    try:
        version = await ReportService.copy_version(db, version_id, request.state.user_id)
        return {"version_id": str(version.id), "version": version.version, "state": version.state}
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/version/{version_id}", summary="删除版本")
async def delete_version(version_id: str, db: AsyncSession = Depends(get_db)):
    try:
        await ReportService.delete_version(db, version_id)
        return {"success": True}
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


async def _versions_payload(db: AsyncSession, report_id: str) -> List[Dict[str, Any]]:
    try:
        versions = await ReportService.list_versions(db, report_id)
        return [_build_version_out(item) for item in versions]
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ============ 取数 / 预览 ============

async def _render_payload(
        db: AsyncSession,
        identifier: str,
        params: Dict[str, Any],
        override: Optional[Dict[str, Any]] = None,
        prefer_active: bool = True,
) -> Dict[str, Any]:
    """
    构造渲染出参。

    里程碑 1：snapshot/cells 原样回传，数据以 datasets 形式附带，
    单元格扩展（分组/汇总/表达式/分栏）尚未实现，因此会在 warnings 里明确标注。
    """
    report, version = await render_service.resolve_version(db, identifier, prefer_active=prefer_active)
    executed = await render_service.execute_datasets(db, str(version.id), params)

    content = serialize_version_content(version)
    if override:
        for key in ("snapshot", "cells"):
            if isinstance(override.get(key), dict):
                content[key] = override[key]

    warnings: List[Dict[str, Any]] = list(executed.get("errors") or [])
    warnings.append({
        "severity": "warning",
        "message": "单元格扩展引擎（分组/汇总/表达式/分栏）尚未实现，当前仅返回数据集原始行数据",
    })

    return {
        "snapshot": content.get("snapshot") or {},
        "cells": content.get("cells") or {},
        "chartData": [],
        "fullName": report.name,
        "allowExport": bool(report.allow_export),
        "allowPrint": bool(report.allow_print),
        "allowWatermark": bool(report.allow_watermark),
        "watermarkConfig": _json_dict(report.watermark_config),
        "watermark": {
            "show": bool(report.allow_watermark),
            "config": _json_dict(report.watermark_config),
        },
        "warnings": warnings,
        # 附加：便于联调核对取数是否正确
        "templateId": str(report.id),
        "code": report.code,
        "versionId": str(version.id),
        "version": version.version,
        "state": version.state,
        "datasets": executed.get("datasets") or {},
    }


@router.post("/data/preview-design", summary="设计态预览（按版本）")
async def preview_design(
        payload: Dict[str, Any] = Body(default_factory=dict),
        version_id: str = Query(None, alias="versionId", description="版本ID"),
        report_id: str = Query(None, alias="reportId", description="报表ID"),
        code: str = Query(None, description="报表编码"),
        db: AsyncSession = Depends(get_db),
):
    """设计态预览：用前端未保存的草稿（snapshot/cells）叠加服务端数据集取数。"""
    identifier = version_id or report_id or code or str(
        payload.get("versionId") or payload.get("reportId")
        or payload.get("templateId") or payload.get("code") or ""
    )
    params = payload.get("params") or {}

    try:
        return await _render_payload(
            db, identifier, params, override=payload, prefer_active=False
        )
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/data/preview-template", summary="运行时预览（按模板）")
async def preview_template(
        payload: Dict[str, Any] = Body(default_factory=dict),
        template_id: str = Query(None, alias="templateId", description="模板/报表ID"),
        db: AsyncSession = Depends(get_db),
):
    """运行时预览：优先使用启用中的版本（state=1）。"""
    identifier = template_id or str(
        payload.get("templateId") or payload.get("reportId")
        or payload.get("versionId") or payload.get("code") or ""
    )
    params = payload.get("params") or {}

    try:
        return await _render_payload(db, identifier, params, prefer_active=True)
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/data/query-list/{version_id}", summary="查询条件（按版本）")
async def get_query_list(version_id: str, db: AsyncSession = Depends(get_db)):
    try:
        version = await ReportService.get_version(db, version_id)
        return {"queryList": render_service.build_query_list(version)}
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/data/query-list/code/{code}", summary="查询条件（按报表编码）")
async def get_query_list_by_code(code: str, db: AsyncSession = Depends(get_db)):
    try:
        report = await ReportService.get_by_code(db, code)
        active = await ReportService.get_active_version(db, str(report.id))
        version = active or await ReportService.get_design_version(db, str(report.id))
        return {
            "templateId": str(report.id),
            "fullName": report.name,
            "queryList": render_service.build_query_list(version),
        }
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ============ 导出 ============

def _excel_response(content: bytes, filename: str) -> StreamingResponse:
    # 前端文件名是硬编码的，不解析 Content-Disposition；这里仍带上，便于直接用 curl 取。
    return StreamingResponse(
        iter([content]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}",
            "Access-Control-Expose-Headers": "Content-Disposition",
        },
    )


@router.post("/data/export-excel", summary="设计态导出 Excel（query 定位）")
@router.post("/data/{version_id}/export-excel-design", summary="设计态导出 Excel（路径为版本ID）")
async def export_excel_design(
        version_id: str = None,
        payload: Dict[str, Any] = Body(default_factory=dict),
        db: AsyncSession = Depends(get_db),
):
    """
    导出 Excel。里程碑 1：每个数据集一个 sheet，版式引擎尚未实现。
    """
    identifier = version_id or str(
        payload.get("versionId") or payload.get("reportId")
        or payload.get("templateId") or payload.get("code") or ""
    )
    params = payload.get("params") or {}

    try:
        report, version = await render_service.resolve_version(db, identifier, prefer_active=False)
        content = await render_service.export_excel(db, version, params)
        return _excel_response(content, f"{report.code}.xlsx")
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/data/export-excel/template", summary="运行时导出 Excel")
async def export_excel_template(
        payload: Dict[str, Any] = Body(default_factory=dict),
        template_id: str = Query(None, alias="templateId"),
        db: AsyncSession = Depends(get_db),
):
    identifier = template_id or str(
        payload.get("templateId") or payload.get("reportId")
        or payload.get("versionId") or payload.get("code") or ""
    )
    params = payload.get("params") or {}

    try:
        report, version = await render_service.resolve_version(db, identifier, prefer_active=True)
        content = await render_service.export_excel(db, version, params)
        return _excel_response(content, f"{report.code}.xlsx")
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/data/upload/file", summary="上传报表素材")
async def upload_report_file():
    """设计器图片素材上传，依赖文件中心存储策略，里程碑 2 接入。"""
    raise HTTPException(status_code=501, detail="报表素材上传尚未接入文件中心，请先用图片 URL 方式")


@router.post("/data/downImg", summary="图片转存")
async def download_image():
    raise HTTPException(status_code=501, detail="图片转存尚未实现")


# ============ 报表 CRUD ============

@router.post("", summary="创建报表")
async def create_report(
        request: Request,
        data: ReportCreateIn,
        db: AsyncSession = Depends(get_db),
):
    try:
        report = await ReportService.create(db, data.model_dump(exclude_none=True), request.state.user_id)
        return await _detail_payload(db, report)
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/batch", summary="批量删除报表")
async def batch_delete_reports(
        ids: List[str] = Query(..., description="报表ID列表"),
        db: AsyncSession = Depends(get_db),
):
    return {"count": await ReportService.batch_delete(db, ids)}


@router.get("/{report_id}/versions", summary="版本列表")
async def list_versions(report_id: str, db: AsyncSession = Depends(get_db)):
    return await _versions_payload(db, report_id)


@router.get("/{report_id}/release-menu", summary="已发布菜单")
async def get_release_menu(report_id: str, db: AsyncSession = Depends(get_db)):
    try:
        menu = await ReportService.get_release_menu(db, report_id)
        return {"published": menu is not None, "menu": menu}
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/{report_id}/export", summary="导出报表配置")
async def export_report_config(report_id: str, db: AsyncSession = Depends(get_db)):
    try:
        config = await ReportService.export_config(db, report_id)
        content = json.dumps(config, ensure_ascii=False, indent=2)
        return StreamingResponse(
            iter([content]),
            media_type="application/json",
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{quote(config['code'])}.json",
                "Access-Control-Expose-Headers": "Content-Disposition",
            },
        )
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{report_id}/copy", summary="复制报表")
async def copy_report(
        request: Request,
        report_id: str,
        new_code: str = Query(..., alias="newCode", description="新报表编码"),
        new_name: str = Query(None, alias="newName", description="新报表名称"),
        db: AsyncSession = Depends(get_db),
):
    try:
        report = await ReportService.copy(db, report_id, new_code, new_name, request.state.user_id)
        return await _detail_payload(db, report)
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{report_id}/publish", summary="发布到菜单")
async def publish_report(
        report_id: str,
        data: Optional[ReportPublishIn] = Body(default=None),
        db: AsyncSession = Depends(get_db),
):
    try:
        config = data.model_dump(exclude_none=True) if data else {}
        report = await ReportService.publish(db, report_id, config)
        return await _detail_payload(db, report)
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{report_id}/unpublish", summary="取消发布")
async def unpublish_report(report_id: str, db: AsyncSession = Depends(get_db)):
    try:
        report = await ReportService.unpublish(db, report_id)
        return await _detail_payload(db, report)
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/{report_id}", summary="报表详情")
async def get_report(report_id: str, db: AsyncSession = Depends(get_db)):
    try:
        return await _detail_payload(db, await ReportService.get(db, report_id))
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/{report_id}", summary="更新报表（部分更新）")
async def update_report(
        request: Request,
        report_id: str,
        data: ReportUpdateIn,
        db: AsyncSession = Depends(get_db),
):
    try:
        report = await ReportService.update(
            db, report_id, data.model_dump(exclude_none=True), request.state.user_id
        )
        return await _detail_payload(db, report)
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/{report_id}", summary="删除报表")
async def delete_report(report_id: str, db: AsyncSession = Depends(get_db)):
    try:
        report = await ReportService.get(db, report_id)
        payload = await _detail_payload(db, report)
        await ReportService.delete(db, report_id)
        return payload
    except ReportServiceException as exc:
        raise HTTPException(status_code=400, detail=str(exc))
