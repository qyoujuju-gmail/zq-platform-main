#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
文件/文件夹协作者（节点级 ACL）
"""
from sqlalchemy import Column, String, Index, UniqueConstraint

from app.base_model import BaseModel


class FileCollaborator(BaseModel):
    """文件/文件夹协作者（节点 ACL）"""
    __tablename__ = "core_file_collaborator"

    file_id = Column(String(36), nullable=False, comment="节点ID（文件或文件夹）")
    subject_type = Column(
        String(20), nullable=False, default='user', comment="授权对象类型: user/dept"
    )
    subject_id = Column(String(36), nullable=False, comment="授权对象ID（用户/部门）")
    permission = Column(
        String(10), nullable=False, default='view', comment="权限: view/edit/manage"
    )

    __table_args__ = (
        Index('ix_file_collaborator_file_id', 'file_id'),
        Index('ix_file_collaborator_subject', 'subject_type', 'subject_id'),
        UniqueConstraint(
            'file_id', 'subject_type', 'subject_id',
            name='uq_file_collaborator_file_subject',
        ),
    )
