#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
表单管理 Schema 定义
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, ConfigDict

from ai_platform.schemas.agent_schema import AttachmentInput


# ============ 表单元数据 Schema ============

class FormMetaBase(BaseModel):
    """表单基础信息"""
    application_id: Optional[str] = Field(None, description="所属应用ID")
    name: str = Field(..., description="表单名称")
    code: str = Field(..., pattern=r"^[a-zA-Z][a-zA-Z0-9_]*$", description="表单编码（字母开头，只能包含字母、数字和下划线）")
    form_type: str = Field("normal", description="表单类型: normal-普通表单, workflow-流程表单")
    description: str = Field("", description="描述")
    sort: int = Field(0, description="排序")
    show_in_mobile: bool = Field(False, description="是否在移动端显示")
    globally_visible: bool = Field(False, description="是否全局可见（供其他应用引用）")
    icon: str = Field("", description="图标")
    icon_bg_color: str = Field("", description="图标背景色")


class FormSubTableSchema(BaseModel):
    """子表关联配置"""
    table_name: str = Field(..., description="从表名")
    table_schema: str = Field("", description="从表Schema")
    table_database: str = Field("", description="从表数据库")
    alias: str = Field("", description="别名")
    foreign_key: str = Field(..., description="外键字段")
    related_field: str = Field("id", description="关联主表字段")
    relation_type: str = Field("one-to-many", description="关联类型")
    sort: int = Field(0, description="排序")


class FormMetaCreateIn(FormMetaBase):
    """创建表单请求"""
    db_config: str = Field(..., description="数据库配置名")
    main_table: str = Field(..., description="主表名")
    main_table_schema: str = Field("", description="主表Schema")
    main_table_database: str = Field("", description="主表数据库")
    form_config: Dict[str, Any] = Field(default_factory=dict, description="表单设计配置")
    list_config: Dict[str, Any] = Field(default_factory=dict, description="列表设计配置")
    views_config: Dict[str, Any] = Field(default_factory=dict, description="视图设计配置")
    sub_tables: List[FormSubTableSchema] = Field(default_factory=list, description="子表配置")


class FormMetaUpdateIn(BaseModel):
    """更新表单请求"""
    name: Optional[str] = Field(None, description="表单名称")
    form_type: Optional[str] = Field(None, description="表单类型")
    description: Optional[str] = Field(None, description="描述")
    sort: Optional[int] = Field(None, description="排序")
    show_in_mobile: Optional[bool] = Field(None, description="是否在移动端显示")
    globally_visible: Optional[bool] = Field(None, description="是否全局可见（供其他应用引用）")
    icon: Optional[str] = Field(None, description="图标")
    icon_bg_color: Optional[str] = Field(None, description="图标背景色")
    db_config: Optional[str] = Field(None, description="数据库配置名")
    main_table: Optional[str] = Field(None, description="主表名")
    main_table_schema: Optional[str] = Field(None, description="主表Schema")
    main_table_database: Optional[str] = Field(None, description="主表数据库")
    form_config: Optional[Dict[str, Any]] = Field(None, description="表单设计配置")
    list_config: Optional[Dict[str, Any]] = Field(None, description="列表设计配置")
    views_config: Optional[Dict[str, Any]] = Field(None, description="视图设计配置")
    sub_tables: Optional[List[FormSubTableSchema]] = Field(None, description="子表配置")


class FormSubTableOut(BaseModel):
    """子表关联输出"""
    id: str
    table_name: str
    table_schema: str = ""
    table_database: str = ""
    alias: str = ""
    foreign_key: str
    related_field: str = "id"
    relation_type: str = "one-to-many"
    sort: int = 0
    pk_field: str = "id"
    pk_strategy: str = "auto_uuid"

    model_config = ConfigDict(from_attributes=True)


class FormMetaOut(BaseModel):
    """表单详情输出"""
    id: str
    name: str
    code: str
    form_type: str
    description: str = ""
    status: str
    version: int
    db_config: str
    main_table: str
    main_table_schema: str = ""
    main_table_database: str = ""
    main_table_object_type: str = Field(
        "table", description="主表对象类型：table 基表 / view 视图（只读）"
    )
    show_in_mobile: bool = False
    globally_visible: bool = False
    icon: str = ""
    icon_bg_color: str = ""
    form_config: Dict[str, Any] = {}
    list_config: Dict[str, Any] = {}
    views_config: Dict[str, Any] = {}
    sort: int = 0
    sys_create_datetime: Optional[str] = None
    sys_update_datetime: Optional[str] = None
    sub_tables: List[FormSubTableOut] = []
    pk_field: str = "id"
    pk_strategy: str = "auto_uuid"

    model_config = ConfigDict(from_attributes=True)


class FormPublishedViewOut(BaseModel):
    """已发布视图（用于列表页二级菜单：访问表单/设为首页）"""
    view_id: str
    name: str
    view_type: str = "list"
    menu_path: str
    access_mode: Optional[str] = Field(None, description="form 视图访问模式 login/public")
    share_token: Optional[str] = Field(None, description="公开分享 Token")
    share_expire_mode: Optional[str] = Field(None, description="分享有效期模式 never/fixed")
    share_expires_at: Optional[str] = Field(None, description="分享截止时间 ISO8601")
    share_expired: bool = Field(False, description="分享链接是否已过期")


class FormMetaListOut(BaseModel):
    """表单列表输出"""
    id: str
    application_id: Optional[str] = None
    application_name: str = "主应用"
    application_code: str = ""
    name: str
    code: str
    form_type: str
    description: str = ""
    status: str
    version: int
    main_table: str
    show_in_mobile: bool = False
    globally_visible: bool = False
    icon: str = ""
    icon_bg_color: str = ""
    sort: int = 0
    sys_create_datetime: Optional[str] = None
    sys_update_datetime: Optional[str] = None
    published_views: List[FormPublishedViewOut] = []
    public_share_views: List[FormPublishedViewOut] = Field(
        default_factory=list,
        description="公开分享视图（与菜单发布解耦）",
    )

    model_config = ConfigDict(from_attributes=True)


# ============ 导入导出 Schema ============

class TableDDLSchema(BaseModel):
    """表 DDL 信息"""
    main_table: str = Field("", description="主表 DDL")
    sub_tables: Dict[str, str] = Field(default_factory=dict, description="子表 DDL，key 为表名")


class FormExportOut(BaseModel):
    """表单配置导出"""
    name: str
    code: str
    form_type: str
    description: str = ""
    globally_visible: bool = False
    show_in_mobile: bool = False
    export_version: int = Field(2, description="导出协议版本")
    export_db_type: str = Field("", description="导出时源连接数据库类型")
    table_schema_ready: bool = Field(False, description="tableConfigs 是否可用于自动建表")
    table_ddl_available: bool = Field(True, description="参考 DDL 是否成功获取")
    db_config: str
    main_table: str
    main_table_schema: str = ""
    main_table_database: str = ""
    form_config: Dict[str, Any] = {}
    list_config: Dict[str, Any] = {}
    views_config: Dict[str, Any] = {}
    sub_tables: List[FormSubTableSchema] = []
    table_ddl: Optional[TableDDLSchema] = Field(None, description="参考 DDL，不参与自动建表")


class TableRenameMapping(BaseModel):
    """表重命名映射"""
    original_name: str = Field(..., description="原始表名")
    new_name: str = Field(..., description="新表名")
    new_schema: Optional[str] = Field(None, description="新Schema")


class FormImportIn(BaseModel):
    """表单配置导入"""
    application_id: Optional[str] = Field(None, description="所属应用ID")
    name: str = Field(..., description="表单名称")
    code: str = Field(..., description="表单编码")
    form_type: str = Field("normal", description="表单类型")
    description: str = Field("", description="描述")
    db_config: str = Field(..., description="数据库配置名")
    main_table: str = Field(..., description="主表名")
    main_table_schema: str = Field("", description="主表Schema")
    main_table_database: str = Field("", description="主表数据库")
    form_config: Dict[str, Any] = Field(default_factory=dict, description="表单设计配置")
    list_config: Dict[str, Any] = Field(default_factory=dict, description="列表设计配置")
    views_config: Dict[str, Any] = Field(default_factory=dict, description="视图设计配置")
    show_in_mobile: bool = Field(False, description="是否在移动端显示")
    globally_visible: bool = Field(False, description="是否全局可见（供其他应用引用）")
    sub_tables: List[FormSubTableSchema] = Field(default_factory=list, description="子表配置")
    table_ddl: Optional[TableDDLSchema] = Field(None, description="参考 DDL，不参与自动建表")
    export_db_type: str = Field("", description="导出时源连接数据库类型")
    export_version: int = Field(1, description="导出协议版本")
    auto_create_tables: bool = Field(False, description="是否自动创建不存在的表")
    create_schema_if_not_exists: bool = Field(
        False, description="目标 Schema 不存在时是否自动创建（PostgreSQL/SQL Server）"
    )
    table_rename_mappings: List[TableRenameMapping] = Field(default_factory=list, description="表重命名映射列表")


class TableCheckResult(BaseModel):
    """单表检查结果"""
    table_name: str = Field(..., description="表名")
    schema_name: str = Field("", description="Schema名")
    exists: bool = Field(..., description="表是否存在")
    object_type: str = Field("table", description="对象类型：table 基表 / view 视图 / missing")
    has_table_schema: bool = Field(False, description="tableConfigs 是否包含该表完整字段定义")
    has_ddl: bool = Field(False, description="兼容字段，同 has_table_schema")


class FormImportCheckIn(BaseModel):
    """导入预检查请求"""
    code: str = Field(..., description="表单编码")
    db_config: str = Field("default", description="数据库配置名")
    main_table: str = Field(..., description="主表名")
    main_table_schema: str = Field("", description="主表 Schema")
    main_table_database: str = Field("", description="主表数据库")
    sub_tables: List[FormSubTableSchema] = Field(default_factory=list, description="子表配置")
    form_config: Dict[str, Any] = Field(default_factory=dict, description="表单设计配置")
    export_db_type: str = Field("", description="导出时源连接数据库类型")
    export_version: int = Field(1, description="导出协议版本")
    table_ddl: Optional[TableDDLSchema] = Field(None, description="参考 DDL")


class FormImportCheckOut(BaseModel):
    """导入预检查结果"""
    code_exists: bool = Field(..., description="表单编码是否已存在")
    main_table_check: TableCheckResult = Field(..., description="主表检查结果")
    sub_table_checks: List[TableCheckResult] = Field(default_factory=list, description="子表检查结果")
    can_import: bool = Field(..., description="是否允许导入（表已存在或可自动建表且编码不冲突）")
    available_schemas: List[str] = Field(default_factory=list, description="可用的Schema列表")
    target_db_type: str = Field("", description="目标连接数据库类型")
    export_db_type: str = Field("", description="导出时源连接数据库类型")
    table_schema_ready: bool = Field(False, description="tableConfigs 是否完整")
    auto_create_eligible: bool = Field(False, description="是否满足自动建表条件")
    cross_dialect: bool = Field(False, description="导出库类型与目标库类型是否不同")
    database_warnings: List[str] = Field(default_factory=list, description="库名/连接绑定警告")


class FormValidateTablesIn(BaseModel):
    """表单物理表校验请求"""
    db_config: str = Field("default", description="数据库连接 code")
    main_table: str = Field("", description="主表名")
    main_table_schema: str = Field("", description="主表 Schema")
    main_table_database: str = Field("", description="主表数据库")
    sub_tables: List[FormSubTableSchema] = Field(default_factory=list, description="子表配置")
    form_config: Dict[str, Any] = Field(
        default_factory=dict,
        description="表单设计配置（含 tableConfigs，用于主键校验）",
    )


class FormValidateTablesOut(BaseModel):
    """表单物理表校验结果"""
    valid: bool = Field(..., description="是否全部通过")
    connection_ok: bool = Field(True, description="连接是否可用")
    connection_message: str = Field("", description="连接错误信息")
    db_config: str = Field("default", description="数据库连接 code")
    main_table_exists: bool = Field(False, description="主表是否存在")
    main_table_object_type: str = Field(
        "missing", description="主表对象类型：table 基表 / view 视图 / missing 不存在"
    )
    sub_table_checks: List[TableCheckResult] = Field(default_factory=list, description="子表检查")
    database_warnings: List[str] = Field(
        default_factory=list,
        description="库名/连接配置风险提示（含主键配置问题文案）",
    )
    pk_errors: List[str] = Field(
        default_factory=list,
        description="主键配置错误（单列主键校验失败时非空，且 valid=false）",
    )


# ============ 发布配置 Schema ============

# ============ AI 辅助设计 Schema ============

class FormAIGenerateSchemaIn(BaseModel):
    """AI 生成表结构请求"""
    model_config = ConfigDict(protected_namespaces=())

    user_description: str = Field("", description="自然语言业务需求描述（当前轮次）")
    db_connection: str = Field("default", description="数据库连接 code")
    database: str = Field("", description="数据库名")
    schema_name: str = Field("", description="Schema 名")
    model_id: str = Field(..., description="LLM 模型 ID")
    form_type: str = Field("normal", description="表单类型")
    conversation_history: List[Dict[str, str]] = Field(
        default_factory=list,
        description="历史对话 [{role: user|assistant, content: str}]",
    )
    current_schema: Optional[Dict[str, Any]] = Field(
        None,
        description="当前表结构快照（main_table + sub_tables），用于多轮修改",
    )
    attachments: Optional[List[AttachmentInput]] = Field(
        None,
        description="当前轮次附件（图片/文件）",
    )
    enable_thinking: bool = Field(
        True,
        description="是否启用思考模式（关闭可加快响应，不返回推理过程）",
    )


class FormAIGenerateSchemaOut(BaseModel):
    """AI 生成表结构响应"""
    thought: str = Field("", description="AI 分析思路")
    table_configs: List[Dict[str, Any]] = Field(default_factory=list, description="表配置列表")
    form_type: str = Field("normal", description="表单类型")
    schema_snapshot: Optional[Dict[str, Any]] = Field(
        None,
        description="canonical 表结构快照，供多轮对话继续修改",
    )


class FormAICreateTablesIn(BaseModel):
    """AI 建表请求"""
    table_configs: List[Dict[str, Any]] = Field(..., description="表配置列表")
    db_connection: str = Field("", description="数据库连接 code")
    database: str = Field("", description="数据库名")
    schema_name: str = Field("", description="Schema 名")
    if_exists: str = Field("error", description="表已存在时处理: skip/error/replace")
    create_schema_if_not_exists: bool = Field(True, description="自动创建 Schema")


class FormAICreateTablesOut(BaseModel):
    """AI 建表响应"""
    success: bool = Field(True, description="是否成功")
    created_tables: List[str] = Field(default_factory=list, description="已创建表")
    skipped_tables: List[str] = Field(default_factory=list, description="跳过的表")
    errors: List[str] = Field(default_factory=list, description="错误信息")
    sql_statements: List[str] = Field(default_factory=list, description="执行的 SQL")
    all_tables_ready: bool = Field(False, description="所有表是否就绪")


class FormAIGenerateFormUIIn(BaseModel):
    """AI 生成表单 UI 请求"""
    table_configs: List[Dict[str, Any]] = Field(..., description="表配置列表")
    form_name: str = Field("", description="表单名称")
    form_code: str = Field("", description="表单编码")


class FormAIGenerateFormUIOut(BaseModel):
    """AI 生成表单 UI 响应"""
    form_ui_design: Dict[str, Any] = Field(default_factory=dict, description="表单 UI 配置")
    items: List[Dict[str, Any]] = Field(default_factory=list, description="表单项列表")
    field_count: int = Field(0, description="字段数量")
    group_count: int = Field(0, description="分组数量")


class FormAIGenerateFormUIChatIn(BaseModel):
    """AI 对话生成/修改表单 UI"""
    model_config = ConfigDict(protected_namespaces=())

    user_description: str = Field("", description="当前轮次用户描述")
    model_id: str = Field(..., description="LLM 模型 ID")
    table_configs: List[Dict[str, Any]] = Field(..., description="表配置列表")
    form_name: str = Field("", description="表单名称")
    form_code: str = Field("", description="表单编码")
    conversation_history: List[Dict[str, str]] = Field(
        default_factory=list,
        description="历史对话",
    )
    current_form_ui: Optional[Dict[str, Any]] = Field(
        None,
        description="当前表单 UI 快照 { layout, items }",
    )
    initial: bool = Field(False, description="是否初始化生成（无对话历史时使用规则引擎）")
    enable_thinking: bool = Field(
        True,
        description="是否启用思考模式（关闭可加快响应，不返回推理过程）",
    )


class FormAIGenerateFormUIChatOut(BaseModel):
    """AI 对话生成表单 UI 响应"""
    thought: str = Field("", description="AI 分析思路")
    layout: Dict[str, Any] = Field(default_factory=dict, description="布局配置")
    items: List[Dict[str, Any]] = Field(default_factory=list, description="表单项列表")
    form_ui_design: Dict[str, Any] = Field(default_factory=dict, description="完整 UI 配置")


class FormAIGenerateCustomBlockScriptIn(BaseModel):
    """AI 对话生成/修改自定义区块脚本"""
    model_config = ConfigDict(protected_namespaces=())

    user_description: str = Field("", description="当前轮次用户描述")
    model_id: str = Field(..., description="LLM 模型 ID")
    conversation_history: List[Dict[str, str]] = Field(
        default_factory=list,
        description="历史对话",
    )
    current_script: str = Field("", description="当前完整脚本文档")
    form_fields: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="表单画布字段列表",
    )
    table_configs: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="数据源主表与从表完整配置",
    )
    form_name: str = Field("", description="表单名称")
    form_code: str = Field("", description="表单编码")
    block_label: str = Field("", description="自定义区块标签")
    enable_thinking: bool = Field(
        True,
        description="是否启用思考模式",
    )


class FormAIGenerateCustomBlockScriptOut(BaseModel):
    """AI 对话生成自定义区块脚本响应"""
    intent: str = Field("code", description="意图: code / chat")
    thought: str = Field("", description="AI 分析思路")
    reasoning: str = Field("", description="推理过程")
    script_document: str = Field("", description="完整脚本文档")
    edit_mode: Optional[str] = Field(None, description="replace / write")
    replacements: List[Dict[str, str]] = Field(
        default_factory=list,
        description="局部替换列表",
    )


class FormAIFormScriptContextIn(BaseModel):
    """表单脚本 AI 场景上下文"""
    current_field: str = Field("", description="当前字段名")
    lifecycle_event: str = Field("", description="生命周期事件")
    script_field: str = Field("script", description="script / callbackScript")
    button_script_mode: str = Field("action", description="action / callback")
    button_event: str = Field("", description="按钮事件")
    form_name: str = Field("", description="表单名称")
    form_code: str = Field("", description="表单编码")
    block_label: str = Field("", description="自定义区块标签")
    button_label: str = Field("", description="按钮标签")
    page_widgets: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="自定义页面已配置组件（id/type/title）",
    )


class FormAIGenerateFormScriptIn(BaseModel):
    """AI 对话生成/修改表单脚本（统一接口）"""
    model_config = ConfigDict(protected_namespaces=())

    script_scenario: str = Field(
        ...,
        description="field_custom | button_action | form_lifecycle | list_button_hook | custom_block",
    )
    user_description: str = Field("", description="当前轮次用户描述")
    model_id: str = Field(..., description="LLM 模型 ID")
    conversation_history: List[Dict[str, str]] = Field(
        default_factory=list,
        description="历史对话",
    )
    current_script: str = Field("", description="当前脚本内容")
    form_fields: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="表单字段列表",
    )
    table_configs: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="数据源主表与从表完整配置（custom_block）",
    )
    context: FormAIFormScriptContextIn = Field(
        default_factory=FormAIFormScriptContextIn,
        description="场景上下文",
    )
    enable_thinking: bool = Field(
        True,
        description="是否启用思考模式",
    )


class FormAIGenerateFormScriptOut(BaseModel):
    """AI 对话生成表单脚本响应"""
    intent: str = Field("code", description="意图: code / chat")
    thought: str = Field("", description="AI 分析思路")
    reasoning: str = Field("", description="推理过程")
    script_code: str = Field("", description="纯 JS 脚本（非 custom_block）")
    script_document: str = Field("", description="完整脚本文档（custom_block）")
    edit_mode: Optional[str] = Field(None, description="replace / write")
    replacements: List[Dict[str, str]] = Field(
        default_factory=list,
        description="局部替换列表",
    )


class ViewMenuPublishIn(BaseModel):
    """单个 View 菜单发布配置"""
    view_id: str = Field(..., description="视图 ID")
    enabled: bool = Field(True, description="是否发布为菜单")
    menu_name: str = Field(..., description="菜单名称")
    menu_parent_id: Optional[str] = Field(None, description="上级菜单ID")
    menu_icon: str = Field("lucide:file-text", description="菜单图标")
    menu_order: int = Field(0, description="菜单排序")


class FormPublishIn(BaseModel):
    """发布表单请求（含菜单配置）"""
    # 兼容旧版单菜单发布
    menu_name: Optional[str] = Field(None, description="菜单名称（单菜单模式）")
    menu_parent_id: Optional[str] = Field(None, description="上级菜单ID")
    menu_icon: str = Field("lucide:file-text", description="菜单图标")
    menu_order: int = Field(0, description="菜单排序")

    # 多 View 菜单发布
    view_menus: Optional[List[ViewMenuPublishIn]] = Field(None, description="按 View 发布菜单")

    # 功能开关
    allow_add: bool = Field(True, description="允许新增")
    allow_edit: bool = Field(True, description="允许编辑")
    allow_delete: bool = Field(True, description="允许删除")
    allow_export: bool = Field(True, description="允许导出")
    allow_import: bool = Field(False, description="允许导入")


class FormPublishViewsIn(BaseModel):
    """按 View 增量发布（表单已发布时可继续发布新视图）"""
    view_menus: List[ViewMenuPublishIn] = Field(..., description="要发布的 View 菜单")
    allow_add: bool = Field(True, description="允许新增")
    allow_edit: bool = Field(True, description="允许编辑")
    allow_delete: bool = Field(True, description="允许删除")
    allow_export: bool = Field(True, description="允许导出")
    allow_import: bool = Field(False, description="允许导入")


class FormUnpublishViewsIn(BaseModel):
    """取消指定 View 的发布"""
    view_ids: List[str] = Field(..., description="要取消发布的视图 ID 列表")
