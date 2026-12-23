import { requestClient } from '#/api/request';
import { streamRequestClient } from '#/api/stream-request';
import type { StreamEventHandler } from '#/api/stream-request';
import { resolveFormListApplicationIdParam } from '#/utils/form-list-application-id';

/**
 * 表单管理 API
 * 表单元数据的 CRUD、发布、复制、导入导出
 */

// ============ 类型定义 ============

/** 子表配置 */
export interface FormSubTable {
  id?: string;
  table_name: string;
  table_schema?: string;
  table_database?: string;
  alias?: string;
  foreign_key: string;
  related_field?: string;
  relation_type?: string;
  sort?: number;
  pk_field?: string;
  pk_strategy?: 'auto_uuid' | 'db_default' | 'form_field';
}

/** 表单类型 */
export type FormType = 'normal' | 'workflow';

/** 表单元数据 */
export interface FormMeta {
  id: string;
  application_id?: string;
  name: string;
  code: string;
  form_type: FormType;
  description: string;
  status: string;
  version: number;
  db_config: string;
  main_table: string;
  main_table_schema: string;
  main_table_database: string;
  form_config: Record<string, any>;
  list_config: Record<string, any>;
  views_config?: Record<string, any>;
  sort: number;
  show_in_mobile: boolean;
  globally_visible?: boolean;
  icon: string;
  icon_bg_color: string;
  sys_create_datetime: string;
  sys_update_datetime: string;
  sub_tables?: FormSubTable[];
  /** 主表主键字段名（派生，默认 id） */
  pk_field?: string;
  /** 主表主键生成策略 */
  pk_strategy?: 'auto_uuid' | 'db_default' | 'form_field';
}

/** 已发布视图（列表页二级菜单：访问表单/设为首页） */
export interface FormPublishedView {
  view_id: string;
  name: string;
  view_type: string;
  menu_path: string;
  /** form 视图访问模式 */
  access_mode?: 'login' | 'public' | string;
  /** 公开分享 Token */
  share_token?: string;
  /** 分享有效期模式 never/fixed */
  share_expire_mode?: 'fixed' | 'never' | string;
  /** 分享截止时间 ISO8601 */
  share_expires_at?: string;
  /** 分享链接是否已过期 */
  share_expired?: boolean;
}

/** 表单列表项 */
export interface FormMetaListItem {
  id: string;
  application_id?: string;
  application_name: string;
  application_code?: string;
  name: string;
  code: string;
  form_type: FormType;
  description: string;
  status: string;
  version: number;
  main_table: string;
  sort: number;
  show_in_mobile?: boolean;
  globally_visible?: boolean;
  icon?: string;
  icon_bg_color?: string;
  sys_create_datetime: string;
  sys_update_datetime: string;
  published_views?: FormPublishedView[];
  /** 公开分享视图（与菜单发布解耦，表单已发布且 accessMode=public） */
  public_share_views?: FormPublishedView[];
}

/** 创建表单请求 */
export interface FormMetaCreateInput {
  application_id?: string;
  name: string;
  code: string;
  form_type?: FormType;
  description?: string;
  sort?: number;
  show_in_mobile?: boolean;
  globally_visible?: boolean;
  icon?: string;
  icon_bg_color?: string;
  db_config: string;
  main_table: string;
  main_table_schema?: string;
  main_table_database?: string;
  form_config?: Record<string, any>;
  list_config?: Record<string, any>;
  views_config?: Record<string, any>;
  sub_tables?: FormSubTable[];
}

/** 更新表单请求 */
export interface FormMetaUpdateInput {
  name?: string;
  form_type?: FormType;
  description?: string;
  sort?: number;
  show_in_mobile?: boolean;
  globally_visible?: boolean;
  icon?: string;
  icon_bg_color?: string;
  db_config?: string;
  main_table?: string;
  main_table_schema?: string;
  main_table_database?: string;
  form_config?: Record<string, any>;
  list_config?: Record<string, any>;
  views_config?: Record<string, any>;
  sub_tables?: FormSubTable[];
}

/** 表 DDL 信息 */
export interface TableDDL {
  main_table: string;
  sub_tables: Record<string, string>;
}

/** 表重命名映射 */
export interface TableRenameMapping {
  original_name: string;
  new_name: string;
  new_schema?: string;
}

/** 导入表单请求 */
export interface FormImportInput {
  application_id?: string;
  name: string;
  code: string;
  form_type?: FormType;
  description?: string;
  db_config: string;
  main_table: string;
  main_table_schema?: string;
  main_table_database?: string;
  form_config?: Record<string, any>;
  list_config?: Record<string, any>;
  show_in_mobile?: boolean;
  globally_visible?: boolean;
  sub_tables?: FormSubTable[];
  table_ddl?: TableDDL;
  auto_create_tables?: boolean;
  /** 目标 Schema 不存在时自动创建（PostgreSQL / SQL Server） */
  create_schema_if_not_exists?: boolean;
  table_rename_mappings?: TableRenameMapping[];
  /** 导出时源库类型（仅供参考，自动建表按目标库类型生成 DDL） */
  export_db_type?: string;
  /** 导出协议版本 */
  export_version?: number;
  /** tableConfigs 是否完整（导出时写入） */
  table_schema_ready?: boolean;
}

/** 导入预检查请求 */
export interface FormImportCheckInput {
  code: string;
  db_config: string;
  main_table: string;
  main_table_schema?: string;
  main_table_database?: string;
  sub_tables?: FormSubTable[];
  form_config?: Record<string, any>;
  export_db_type?: string;
  export_version?: number;
  table_ddl?: TableDDL;
}

/** 单表检查结果 */
export interface TableCheckResult {
  table_name: string;
  schema_name: string;
  exists: boolean;
  has_table_schema: boolean;
  /** @deprecated 兼容旧后端，同 has_table_schema */
  has_ddl?: boolean;
}

/** 导入预检查结果 */
export interface FormImportCheckResult {
  code_exists: boolean;
  main_table_check: TableCheckResult;
  sub_table_checks: TableCheckResult[];
  can_import: boolean;
  available_schemas: string[];
  /** 目标连接数据库类型 */
  target_db_type?: string;
  export_db_type?: string;
  table_schema_ready?: boolean;
  auto_create_eligible?: boolean;
  cross_dialect?: boolean;
  database_warnings?: string[];
}

/** 列表查询参数 */
export interface FormListParams {
  page?: number;
  pageSize?: number;
  applicationId?: string;
  name?: string;
  code?: string;
  form_type?: FormType;
  status?: string;
  /** 是否包含其他应用全局可见的表单（选择器场景） */
  includeGloballyVisible?: boolean;
}

/** 单个 View 菜单发布配置 */
export interface ViewMenuPublishInput {
  view_id: string;
  enabled: boolean;
  menu_name: string;
  menu_parent_id?: string;
  menu_icon?: string;
  menu_order?: number;
}

/** 发布配置 */
export interface FormPublishInput {
  /** 菜单名称（单菜单兼容） */
  menu_name?: string;
  /** 上级菜单ID */
  menu_parent_id?: string;
  /** 菜单图标 */
  menu_icon?: string;
  /** 菜单排序 */
  menu_order?: number;
  /** 多 View 菜单发布 */
  view_menus?: ViewMenuPublishInput[];
}

/** 按 View 增量发布 */
export interface FormPublishViewsInput {
  view_menus: ViewMenuPublishInput[];
}

/** 按 View 取消发布 */
export interface FormUnpublishViewsInput {
  view_ids: string[];
}

/** 分页响应 */
interface FormPaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
}

// ============ 表单元数据 API ============

/**
 * 获取表单列表（分页）
 */
export async function getFormListApi(params?: FormListParams) {
  const applicationId = resolveFormListApplicationIdParam(params?.applicationId);
  return requestClient.get<FormPaginatedResponse<FormMetaListItem>>(
    '/api/online_dev/form/list',
    { params: { ...params, applicationId } },
  );
}

/**
 * 获取分类列表
 */
export async function getFormCategoriesApi() {
  return requestClient.get<string[]>('/api/online_dev/form/categories');
}

/**
 * 获取表单详情
 */
export async function getFormDetailApi(formId: string) {
  return requestClient.get<FormMeta>(`/api/online_dev/form/${formId}`);
}

/**
 * 根据编码获取表单
 */
export async function getFormByCodeApi(code: string) {
  return requestClient.get<FormMeta>(`/api/online_dev/form/code/${code}`);
}

/**
 * 创建表单
 */
export async function createFormApi(data: FormMetaCreateInput) {
  return requestClient.post<FormMeta>('/api/online_dev/form', data);
}

/**
 * 更新表单
 */
export async function updateFormApi(formId: string, data: FormMetaUpdateInput) {
  return requestClient.put<FormMeta>(`/api/online_dev/form/${formId}`, data);
}

/** 表单物理表校验 */
export interface FormValidateTablesInput {
  db_config: string;
  main_table: string;
  main_table_schema?: string;
  main_table_database?: string;
  sub_tables?: FormSubTable[];
  form_config?: Record<string, any>;
}

export interface FormValidateTablesResult {
  valid: boolean;
  connection_ok: boolean;
  connection_message: string;
  db_config: string;
  main_table_exists: boolean;
  sub_table_checks: Array<{
    table_name: string;
    schema_name: string;
    exists: boolean;
    has_ddl?: boolean;
  }>;
  database_warnings?: string[];
  pk_errors?: string[];
}

export async function validateFormTablesApi(data: FormValidateTablesInput) {
  return requestClient.post<FormValidateTablesResult>(
    '/api/online_dev/form/validate-tables',
    data,
  );
}

/**
 * 删除表单
 */
export async function deleteFormApi(formId: string) {
  return requestClient.delete<FormMeta>(`/api/online_dev/form/${formId}`);
}

/**
 * 批量删除表单
 */
export async function batchDeleteFormApi(ids: string[]) {
  return requestClient.delete<{ count: number }>(
    '/api/online_dev/form/batch/delete',
    {
      params: { ids },
    },
  );
}

/**
 * 发布表单
 */
export async function publishFormApi(formId: string, data: FormPublishInput) {
  return requestClient.post<FormMeta>(
    `/api/online_dev/form/${formId}/publish`,
    data,
  );
}

/**
 * 按 View 发布（表单已发布时可继续发布新视图）
 */
export async function publishFormViewsApi(
  formId: string,
  data: FormPublishViewsInput,
) {
  return requestClient.post<FormMeta>(
    `/api/online_dev/form/${formId}/publish-views`,
    data,
  );
}

/**
 * 取消发布表单
 */
export async function unpublishFormApi(formId: string) {
  return requestClient.post<FormMeta>(
    `/api/online_dev/form/${formId}/unpublish`,
  );
}

/**
 * 按 View 取消发布
 */
export async function unpublishFormViewsApi(
  formId: string,
  data: FormUnpublishViewsInput,
) {
  return requestClient.post<FormMeta>(
    `/api/online_dev/form/${formId}/unpublish-views`,
    data,
  );
}

/**
 * 复制表单
 */
export async function copyFormApi(
  formId: string,
  newCode: string,
  newName?: string,
) {
  return requestClient.post<FormMeta>(
    `/api/online_dev/form/${formId}/copy`,
    null,
    {
      params: { new_code: newCode, new_name: newName },
    },
  );
}

/**
 * 导出表单配置（返回 JSON 文件）
 */
export async function exportFormConfigApi(formId: string) {
  return requestClient.get<Blob>(`/api/online_dev/form/${formId}/export`, {
    responseType: 'blob',
  });
}

/**
 * 批量导出表单配置
 */
export async function batchExportFormConfigApi(ids: string[]) {
  return requestClient.post<Blob>('/api/online_dev/form/batch/export', ids, {
    responseType: 'blob',
  });
}

/**
 * 导入预检查
 */
export async function checkImportFormApi(data: FormImportCheckInput) {
  return requestClient.post<FormImportCheckResult>(
    '/api/online_dev/form/import/check',
    data,
  );
}

/**
 * 导入表单配置
 */
export async function importFormConfigApi(data: FormImportInput) {
  return requestClient.post<FormMeta>('/api/online_dev/form/import', data);
}

/** 已发布表单简单信息 */
export interface PublishedFormSimple {
  code: string;
  name: string;
  mainTable: string;
  application_id?: string;
  application_name?: string;
  fields: Array<{
    field: string;
    label: string;
    type: string;
  }>;
}

/**
 * 获取已发布表单简单列表（用于下拉选择）
 */
export async function getPublishedFormsSimpleApi(applicationId?: string) {
  const resolvedApplicationId =
    resolveFormListApplicationIdParam(applicationId);
  return requestClient.get<PublishedFormSimple[]>(
    '/api/online_dev/form/published/simple',
    { params: { applicationId: resolvedApplicationId } },
  );
}

// ============ AI 辅助设计 API ============

/** AI 表字段 */
export interface AIFormTableField {
  name: string;
  type: string;
  comment: string;
  nullable: boolean;
  isPrimaryKey: boolean;
  maxLength?: number;
  precision?: number;
  scale?: number;
  uniqueCheck?: boolean;
  defaultValue?: string;
}

/** AI 表配置 */
export interface AIFormTableConfig {
  id: string;
  type: 'main' | 'sub';
  tableName: string;
  alias: string;
  foreignKey?: string;
  relatedField?: string;
  relationType?: 'one-to-many' | 'one-to-one';
  fields: AIFormTableField[];
  meta?: {
    database?: string;
    dbName?: string;
    dbType?: string;
    schema?: string;
  };
}

export interface AIChatAttachment {
  file_id: string;
  type: 'audio' | 'file' | 'image' | 'video';
}

export interface AIChatMessage {
  role: 'user' | 'assistant';
  content: string;
  thought?: string;
}

export interface AISchemaSnapshot {
  main_table: {
    table_name: string;
    alias: string;
    fields: AIFormTableField[];
  };
  sub_tables: Array<{
    table_name: string;
    alias: string;
    foreign_key?: string;
    relation_type?: string;
    fields: AIFormTableField[];
  }>;
}

export interface FormAIGenerateSchemaInput {
  user_description: string;
  db_connection?: string;
  database?: string;
  schema_name?: string;
  model_id: string;
  form_type?: 'normal' | 'workflow';
  conversation_history?: AIChatMessage[];
  current_schema?: AISchemaSnapshot | null;
  attachments?: AIChatAttachment[];
  enable_thinking?: boolean;
}

export interface FormAIGenerateSchemaResult {
  intent?: 'chat' | 'design';
  thought: string;
  reasoning?: string;
  table_configs: AIFormTableConfig[];
  form_type: string;
  schema_snapshot?: AISchemaSnapshot | null;
}

export interface FormAISchemaStreamEvent {
  type: 'complete' | 'error' | 'thought';
  intent?: 'chat' | 'design';
  content?: string;
  message?: string;
  thought?: string;
  reasoning?: string;
  table_configs?: AIFormTableConfig[];
  form_type?: string;
  schema_snapshot?: AISchemaSnapshot | null;
}

export interface FormAICreateTablesInput {
  table_configs: AIFormTableConfig[];
  db_connection?: string;
  database?: string;
  schema_name?: string;
  if_exists?: 'skip' | 'error' | 'replace';
  create_schema_if_not_exists?: boolean;
}

export interface FormAICreateTablesResult {
  success: boolean;
  created_tables: string[];
  skipped_tables: string[];
  errors: string[];
  sql_statements: string[];
  all_tables_ready: boolean;
}

export interface FormAIGenerateFormUIInput {
  table_configs: AIFormTableConfig[];
  form_name?: string;
  form_code?: string;
}

export interface FormAIGenerateFormUIResult {
  form_ui_design: Record<string, any>;
  items: Record<string, any>[];
  field_count: number;
  group_count: number;
}

export interface AIFormUISnapshot {
  layout?: Record<string, any>;
  items: Record<string, any>[];
}

export interface FormAIGenerateFormUIChatInput {
  user_description: string;
  model_id: string;
  table_configs: AIFormTableConfig[];
  form_name?: string;
  form_code?: string;
  conversation_history?: AIChatMessage[];
  current_form_ui?: AIFormUISnapshot | null;
  initial?: boolean;
  enable_thinking?: boolean;
}

export interface FormAIGenerateFormUIChatResult {
  intent?: 'chat' | 'design';
  thought: string;
  reasoning?: string;
  layout: Record<string, any>;
  items: Record<string, any>[];
  form_ui_design: Record<string, any>;
}

export interface FormAIFormUIChatStreamEvent {
  type: 'complete' | 'error' | 'thought';
  intent?: 'chat' | 'design';
  content?: string;
  message?: string;
  thought?: string;
  reasoning?: string;
  layout?: Record<string, any>;
  items?: Record<string, any>[];
  form_ui_design?: Record<string, any>;
}

/** AI 生成表结构 */
export async function aiGenerateSchemaApi(data: FormAIGenerateSchemaInput) {
  return requestClient.post<FormAIGenerateSchemaResult>(
    '/api/online_dev/form/ai/generate-schema',
    data,
  );
}

/** AI 生成表结构（流式，支持实时 thinking） */
export function aiGenerateSchemaStreamApi(
  data: FormAIGenerateSchemaInput,
  handlers: StreamEventHandler<FormAISchemaStreamEvent>,
) {
  return streamRequestClient<FormAISchemaStreamEvent>(
    '/api/online_dev/form/ai/generate-schema/stream',
    data,
    handlers,
  );
}

/** AI 建表 */
export async function aiCreateTablesApi(data: FormAICreateTablesInput) {
  return requestClient.post<FormAICreateTablesResult>(
    '/api/online_dev/form/ai/create-tables',
    data,
  );
}

/** AI 生成表单 UI */
export async function aiGenerateFormUIApi(data: FormAIGenerateFormUIInput) {
  return requestClient.post<FormAIGenerateFormUIResult>(
    '/api/online_dev/form/ai/generate-form-ui',
    data,
  );
}

/** AI 对话生成/修改表单 UI */
export async function aiGenerateFormUIChatApi(data: FormAIGenerateFormUIChatInput) {
  return requestClient.post<FormAIGenerateFormUIChatResult>(
    '/api/online_dev/form/ai/generate-form-ui-chat',
    data,
  );
}

/** AI 对话生成/修改表单 UI（流式，支持实时 thinking） */
export function aiGenerateFormUIChatStreamApi(
  data: FormAIGenerateFormUIChatInput,
  handlers: StreamEventHandler<FormAIFormUIChatStreamEvent>,
) {
  return streamRequestClient<FormAIFormUIChatStreamEvent>(
    '/api/online_dev/form/ai/generate-form-ui-chat/stream',
    data,
    handlers,
  );
}

export interface FormAIFormFieldInfo {
  field: string;
  label: string;
  type?: string;
  group?: string;
  insertCode?: string;
}

export interface FormAIGenerateCustomBlockScriptInput {
  user_description: string;
  model_id: string;
  conversation_history?: AIChatMessage[];
  current_script?: string;
  form_fields?: FormAIFormFieldInfo[];
  table_configs?: AIFormTableConfig[];
  form_name?: string;
  form_code?: string;
  block_label?: string;
  enable_thinking?: boolean;
}

export interface FormAIGenerateCustomBlockScriptResult {
  intent?: 'chat' | 'code';
  thought: string;
  reasoning?: string;
  script_document: string;
  edit_mode?: 'replace' | 'write' | null;
  replacements?: Array<{ old_string: string; new_string: string }>;
}

export interface FormAICustomBlockScriptStreamEvent {
  type: 'complete' | 'error' | 'thought';
  intent?: 'chat' | 'code';
  content?: string;
  message?: string;
  thought?: string;
  reasoning?: string;
  script_document?: string;
  edit_mode?: 'replace' | 'write' | null;
  replacements?: Array<{ old_string: string; new_string: string }>;
}

/** AI 对话生成/修改自定义区块脚本 */
export async function aiGenerateCustomBlockScriptApi(
  data: FormAIGenerateCustomBlockScriptInput,
) {
  return requestClient.post<FormAIGenerateCustomBlockScriptResult>(
    '/api/online_dev/form/ai/generate-custom-block-script',
    data,
  );
}

/** AI 对话生成/修改自定义区块脚本（流式） */
export function aiGenerateCustomBlockScriptStreamApi(
  data: FormAIGenerateCustomBlockScriptInput,
  handlers: StreamEventHandler<FormAICustomBlockScriptStreamEvent>,
) {
  return streamRequestClient<FormAICustomBlockScriptStreamEvent>(
    '/api/online_dev/form/ai/generate-custom-block-script/stream',
    data,
    handlers,
  );
}

export type FormScriptScenario =
  | 'field_custom'
  | 'button_action'
  | 'form_lifecycle'
  | 'list_button_hook'
  | 'custom_block'
  | 'custom_page';

export interface FormAIFormScriptContext {
  current_field?: string;
  lifecycle_event?: string;
  script_field?: 'callbackScript' | 'script';
  button_script_mode?: 'action' | 'callback';
  button_event?: string;
  form_name?: string;
  form_code?: string;
  block_label?: string;
  button_label?: string;
  page_widgets?: Array<{ id: string; type: string; title?: string }>;
}

export interface FormAIGenerateFormScriptInput {
  script_scenario: FormScriptScenario;
  user_description: string;
  model_id: string;
  conversation_history?: AIChatMessage[];
  current_script?: string;
  form_fields?: FormAIFormFieldInfo[];
  table_configs?: AIFormTableConfig[];
  context?: FormAIFormScriptContext;
  enable_thinking?: boolean;
}

export interface FormAIGenerateFormScriptResult {
  intent?: 'chat' | 'code';
  thought: string;
  reasoning?: string;
  script_code?: string;
  script_document?: string;
  edit_mode?: 'replace' | 'write' | null;
  replacements?: Array<{ old_string: string; new_string: string }>;
}

export interface FormAIFormScriptStreamEvent {
  type: 'complete' | 'content' | 'error' | 'thought';
  intent?: 'chat' | 'code';
  content?: string;
  message?: string;
  thought?: string;
  reasoning?: string;
  script_code?: string;
  script_document?: string;
  edit_mode?: 'replace' | 'write' | null;
  replacements?: Array<{ old_string: string; new_string: string }>;
}

/** AI 对话生成/修改表单脚本（统一接口） */
export async function aiGenerateFormScriptApi(
  data: FormAIGenerateFormScriptInput,
) {
  return requestClient.post<FormAIGenerateFormScriptResult>(
    '/api/online_dev/form/ai/generate-form-script',
    data,
  );
}

/** AI 对话生成/修改表单脚本（流式） */
export function aiGenerateFormScriptStreamApi(
  data: FormAIGenerateFormScriptInput,
  handlers: StreamEventHandler<FormAIFormScriptStreamEvent>,
) {
  return streamRequestClient<FormAIFormScriptStreamEvent>(
    '/api/online_dev/form/ai/generate-form-script/stream',
    data,
    handlers,
  );
}
