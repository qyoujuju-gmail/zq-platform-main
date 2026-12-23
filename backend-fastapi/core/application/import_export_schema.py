#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""应用导入导出 Schema（社区版）"""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class ApplicationExportOptions(BaseModel):
    include_dicts: bool = True
    include_data_sources: bool = True
    include_forms: bool = True
    include_form_ddl_metadata: bool = True
    include_pages: bool = True
    include_ai_workflows: bool = True
    include_agents: bool = True
    include_knowledge_bases: bool = True
    include_scheduler_jobs: bool = True
    include_ui_configs: bool = True
    include_menus: bool = True


class FormImportDefaults(BaseModel):
    auto_create_tables: bool = False
    create_schema_if_not_exists: bool = False
    default_db_config: str = "default"
    default_database: str = ""
    default_schema: str = ""
    table_if_exists: Literal["skip", "error", "replace"] = "skip"


class ApplicationCheckResult(BaseModel):
    code_exists: bool = False
    name_exists: bool = False
    suggest_code: Optional[str] = None
    can_import: bool = True


class ResourceCheckItem(BaseModel):
    ref: str = Field(..., description="资源引用 type:code")
    resource_type: str
    code: str
    code_exists: bool = False
    can_import: bool = True
    message: str = ""


class ConflictItem(BaseModel):
    ref: str
    resource_type: str
    code: str
    suggested_action: Literal["skip", "overwrite", "rename"] = "skip"


class WarningItem(BaseModel):
    ref: str = ""
    message: str
    severity: Literal["info", "warning", "error"] = "warning"


class DependencyRef(BaseModel):
    from_ref: str = Field(..., alias="from", serialization_alias="from")
    to_ref: str = Field(..., alias="to", serialization_alias="to")
    ref_type: str = ""

    model_config = {"populate_by_name": True}


class ApplicationImportPreview(BaseModel):
    format_version: str
    package_token: str
    source_application: Dict[str, Any]
    can_import: bool
    application_check: ApplicationCheckResult
    resource_checks: List[ResourceCheckItem] = []
    conflicts: List[ConflictItem] = []
    warnings: List[WarningItem] = []
    missing_dependencies: List[DependencyRef] = []
    import_order: List[str] = []
    stats: Dict[str, int] = {}
    database_connections: List[Dict[str, Any]] = Field(default_factory=list)


class ApplicationImportRequest(BaseModel):
    package_token: str
    mode: Literal["create_new", "merge", "overwrite"] = "create_new"
    target_code: Optional[str] = None
    target_name: Optional[str] = None
    resource_actions: Dict[str, str] = Field(default_factory=dict)
    rename_map: Dict[str, str] = Field(default_factory=dict)
    connection_map: Dict[str, str] = Field(default_factory=dict)
    connection_passwords: Dict[str, str] = Field(default_factory=dict)
    form_defaults: Optional[FormImportDefaults] = None
    async_import: bool = False


class ImportItemResult(BaseModel):
    ref: str
    status: Literal["success", "failed", "skipped"] = "success"
    message: Optional[str] = None
    new_id: Optional[str] = None


class ImportLogEntry(BaseModel):
    ref: str = ""
    status: str = ""
    message: str = ""


class ApplicationImportResult(BaseModel):
    success: bool
    application_id: Optional[str] = None
    application_code: Optional[str] = None
    message: str = ""
    items: List[ImportItemResult] = []
    warnings: List[WarningItem] = []
    task_id: Optional[str] = None


class ImportTaskStatus(BaseModel):
    task_id: str
    status: Literal["pending", "running", "completed", "failed"] = "pending"
    progress: int = 0
    total: int = 0
    message: str = ""
    result: Optional[ApplicationImportResult] = None
    logs: List[ImportLogEntry] = Field(default_factory=list)
    items: List[ImportItemResult] = Field(default_factory=list)
