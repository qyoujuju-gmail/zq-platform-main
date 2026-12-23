#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""文件分享链接模型"""
from sqlalchemy import Column, String, Integer, DateTime, Boolean, Index

from app.base_model import BaseModel


class FileShareLink(BaseModel):
    """带可选提取码与过期时间的文件分享链接"""

    __tablename__ = "core_file_share_link"

    token = Column(String(64), unique=True, nullable=False, comment="分享链接令牌")
    file_id = Column(String(36), nullable=False, comment="文件ID")
    password_hash = Column(String(128), nullable=True, comment="提取码哈希")
    expires_at = Column(DateTime, nullable=True, comment="过期时间(NULL永不过期)")
    max_access_count = Column(Integer, nullable=True, comment="最大访问次数")
    access_count = Column(Integer, nullable=False, default=0, comment="已访问次数")
    revoked = Column(Boolean, nullable=False, default=False, comment="是否已撤销")
    created_by = Column(String(36), nullable=True, comment="创建人用户ID")

    __table_args__ = (
        Index("ix_file_share_link_file_id", "file_id"),
        Index("ix_file_share_link_expires_at", "expires_at"),
    )
