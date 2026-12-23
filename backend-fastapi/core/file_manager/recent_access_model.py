#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""用户最近打开记录"""
from sqlalchemy import Column, String, Integer, DateTime, Index, UniqueConstraint

from app.base_model import BaseModel


class FileRecentAccess(BaseModel):
    """当前用户最近打开/预览过的文件"""

    __tablename__ = "core_file_recent_access"

    user_id = Column(String(36), nullable=False, comment="用户ID")
    file_id = Column(String(36), nullable=False, comment="文件ID")
    last_accessed_at = Column(DateTime, nullable=False, comment="最后访问时间")
    access_count = Column(Integer, nullable=False, default=1, comment="访问次数")

    __table_args__ = (
        UniqueConstraint("user_id", "file_id", name="uq_file_recent_user_file"),
        Index("ix_file_recent_user_accessed", "user_id", "last_accessed_at"),
        Index("ix_file_recent_file_id", "file_id"),
    )
