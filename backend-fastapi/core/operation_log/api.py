#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
操作日志 API
"""
import logging
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from utils.excel import ExcelHandler
from app.base_schema import PaginatedResponse, ResponseModel
from core.operation_log.model import OperationLog
from core.operation_log.schema import OperationLogOut, OperationLogStatsOut
from core.operation_log.service import OperationLogService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/operation-log", tags=["操作日志"])


def _build_log_out(log: OperationLog) -> dict:
    return {
        "id": str(log.id),
        "operator_id": log.operator_id,
        "operator_name": log.operator_name,
        "dept_id": log.dept_id,
        "module": log.module,
        "title": log.title,
        "business_type": log.business_type,
        "method": log.method,
        "request_url": log.request_url,
        "request_params": log.request_params,
        "response_code": log.response_code,
        "status": log.status,
        "error_msg": log.error_msg,
        "cost_time": log.cost_time,
        "client_ip": log.client_ip,
        "ip_location": log.ip_location,
        "user_agent": log.user_agent,
        "browser_type": log.browser_type,
        "os_type": log.os_type,
        "device_type": log.device_type,
        "remark": log.remark,
        "sys_create_datetime": log.sys_create_datetime,
        "status_display": OperationLogService.get_status_display(log.status),
        "business_type_display": OperationLogService.get_business_type_display(log.business_type),
        "module_display": OperationLogService.get_module_display(log.module),
    }


@router.get("", response_model=PaginatedResponse[OperationLogOut], summary="获取操作日志列表")
async def list_operation_logs(
    operator_name: Optional[str] = Query(None, alias="operatorName", description="操作人"),
    module: Optional[str] = Query(None, description="模块"),
    business_type: Optional[str] = Query(None, alias="businessType", description="动作类型"),
    status: Optional[int] = Query(None, description="状态"),
    method: Optional[str] = Query(None, description="HTTP方法"),
    client_ip: Optional[str] = Query(None, alias="clientIp", description="客户端IP"),
    start_datetime: Optional[datetime] = Query(None, alias="startDatetime", description="开始时间"),
    end_datetime: Optional[datetime] = Query(None, alias="endDatetime", description="结束时间"),
    keyword: Optional[str] = Query(None, description="关键词"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=20, ge=1, le=100, alias="pageSize", description="每页数量"),
    db: AsyncSession = Depends(get_db),
):
    items, total = await OperationLogService.get_list_with_filters(
        db,
        page=page,
        page_size=page_size,
        operator_name=operator_name,
        module=module,
        business_type=business_type,
        status=status,
        method=method,
        client_ip=client_ip,
        start_datetime=start_datetime,
        end_datetime=end_datetime,
        keyword=keyword,
    )
    return PaginatedResponse(items=[_build_log_out(item) for item in items], total=total)


@router.get("/export", summary="导出操作日志Excel")
async def export_operation_logs(
    operator_name: Optional[str] = Query(None, alias="operatorName"),
    module: Optional[str] = Query(None),
    business_type: Optional[str] = Query(None, alias="businessType"),
    status: Optional[int] = Query(None),
    method: Optional[str] = Query(None),
    client_ip: Optional[str] = Query(None, alias="clientIp"),
    start_datetime: Optional[datetime] = Query(None, alias="startDatetime"),
    end_datetime: Optional[datetime] = Query(None, alias="endDatetime"),
    keyword: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """导出操作日志"""
    items, _ = await OperationLogService.get_list_with_filters(
        db,
        page=1,
        page_size=settings.PAGE_MAX_SIZE,
        operator_name=operator_name,
        module=module,
        business_type=business_type,
        status=status,
        method=method,
        client_ip=client_ip,
        start_datetime=start_datetime,
        end_datetime=end_datetime,
        keyword=keyword,
    )

    data = [
        {
            "operator_name": item.operator_name or "",
            "module": OperationLogService.get_module_display(item.module),
            "title": item.title or "",
            "business_type": OperationLogService.get_business_type_display(item.business_type),
            "method": item.method,
            "request_url": item.request_url,
            "status": OperationLogService.get_status_display(item.status),
            "client_ip": item.client_ip or "",
            "cost_time": item.cost_time or 0,
            "sys_create_datetime": item.sys_create_datetime,
        }
        for item in items
    ]
    output = ExcelHandler.export_to_excel(
        data,
        OperationLogService.excel_columns,
        OperationLogService.excel_sheet_name,
    )
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=operation_logs.xlsx"},
    )


@router.get("/stats/overview", response_model=OperationLogStatsOut, summary="获取操作日志统计概览")
async def get_operation_log_stats(
    days: int = Query(30, description="统计天数"),
    db: AsyncSession = Depends(get_db),
):
    stats = await OperationLogService.get_stats_overview(db, days=days)
    return OperationLogStatsOut(**stats)


@router.delete("/batch/delete", response_model=ResponseModel, summary="批量删除操作日志")
async def batch_delete_operation_logs(
    ids: List[str] = Query(..., description="日志ID列表"),
    db: AsyncSession = Depends(get_db),
):
    success_count, _ = await OperationLogService.batch_delete(db, ids, hard=True)
    return ResponseModel(
        message=f"成功删除 {success_count} 条操作日志",
        data={"deleted_count": success_count},
    )


@router.post("/clean", response_model=ResponseModel, summary="清理旧的操作日志")
async def clean_old_operation_logs(
    days: Optional[int] = Query(default=None, ge=1, description="保留天数"),
    db: AsyncSession = Depends(get_db),
):
    if days is None:
        from core.operation_log.config_service import OperationLogConfigService
        days = await OperationLogConfigService.get_retention_days(db)
    deleted_count = await OperationLogService.clean_old_logs(db, days=days)
    return ResponseModel(
        message=f"成功清理 {deleted_count} 条旧操作日志",
        data={"deleted_count": deleted_count},
    )


@router.get("/{log_id}", response_model=OperationLogOut, summary="获取操作日志详情")
async def get_operation_log(log_id: str, db: AsyncSession = Depends(get_db)):
    log = await OperationLogService.get_by_id(db, log_id)
    if not log:
        raise HTTPException(status_code=404, detail="操作日志不存在")
    return _build_log_out(log)


@router.delete("/{log_id}", response_model=ResponseModel, summary="删除操作日志")
async def delete_operation_log(log_id: str, db: AsyncSession = Depends(get_db)):
    success = await OperationLogService.delete(db, log_id, hard=True)
    if not success:
        raise HTTPException(status_code=404, detail="操作日志不存在")
    return ResponseModel(message="操作日志已删除")
