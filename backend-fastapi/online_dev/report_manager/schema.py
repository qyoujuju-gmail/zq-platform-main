#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
报表设计器 Schema 定义

注意：本模块的出参统一用 camelCase，因为配套的报表设计器前端是按 camelCase 读字段的
（见 report-settings 构建产物里的 allowExport / watermarkConfig 等）。
入参用 alias + populate_by_name，camelCase 与 snake_case 都能接。
"""
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

STATUS_DRAFT = "draft"
STATUS_PUBLISHED = "published"


class _Camel(BaseModel):
    """允许 camelCase（alias）与 snake_case（字段名）两种入参。"""
    model_config = ConfigDict(populate_by_name=True, extra="allow")


# ============ 报表元数据 ============

class ReportCreateIn(_Camel):
    """创建报表"""
    application_id: Optional[str] = Field(None, alias="applicationId", description="所属应用ID")
    name: str = Field(..., description="报表名称")
    code: str = Field(..., description="报表编码（全局唯一）")
    category: Optional[str] = Field("", description="分类")
    description: Optional[str] = Field("", description="描述")
    sort: int = Field(0, description="排序")

    allow_export: bool = Field(True, alias="allowExport", description="允许导出")
    allow_print: bool = Field(True, alias="allowPrint", description="允许打印")
    allow_watermark: bool = Field(False, alias="allowWatermark", description="显示水印")
    watermark_config: Optional[Dict[str, Any]] = Field(
        None, alias="watermarkConfig", description="水印配置"
    )

    # 可选：创建时直接带设计内容
    snapshot: Optional[Dict[str, Any]] = Field(None, description="Univer snapshot")
    cells: Optional[Dict[str, Any]] = Field(None, description="单元格属性表（对象）")
    query_list: Optional[List[Any]] = Field(None, alias="queryList", description="查询条件")
    sort_list: Optional[List[Any]] = Field(None, alias="sortList", description="排序")
    column_list: Optional[List[Any]] = Field(None, alias="columnList", description="分栏")
    fence_list: Optional[List[Any]] = Field(None, alias="fenceList", description="围栏")
    convert_config: Optional[Dict[str, Any]] = Field(
        None, alias="convertConfig", description="转换配置"
    )
    datasets: Optional[List[Dict[str, Any]]] = Field(None, description="数据集")


class ReportUpdateIn(_Camel):
    """更新报表元数据与设置（不动设计内容）"""
    name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    sort: Optional[int] = None
    allow_export: Optional[bool] = Field(None, alias="allowExport")
    allow_print: Optional[bool] = Field(None, alias="allowPrint")
    allow_watermark: Optional[bool] = Field(None, alias="allowWatermark")
    watermark_config: Optional[Dict[str, Any]] = Field(None, alias="watermarkConfig")


class ReportPublishIn(_Camel):
    """发布到菜单"""
    menu_name: Optional[str] = Field(None, alias="menuName", description="菜单名称")
    menu_parent_id: Optional[str] = Field(None, alias="menuParentId", description="上级菜单ID")
    menu_icon: Optional[str] = Field(None, alias="menuIcon", description="菜单图标")
    menu_order: int = Field(0, alias="menuOrder", description="菜单排序")


# ============ 出参（snake_case：读接口的契约就是 snake_case） ============

class ReportDatasetOut(BaseModel):
    id: str
    alias: str
    data_source_id: Optional[str] = None
    data_source_code: str = ""
    data_source_name: str = ""
    field_mapping: Dict[str, Any] = Field(default_factory=dict)
    convert_config: Dict[str, Any] = Field(default_factory=dict)
    sort: int = 0


class ReportVersionOut(BaseModel):
    id: str
    version: Optional[int] = None
    state: Optional[int] = None
    sys_create_datetime: Optional[str] = None
    sys_update_datetime: Optional[str] = None


class ReportOut(BaseModel):
    """报表（模板层）出参；设计数据走 /versions + /version/{id}"""
    id: str
    application_id: Optional[str] = None
    name: str
    code: str
    category: str = ""
    description: str = ""
    sort: int = 0
    status: str = STATUS_DRAFT

    allow_export: bool = True
    allow_print: bool = True
    allow_watermark: bool = False
    watermark_config: Dict[str, Any] = Field(default_factory=dict)

    has_release_menu: bool = False
    sys_create_datetime: Optional[str] = None
    sys_update_datetime: Optional[str] = None


class ReportListOut(ReportOut):
    application_name: str = ""
    application_code: str = ""


# ============ 导入导出 ============

class ReportImportCheckIn(_Camel):
    code: str = Field(..., description="报表编码")


class ReportImportCheckOut(BaseModel):
    code_exists: bool = Field(..., description="报表编码是否已存在")
    can_import: bool = Field(..., description="是否可以直接导入")


class ReportImportIn(_Camel):
    """导入报表配置（结构与导出的 JSON 一致）"""
    application_id: Optional[str] = Field(None, alias="applicationId")
    name: str
    code: str
    category: Optional[str] = ""
    description: Optional[str] = ""
    status: Optional[str] = STATUS_DRAFT
    allow_export: Optional[bool] = Field(True, alias="allowExport")
    allow_print: Optional[bool] = Field(True, alias="allowPrint")
    allow_watermark: Optional[bool] = Field(False, alias="allowWatermark")
    watermark_config: Optional[Dict[str, Any]] = Field(None, alias="watermarkConfig")

    snapshot: Optional[Dict[str, Any]] = None
    cells: Optional[Dict[str, Any]] = None
    query_list: Optional[List[Any]] = Field(None, alias="queryList")
    sort_list: Optional[List[Any]] = Field(None, alias="sortList")
    column_list: Optional[List[Any]] = Field(None, alias="columnList")
    fence_list: Optional[List[Any]] = Field(None, alias="fenceList")
    convert_config: Optional[Any] = Field(None, alias="convertConfig")
    datasets: Optional[List[Dict[str, Any]]] = None
