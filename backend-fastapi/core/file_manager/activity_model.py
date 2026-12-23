#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""文件活动日志模型"""
from sqlalchemy import Column, String, Text, JSON, Index

from app.base_model import BaseModel


class FileActivity(BaseModel):
    """文件生命周期活动日志"""
    __tablename__ = "core_file_activity"

    file_id = Column(String(36), nullable=False, comment="文件/文件夹ID")
    action = Column(String(40), nullable=False, comment="操作类型")
    operator_id = Column(String(36), nullable=True, comment="操作人ID")
    operator_name = Column(String(100), nullable=True, default="", comment="操作人名称")
    comment = Column(Text, default="", comment="备注")
    extra_data = Column(JSON, default=dict, comment="额外数据")
    ip_address = Column(String(50), default="", comment="IP地址")

    __table_args__ = (
        Index("ix_file_activity_file_created", "file_id", "sys_create_datetime"),
        Index("ix_file_activity_operator_created", "operator_id", "sys_create_datetime"),
        Index("ix_file_activity_action", "action"),
    )
