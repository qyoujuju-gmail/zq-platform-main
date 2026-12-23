#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""文件版本历史模型"""
from sqlalchemy import Column, String, Text, BigInteger, Integer, Index, UniqueConstraint

from app.base_model import BaseModel


class FileVersion(BaseModel):
    """文件内容版本快照"""
    __tablename__ = "core_file_version"

    file_id = Column(String(36), nullable=False, comment="文件ID")
    version = Column(Integer, nullable=False, comment="版本号（自1递增）")
    name = Column(String(255), nullable=False, comment="快照时文件名")
    storage_type = Column(String(20), default="local", comment="存储类型")
    storage_path = Column(Text, nullable=False, default="", comment="存储路径")
    size = Column(BigInteger, default=0, comment="文件大小(字节)")
    md5 = Column(String(32), nullable=True, comment="文件MD5")
    mime_type = Column(String(200), nullable=True, comment="MIME类型")
    file_ext = Column(String(50), nullable=True, comment="扩展名")
    source = Column(
        String(30),
        nullable=False,
        default="onlyoffice",
        comment="来源: onlyoffice/upload_replace/rollback/code_edit",
    )
    change_summary = Column(String(500), nullable=True, comment="变更摘要")
    operator_id = Column(String(36), nullable=True, comment="操作人ID")

    __table_args__ = (
        UniqueConstraint("file_id", "version", name="uq_file_version_file_ver"),
        Index("ix_file_version_file_created", "file_id", "sys_create_datetime"),
        Index("ix_file_version_storage_path", "storage_path"),
    )
