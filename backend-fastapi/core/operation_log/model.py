#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
操作日志模型 - Operation Log Model
记录平台级 API 操作审计信息
"""
from sqlalchemy import Column, String, Text, Integer, Index, JSON

from app.base_model import BaseModel


class OperationLog(BaseModel):
    """操作日志模型"""
    __tablename__ = "core_operation_log"

    operator_id = Column(String(21), nullable=True, index=True, comment="操作人ID")
    operator_name = Column(String(150), nullable=True, index=True, comment="操作人用户名")
    dept_id = Column(String(21), nullable=True, index=True, comment="操作人部门ID")
    module = Column(String(50), nullable=True, index=True, comment="模块")
    title = Column(String(200), nullable=True, comment="操作标题")
    business_type = Column(String(20), nullable=True, index=True, comment="业务动作类型")
    method = Column(String(10), nullable=False, index=True, comment="HTTP方法")
    request_url = Column(String(500), nullable=False, comment="请求URL")
    request_params = Column(JSON, nullable=True, comment="请求参数(JSON)")
    response_code = Column(Integer, nullable=True, comment="HTTP响应状态码")
    status = Column(Integer, default=1, index=True, comment="操作状态: 0-失败, 1-成功")
    error_msg = Column(String(500), nullable=True, comment="错误信息")
    cost_time = Column(Integer, nullable=True, comment="耗时(毫秒)")
    client_ip = Column(String(50), nullable=True, index=True, comment="客户端IP")
    ip_location = Column(String(100), nullable=True, comment="IP属地")
    user_agent = Column(Text, nullable=True, comment="用户代理")
    browser_type = Column(String(50), nullable=True, comment="浏览器类型")
    os_type = Column(String(50), nullable=True, comment="操作系统")
    device_type = Column(String(20), nullable=True, comment="设备类型")
    remark = Column(String(255), nullable=True, comment="备注")

    __table_args__ = (
        Index("ix_op_log_operator_datetime", "operator_id", "sys_create_datetime"),
        Index("ix_op_log_module_type_datetime", "module", "business_type", "sys_create_datetime"),
        Index("ix_op_log_status_datetime", "status", "sys_create_datetime"),
    )
