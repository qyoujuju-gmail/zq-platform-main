#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
操作日志服务层
"""
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, List, Tuple

from sqlalchemy import select, func, and_, delete, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.base_service import BaseService
from core.operation_log.model import OperationLog
from core.operation_log.schema import OperationLogCreate, OperationLogUpdate


STATUS_DISPLAY = {
    0: "失败",
    1: "成功",
}

BUSINESS_TYPE_DISPLAY = {
    "query": "查询",
    "create": "新增",
    "update": "修改",
    "delete": "删除",
    "export": "导出",
    "import": "导入",
    "other": "其他",
}

MODULE_DISPLAY = {
    "core": "系统核心",
    "online_dev": "在线开发",
    "ai": "AI平台",
    "smart-table": "智能表格",
    "scheduler": "定时任务",
    "zq_demo": "示例模块",
}


class OperationLogService(BaseService[OperationLog, OperationLogCreate, OperationLogUpdate]):
    """操作日志服务"""

    model = OperationLog

    excel_columns = {
        "operator_name": "操作人",
        "module": "模块",
        "title": "操作标题",
        "business_type": "动作类型",
        "method": "HTTP方法",
        "request_url": "请求URL",
        "status": "状态",
        "client_ip": "客户端IP",
        "cost_time": "耗时(ms)",
        "sys_create_datetime": "操作时间",
    }
    excel_sheet_name = "操作日志"

    @staticmethod
    def get_status_display(status: int) -> str:
        return STATUS_DISPLAY.get(status, "未知")

    @staticmethod
    def get_business_type_display(business_type: Optional[str]) -> str:
        if not business_type:
            return "其他"
        return BUSINESS_TYPE_DISPLAY.get(business_type, business_type)

    @staticmethod
    def get_module_display(module: Optional[str]) -> str:
        if not module:
            return "未知"
        return MODULE_DISPLAY.get(module, module)

    @classmethod
    async def record(
        cls,
        db: AsyncSession,
        *,
        operator_id: Optional[str] = None,
        operator_name: Optional[str] = None,
        dept_id: Optional[str] = None,
        module: Optional[str] = None,
        title: Optional[str] = None,
        business_type: Optional[str] = None,
        method: str,
        request_url: str,
        request_params: Optional[Dict[str, Any]] = None,
        response_code: Optional[int] = None,
        status: int = 1,
        error_msg: Optional[str] = None,
        cost_time: Optional[int] = None,
        client_ip: Optional[str] = None,
        ip_location: Optional[str] = None,
        user_agent: Optional[str] = None,
        browser_type: Optional[str] = None,
        os_type: Optional[str] = None,
        device_type: Optional[str] = None,
        remark: Optional[str] = None,
    ) -> OperationLog:
        """记录操作日志"""
        log = OperationLog(
            operator_id=operator_id,
            operator_name=operator_name,
            dept_id=dept_id,
            sys_creator_id=operator_id,
            sys_modifier_id=operator_id,
            sys_dept_id=dept_id,
            module=module,
            title=title,
            business_type=business_type,
            method=method,
            request_url=request_url[:500],
            request_params=request_params,
            response_code=response_code,
            status=status,
            error_msg=error_msg[:500] if error_msg else None,
            cost_time=cost_time,
            client_ip=client_ip,
            ip_location=ip_location,
            user_agent=user_agent,
            browser_type=browser_type,
            os_type=os_type,
            device_type=device_type,
            remark=remark,
        )
        db.add(log)
        await db.commit()
        return log

    @classmethod
    async def get_list_with_filters(
        cls,
        db: AsyncSession,
        *,
        page: int = 1,
        page_size: int = 20,
        operator_name: Optional[str] = None,
        module: Optional[str] = None,
        business_type: Optional[str] = None,
        status: Optional[int] = None,
        method: Optional[str] = None,
        client_ip: Optional[str] = None,
        start_datetime: Optional[datetime] = None,
        end_datetime: Optional[datetime] = None,
        keyword: Optional[str] = None,
    ) -> Tuple[List[OperationLog], int]:
        """带筛选条件的分页列表"""
        conditions = [OperationLog.is_deleted == False]  # noqa: E712

        if operator_name:
            conditions.append(OperationLog.operator_name.ilike(f"%{operator_name}%"))
        if module:
            conditions.append(OperationLog.module == module)
        if business_type:
            conditions.append(OperationLog.business_type == business_type)
        if status is not None:
            conditions.append(OperationLog.status == status)
        if method:
            conditions.append(OperationLog.method == method.upper())
        if client_ip:
            conditions.append(OperationLog.client_ip.ilike(f"%{client_ip}%"))
        if start_datetime:
            conditions.append(OperationLog.sys_create_datetime >= start_datetime)
        if end_datetime:
            conditions.append(OperationLog.sys_create_datetime <= end_datetime)
        if keyword:
            conditions.append(
                or_(
                    OperationLog.title.ilike(f"%{keyword}%"),
                    OperationLog.request_url.ilike(f"%{keyword}%"),
                )
            )

        count_stmt = select(func.count(OperationLog.id))
        if conditions:
            count_stmt = count_stmt.where(and_(*conditions))
        total = (await db.execute(count_stmt)).scalar() or 0

        offset = (page - 1) * page_size
        stmt = select(OperationLog)
        if conditions:
            stmt = stmt.where(and_(*conditions))
        stmt = stmt.order_by(OperationLog.sys_create_datetime.desc()).offset(offset).limit(page_size)
        items = list((await db.execute(stmt)).scalars().all())
        return items, total

    @classmethod
    async def clean_old_logs(cls, db: AsyncSession, days: int = 90) -> int:
        """清理旧的操作日志"""
        cutoff_date = datetime.now() - timedelta(days=days)
        stmt = delete(OperationLog).where(OperationLog.sys_create_datetime < cutoff_date)
        result = await db.execute(stmt)
        await db.commit()
        return result.rowcount

    @classmethod
    async def get_stats_overview(cls, db: AsyncSession, days: int = 30) -> Dict[str, Any]:
        """获取统计概览"""
        start_date = datetime.now() - timedelta(days=days)
        base_condition = and_(
            OperationLog.sys_create_datetime >= start_date,
            OperationLog.is_deleted == False,  # noqa: E712
        )

        total = (await db.execute(
            select(func.count(OperationLog.id)).where(base_condition)
        )).scalar() or 0

        success = (await db.execute(
            select(func.count(OperationLog.id)).where(base_condition, OperationLog.status == 1)
        )).scalar() or 0

        failed = total - success
        unique_operators = (await db.execute(
            select(func.count(func.distinct(OperationLog.operator_id))).where(
                base_condition, OperationLog.operator_id.isnot(None)
            )
        )).scalar() or 0

        unique_modules = (await db.execute(
            select(func.count(func.distinct(OperationLog.module))).where(
                base_condition, OperationLog.module.isnot(None)
            )
        )).scalar() or 0

        success_rate = round(success / total * 100, 2) if total > 0 else 0.0

        return {
            "total_count": total,
            "success_count": success,
            "failed_count": failed,
            "success_rate": success_rate,
            "unique_operators": unique_operators,
            "unique_modules": unique_modules,
        }
