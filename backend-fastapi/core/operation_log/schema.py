#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
操作日志 Schema
"""
from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field, ConfigDict

from app.base_schema import CSTDatetime


class OperationLogCreate(BaseModel):
    """操作日志创建"""
    operator_id: Optional[str] = Field(None, description="操作人ID")
    operator_name: Optional[str] = Field(None, description="操作人用户名")
    dept_id: Optional[str] = Field(None, description="部门ID")
    module: Optional[str] = Field(None, description="模块")
    title: Optional[str] = Field(None, description="操作标题")
    business_type: Optional[str] = Field(None, description="业务动作类型")
    method: str = Field(..., description="HTTP方法")
    request_url: str = Field(..., description="请求URL")
    request_params: Optional[Dict[str, Any]] = Field(None, description="请求参数")
    response_code: Optional[int] = Field(None, description="响应状态码")
    status: int = Field(default=1, description="操作状态")
    error_msg: Optional[str] = Field(None, description="错误信息")
    cost_time: Optional[int] = Field(None, description="耗时(毫秒)")
    client_ip: Optional[str] = Field(None, description="客户端IP")
    ip_location: Optional[str] = Field(None, description="IP属地")
    user_agent: Optional[str] = Field(None, description="用户代理")
    browser_type: Optional[str] = Field(None, description="浏览器类型")
    os_type: Optional[str] = Field(None, description="操作系统")
    device_type: Optional[str] = Field(None, description="设备类型")
    remark: Optional[str] = Field(None, description="备注")


class OperationLogUpdate(BaseModel):
    """操作日志更新"""
    remark: Optional[str] = Field(None, description="备注")


class OperationLogOut(BaseModel):
    """操作日志输出"""
    id: str
    operator_id: Optional[str] = None
    operator_name: Optional[str] = None
    dept_id: Optional[str] = None
    module: Optional[str] = None
    title: Optional[str] = None
    business_type: Optional[str] = None
    method: str
    request_url: str
    request_params: Optional[Dict[str, Any]] = None
    response_code: Optional[int] = None
    status: int
    error_msg: Optional[str] = None
    cost_time: Optional[int] = None
    client_ip: Optional[str] = None
    ip_location: Optional[str] = None
    user_agent: Optional[str] = None
    browser_type: Optional[str] = None
    os_type: Optional[str] = None
    device_type: Optional[str] = None
    remark: Optional[str] = None
    sys_create_datetime: CSTDatetime

    status_display: Optional[str] = None
    business_type_display: Optional[str] = None
    module_display: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class OperationLogCleanIn(BaseModel):
    """清理操作日志输入"""
    days: int = Field(default=90, ge=1, description="保留天数")


class OperationLogStatsOut(BaseModel):
    """操作日志统计概览"""
    total_count: int = Field(..., description="总操作次数")
    success_count: int = Field(..., description="成功次数")
    failed_count: int = Field(..., description="失败次数")
    success_rate: float = Field(..., description="成功率(%)")
    unique_operators: int = Field(..., description="操作人数")
    unique_modules: int = Field(..., description="涉及模块数")
