#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
报表设计器数据模型

表结构由 alembic/versions/c3d4e5f6g7h8_add_report_tables.py 创建，此处仅做 ORM 映射，
字段定义必须与该迁移保持一致，否则运行时会查询到不存在的列。

三层结构：
    ReportTemplate（报表元数据/设置）
        └── ReportVersion（设计版本，一个报表可有多个版本，同一时刻只有一个启用）
                └── ReportDataset（数据集，绑定数据源与字段映射）
"""
from sqlalchemy import Boolean, Column, Integer, JSON, SmallInteger, String, Text

from app.base_model import BaseModel


class ReportTemplate(BaseModel):
    """报表元数据（对应 report_template）"""
    __tablename__ = "report_template"

    # 所属应用（逻辑外键关联 core_application）
    application_id = Column(String(21), nullable=True, index=True, comment="所属应用ID")

    name = Column(String(100), nullable=False, comment="报表名称")
    code = Column(String(100), unique=True, nullable=False, comment="报表编码")
    category = Column(String(50), nullable=True, comment="分类")
    description = Column(Text, nullable=True, comment="描述")
    status = Column(String(20), nullable=True, index=True, default="draft",
                    comment="状态: draft/published")

    # 运行时能力开关（设计器"报表设置"面板）
    allow_export = Column(Boolean, nullable=True, default=True, comment="允许导出")
    allow_print = Column(Boolean, nullable=True, default=True, comment="允许打印")
    allow_watermark = Column(Boolean, nullable=True, default=False, comment="允许水印")
    watermark_config = Column(JSON, nullable=True, comment="水印配置")


class ReportVersion(BaseModel):
    """报表设计版本（对应 report_version）"""
    __tablename__ = "report_version"

    template_id = Column(String(21), nullable=False, index=True, comment="模板ID")
    version = Column(Integer, nullable=True, index=True, default=1, comment="版本号")
    state = Column(SmallInteger, nullable=True, index=True, default=0,
                   comment="版本状态: 0-设计中 1-启用中 2-已归档")

    # 设计产物：Univer snapshot + 单元格绑定，其余为设计器各面板配置
    snapshot = Column(JSON, nullable=True, comment="Univer snapshot")
    cells = Column(JSON, nullable=True, comment="单元格绑定")
    query_list = Column(JSON, nullable=True, comment="查询条件")
    sort_list = Column(JSON, nullable=True, comment="排序")
    column_list = Column(JSON, nullable=True, comment="分栏")
    fence_list = Column(JSON, nullable=True, comment="围栏")
    convert_config = Column(JSON, nullable=True, comment="转换配置")


class ReportDataset(BaseModel):
    """报表数据集（对应 report_dataset）"""
    __tablename__ = "report_dataset"

    version_id = Column(String(21), nullable=False, index=True, comment="版本ID")
    data_source_id = Column(String(21), nullable=False, index=True, comment="数据源ID")
    alias = Column(String(100), nullable=False, comment="别名")

    field_mapping = Column(JSON, nullable=True, comment="字段映射")
    convert_config = Column(JSON, nullable=True, comment="转换配置")
