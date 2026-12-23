#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
编码生成器数据模型
"""
from sqlalchemy import Column, String, Integer, Index, Text
from app.base_model import BaseModel


class CodeSequence(BaseModel):
    """编码序号表"""
    __tablename__ = "code_sequence"

    business_type = Column(String(100), nullable=False, default="default", comment="业务类型(旧版兼容)")
    prefix = Column(String(50), default="", comment="前缀(旧版兼容)")
    date_key = Column(String(20), default="", comment="日期键（用于按日期重置）")
    current_seq = Column(Integer, default=0, comment="当前序号")

    # v2 段式规则
    form_code = Column(String(100), default="", comment="表单编码")
    field_code = Column(String(100), default="", comment="编码字段名")
    composition_key = Column(String(500), default="", comment="编号组成键")

    __table_args__ = (
        Index('idx_business_prefix_date', 'business_type', 'prefix', 'date_key'),
        Index(
            'idx_code_seq_v2',
            'form_code',
            'field_code',
            'composition_key',
            'date_key',
        ),
    )


class CodeReservedNumber(BaseModel):
    """编码预留号"""
    __tablename__ = "code_reserved_number"

    form_code = Column(String(100), nullable=False, comment="表单编码")
    field_code = Column(String(100), nullable=False, comment="编码字段名")
    composition_key = Column(String(500), nullable=False, comment="编号组成键")
    reserved_numbers = Column(Text, nullable=False, comment="预留流水号，格式 5,6-10,23")
    description = Column(Text, default="", comment="描述")

    __table_args__ = (
        Index(
            'idx_code_reserved_lookup',
            'form_code',
            'field_code',
            'composition_key',
        ),
    )
