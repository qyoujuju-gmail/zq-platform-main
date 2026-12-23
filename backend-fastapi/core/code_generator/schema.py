#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
编码生成器 Schema 定义
"""
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class CodeSegmentSchema(BaseModel):
    """编码段配置"""
    id: str
    type: str
    value: Optional[str] = None
    dateSource: Optional[str] = "current"
    yearFormat: Optional[str] = "YYYY"
    padZero: Optional[bool] = True
    sourceField: Optional[str] = None
    valueSource: Optional[str] = "value"
    aliasMap: Optional[Dict[str, str]] = None
    browseCodeField: Optional[str] = None
    seqLength: Optional[int] = 4
    seqResetRule: Optional[str] = "by_composition"


class CodeGenerateRequest(BaseModel):
    """编码生成请求（兼容 v1 + v2）"""
    rule_version: int = Field(default=1, description="规则版本: 1=旧版, 2=段式")
    prefix: str = Field(default="", description="前缀")
    separator: str = Field(default="", description="分隔符")
    generate_mode: str = Field(default="date_seq", description="生成模式")
    date_format: str = Field(default="YYYYMMDD", description="日期格式")
    seq_length: int = Field(default=4, ge=1, le=10, description="序号长度")
    seq_reset_rule: str = Field(default="daily", description="序号重置规则")
    random_length: int = Field(default=6, ge=4, le=20, description="随机字符长度")
    custom_template: str = Field(default="", description="自定义模板")
    business_type: str = Field(default="default", description="业务类型")
    # v2
    segments: List[CodeSegmentSchema] = Field(default_factory=list)
    form_code: str = Field(default="", description="表单编码")
    field_code: str = Field(default="", description="字段编码")
    form_context: Dict[str, Any] = Field(default_factory=dict)
    field_labels: Dict[str, str] = Field(default_factory=dict)
    reserved_enabled: bool = Field(default=True, description="是否跳过预留号")


class CodeGenerateResponse(BaseModel):
    """编码生成响应"""
    code: str = Field(..., description="生成的编码")
    composition_key: Optional[str] = None
    incomplete: bool = False
    missing_fields: List[str] = Field(default_factory=list)
    segment_values: List[str] = Field(default_factory=list)
    current_seq: Optional[int] = None
    next_seq: Optional[int] = None


class CodePreviewRequest(BaseModel):
    """编码预览请求"""
    segments: List[CodeSegmentSchema] = Field(default_factory=list)
    separator: str = Field(default="")
    form_context: Dict[str, Any] = Field(default_factory=dict)
    field_labels: Dict[str, str] = Field(default_factory=dict)


class CodePreviewResponse(BaseModel):
    """编码预览响应"""
    code: str
    composition_key: str = ""
    incomplete: bool = False
    missing_fields: List[str] = Field(default_factory=list)
    segment_values: List[str] = Field(default_factory=list)


class CodeCurrentSeqRequest(BaseModel):
    """当前流水号查询"""
    segments: List[CodeSegmentSchema] = Field(default_factory=list)
    form_code: str
    field_code: str
    separator: str = Field(default="")
    form_context: Dict[str, Any] = Field(default_factory=dict)
    field_labels: Dict[str, str] = Field(default_factory=dict)


class CodeCurrentSeqResponse(BaseModel):
    """当前流水号响应"""
    composition_key: str = ""
    incomplete: bool = False
    missing_fields: List[str] = Field(default_factory=list)
    current_seq: Optional[int] = None
    next_seq: Optional[int] = None


class CodeReservedCreate(BaseModel):
    form_code: str
    field_code: str
    composition_key: str
    reserved_numbers: str
    description: str = ""


class CodeReservedUpdate(BaseModel):
    reserved_numbers: Optional[str] = None
    description: Optional[str] = None


class CodeReservedResponse(BaseModel):
    id: str
    form_code: str
    field_code: str
    composition_key: str
    reserved_numbers: str
    description: str = ""
    sys_create_datetime: Optional[str] = None


class CodeReservedListQuery(BaseModel):
    form_code: str
    field_code: str
    composition_key: Optional[str] = None
