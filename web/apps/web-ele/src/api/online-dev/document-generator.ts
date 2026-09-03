/**
 * 文档生成 API
 */
import { requestClient } from '#/api/request';

// ==================== 类型定义 ====================

export interface PageMargin {
  top: number;
  right: number;
  bottom: number;
  left: number;
}

export interface SealPosition {
  seal_type: string;
  position_type: 'fixed' | 'relative';
  x: number;
  y: number;
  page: number;
  width: number;
  height: number;
  field_name?: string;
}

export interface CalculationField {
  name: string;
  label?: string;
  formula: string;
  format?: 'chinese' | 'money' | 'number' | 'percent';
  decimal_places?: number;
}

export interface AggregationField {
  name: string;
  label?: string;
  source: string;
  field: string;
  function: 'avg' | 'count' | 'max' | 'min' | 'sum';
  format?: 'chinese' | 'money' | 'number' | 'percent';
  decimal_places?: number;
}

export interface CalculationRules {
  fields: CalculationField[];
  aggregations: AggregationField[];
}

export interface DocumentTemplate {
  id: string;
  application_id?: string;
  name: string;
  code: string;
  category: string;
  description?: string;
  form_code?: string;
  workflow_code?: string;
  template_type: 'designer' | 'html';
  template_content?: string;
  template_css?: string;
  page_size: string;
  page_orientation: string;
  page_margin?: PageMargin;
  watermark_enabled: boolean;
  watermark_text?: string;
  watermark_type: string;
  watermark_image_id?: string;
  watermark_opacity: number;
  watermark_angle: number;
  seal_enabled: boolean;
  seal_positions?: SealPosition[];
  header_enabled: boolean;
  header_template?: string;
  footer_enabled: boolean;
  footer_template?: string;
  show_page_number: boolean;
  calculation_rules?: CalculationRules;
  status: string;
  is_builtin: boolean;
  version: number;
  sys_create_datetime?: string;
  sys_update_datetime?: string;
}

export interface DocumentTemplateListItem {
  id: string;
  name: string;
  code: string;
  category: string;
  description?: string;
  form_code?: string;
  workflow_code?: string;
  status: string;
  is_builtin: boolean;
  version: number;
  sys_create_datetime?: string;
}

export interface DocumentTemplateCreateInput {
  application_id?: string;
  name: string;
  code: string;
  category?: string;
  description?: string;
  form_code?: string;
  workflow_code?: string;
  template_type?: string;
  template_content?: string;
  template_css?: string;
  page_size?: string;
  page_orientation?: string;
  page_margin?: PageMargin;
  watermark_enabled?: boolean;
  watermark_text?: string;
  watermark_type?: string;
  watermark_image_id?: string;
  watermark_opacity?: number;
  watermark_angle?: number;
  seal_enabled?: boolean;
  seal_positions?: SealPosition[];
  header_enabled?: boolean;
  header_template?: string;
  footer_enabled?: boolean;
  footer_template?: string;
  show_page_number?: boolean;
  calculation_rules?: CalculationRules;
}

export interface DocumentTemplateUpdateInput {
  name?: string;
  category?: string;
  description?: string;
  form_code?: string;
  workflow_code?: string;
  template_type?: string;
  template_content?: string;
  template_css?: string;
  page_size?: string;
  page_orientation?: string;
  page_margin?: PageMargin;
  watermark_enabled?: boolean;
  watermark_text?: string;
  watermark_type?: string;
  watermark_image_id?: string;
  watermark_opacity?: number;
  watermark_angle?: number;
  seal_enabled?: boolean;
  seal_positions?: SealPosition[];
  header_enabled?: boolean;
  header_template?: string;
  footer_enabled?: boolean;
  footer_template?: string;
  show_page_number?: boolean;
  calculation_rules?: CalculationRules;
  status?: string;
}

export interface GeneratedDocument {
  id: string;
  template_id: string;
  template_code?: string;
  template_name?: string;
  form_code?: string;
  form_data_id?: string;
  workflow_code?: string;
  instance_id?: string;
  document_name: string;
  document_no?: string;
  file_id: string;
  file_size: number;
  page_count: number;
  generate_type: string;
  generator_id?: string;
  generator_name?: string;
  status: string;
  download_count: number;
  sealed: boolean;
  seal_info?: Record<string, any>;
  sys_create_datetime?: string;
}

export interface GenerateDocumentInput {
  template_id: string;
  form_data_id?: string;
  instance_id?: string;
  document_name?: string;
  seal_ids?: string[];
  signature_file_ids?: Record<string, string>;
}

export interface BatchGenerateDocumentInput {
  template_id: string;
  form_data_ids: string[];
}

export interface PreviewDocumentInput {
  template_id?: string;
  template_content?: string;
  calculation_rules?: CalculationRules;
  form_data_id?: string;
  instance_id?: string;
  test_data?: Record<string, any>;
}

export interface ElectronicSeal {
  id: string;
  name: string;
  seal_type: string;
  description?: string;
  seal_image_id: string;
  seal_image_url?: string;
  owner_type: string;
  owner_ids?: string[];
  scope: string;
  allowed_template_ids?: string[];
  width: number;
  height: number;
  status: string;
  sys_create_datetime?: string;
  sys_update_datetime?: string;
}

export interface ElectronicSealCreateInput {
  name: string;
  seal_type: string;
  description?: string;
  seal_image_id: string;
  owner_type?: string;
  owner_ids?: string[];
  scope?: string;
  allowed_template_ids?: string[];
  width?: number;
  height?: number;
}

export interface ElectronicSealUpdateInput {
  name?: string;
  description?: string;
  seal_image_id?: string;
  owner_type?: string;
  owner_ids?: string[];
  scope?: string;
  allowed_template_ids?: string[];
  width?: number;
  height?: number;
  status?: string;
}

export interface TemplateCategory {
  value: string;
  label: string;
  count: number;
}

// ==================== 模板管理 API ====================

/**
 * 获取模板列表
 */
export function getTemplateListApi(params: {
  applicationId?: string;
  category?: string;
  formCode?: string;
  isBuiltin?: boolean;
  keyword?: string;
  page?: number;
  pageSize?: number;
  status?: string;
  workflowCode?: string;
}) {
  return requestClient.get<{
    items: DocumentTemplateListItem[];
    total: number;
  }>('/api/online_dev/document-generator/templates', { params });
}

/**
 * 获取模板分类
 */
export function getTemplateCategoriesApi(applicationId?: string) {
  return requestClient.get<TemplateCategory[]>(
    '/api/online_dev/document-generator/templates/categories',
    { params: { applicationId } },
  );
}

/**
 * 获取内置模板
 */
export function getBuiltinTemplatesApi() {
  return requestClient.get<DocumentTemplateListItem[]>(
    '/api/online_dev/document-generator/templates/builtin',
  );
}

/**
 * 根据表单编码获取绑定的已发布单据模板
 */
export function getTemplatesByFormCodeApi(formCode: string) {
  return requestClient.get<DocumentTemplateListItem[]>(
    `/api/online_dev/document-generator/templates/by-form/${formCode}`,
  );
}

/**
 * 检查表单是否绑定了单据模板
 */
export function checkFormHasTemplatesApi(formCode: string) {
  return requestClient.get<{ hasTemplates: boolean }>(
    `/api/online_dev/document-generator/templates/check-form/${formCode}`,
  );
}

/**
 * 创建模板
 */
export function createTemplateApi(data: DocumentTemplateCreateInput) {
  return requestClient.post<DocumentTemplate>(
    '/api/online_dev/document-generator/templates',
    data,
  );
}

/**
 * 获取模板详情
 */
export function getTemplateDetailApi(templateId: string) {
  return requestClient.get<DocumentTemplate>(
    `/api/online_dev/document-generator/templates/${templateId}`,
  );
}

/**
 * 根据编码获取模板
 */
export function getTemplateByCodeApi(code: string) {
  return requestClient.get<DocumentTemplate>(
    `/api/online_dev/document-generator/templates/code/${code}`,
  );
}

/**
 * 更新模板
 */
export function updateTemplateApi(
  templateId: string,
  data: DocumentTemplateUpdateInput,
) {
  return requestClient.put<DocumentTemplate>(
    `/api/online_dev/document-generator/templates/${templateId}`,
    data,
  );
}

/**
 * 删除模板
 */
export function deleteTemplateApi(templateId: string) {
  return requestClient.delete(
    `/api/online_dev/document-generator/templates/${templateId}`,
  );
}

/**
 * 发布模板
 */
export function publishTemplateApi(templateId: string) {
  return requestClient.post<DocumentTemplate>(
    `/api/online_dev/document-generator/templates/${templateId}/publish`,
  );
}

/**
 * 取消发布模板
 */
export function unpublishTemplateApi(templateId: string) {
  return requestClient.post<DocumentTemplate>(
    `/api/online_dev/document-generator/templates/${templateId}/unpublish`,
  );
}

/**
 * 复制模板
 */
export function copyTemplateApi(
  templateId: string,
  newCode: string,
  newName: string,
) {
  return requestClient.post<DocumentTemplate>(
    `/api/online_dev/document-generator/templates/${templateId}/copy`,
    null,
    { params: { newCode, newName } },
  );
}

/** 导入单据模板请求 */
export interface DocumentTemplateImportInput {
  application_id?: string;
  name: string;
  code: string;
  category?: string;
  description?: string;
  form_code?: string;
  workflow_code?: string;
  template_type?: string;
  template_content?: string;
  template_css?: string;
  page_size?: string;
  page_orientation?: string;
  page_margin?: PageMargin;
  watermark_enabled?: boolean;
  watermark_text?: string;
  watermark_type?: string;
  watermark_image_id?: string;
  watermark_opacity?: number;
  watermark_angle?: number;
  seal_enabled?: boolean;
  seal_positions?: SealPosition[];
  header_enabled?: boolean;
  header_template?: string;
  footer_enabled?: boolean;
  footer_template?: string;
  show_page_number?: boolean;
  calculation_rules?: CalculationRules;
}

export interface DocumentTemplateImportCheckInput {
  code: string;
}

export interface DocumentTemplateImportCheckResult {
  code_exists: boolean;
  can_import: boolean;
}

/** 导出单据模板配置 */
export function exportTemplateConfigApi(templateId: string) {
  return requestClient.get<Blob>(
    `/api/online_dev/document-generator/templates/${templateId}/export`,
    { responseType: 'blob' },
  );
}

/** 导入预检查 */
export function checkImportTemplateApi(data: DocumentTemplateImportCheckInput) {
  return requestClient.post<DocumentTemplateImportCheckResult>(
    '/api/online_dev/document-generator/templates/import/check',
    data,
  );
}

/** 导入单据模板配置 */
export function importTemplateConfigApi(data: DocumentTemplateImportInput) {
  return requestClient.post<DocumentTemplate>(
    '/api/online_dev/document-generator/templates/import',
    data,
  );
}

// ==================== 文档生成 API ====================

/**
 * 生成文档
 */
export function generateDocumentApi(data: GenerateDocumentInput) {
  return requestClient.post<GeneratedDocument>(
    '/api/online_dev/document-generator/generate',
    data,
  );
}

/**
 * 预览文档
 */
export function previewDocumentApi(data: PreviewDocumentInput) {
  return requestClient.post(
    '/api/online_dev/document-generator/preview',
    data,
    {
      responseType: 'blob',
    },
  );
}

/**
 * 预览HTML
 */
export function previewHtmlApi(data: PreviewDocumentInput) {
  return requestClient.post<{ html: string }>(
    '/api/online_dev/document-generator/preview-html',
    data,
  );
}

/**
 * 批量生成文档
 */
export function batchGenerateDocumentApi(data: BatchGenerateDocumentInput) {
  return requestClient.post<{
    data: { fail: number; success: number };
    message: string;
  }>('/api/online_dev/document-generator/batch-generate', data);
}

/**
 * 获取文档列表
 */
export function getDocumentListApi(params: {
  formCode?: string;
  formDataId?: string;
  instanceId?: string;
  keyword?: string;
  page?: number;
  pageSize?: number;
  templateId?: string;
}) {
  return requestClient.get<{
    items: GeneratedDocument[];
    total: number;
  }>('/api/online_dev/document-generator/documents', { params });
}

/**
 * 获取文档详情
 */
export function getDocumentDetailApi(documentId: string) {
  return requestClient.get<GeneratedDocument>(
    `/api/online_dev/document-generator/documents/${documentId}`,
  );
}

/**
 * 下载文档
 */
export function downloadDocumentApi(documentId: string) {
  return requestClient.get(
    `/api/online_dev/document-generator/documents/${documentId}/download`,
    {
      responseType: 'blob',
    },
  );
}

/**
 * 删除文档
 */
export function deleteDocumentApi(documentId: string) {
  return requestClient.delete(
    `/api/online_dev/document-generator/documents/${documentId}`,
  );
}

/**
 * 重新生成文档
 */
export function regenerateDocumentApi(documentId: string) {
  return requestClient.post<GeneratedDocument>(
    `/api/online_dev/document-generator/documents/${documentId}/regenerate`,
  );
}

// ==================== 电子签章 API ====================

/**
 * 获取签章列表
 */
export function getSealListApi(params: {
  keyword?: string;
  page?: number;
  pageSize?: number;
  sealType?: string;
  status?: string;
}) {
  return requestClient.get<{
    items: ElectronicSeal[];
    total: number;
  }>('/api/online_dev/document-generator/seals', { params });
}

/**
 * 获取可用签章
 */
export function getAvailableSealsApi(templateId?: string) {
  return requestClient.get<ElectronicSeal[]>(
    '/api/online_dev/document-generator/seals/available',
    { params: { templateId } },
  );
}

/**
 * 创建签章
 */
export function createSealApi(data: ElectronicSealCreateInput) {
  return requestClient.post<ElectronicSeal>(
    '/api/online_dev/document-generator/seals',
    data,
  );
}

/**
 * 获取签章详情
 */
export function getSealDetailApi(sealId: string) {
  return requestClient.get<ElectronicSeal>(
    `/api/online_dev/document-generator/seals/${sealId}`,
  );
}

/**
 * 更新签章
 */
export function updateSealApi(sealId: string, data: ElectronicSealUpdateInput) {
  return requestClient.put<ElectronicSeal>(
    `/api/online_dev/document-generator/seals/${sealId}`,
    data,
  );
}

/**
 * 删除签章
 */
export function deleteSealApi(sealId: string) {
  return requestClient.delete(
    `/api/online_dev/document-generator/seals/${sealId}`,
  );
}

// ==================== 常量 ====================

export const TEMPLATE_CATEGORIES = [
  { value: 'leave', label: '请假单' },
  { value: 'expense', label: '报销单' },
  { value: 'purchase', label: '采购单' },
  { value: 'contract', label: '合同' },
  { value: 'certificate', label: '证明' },
  { value: 'other', label: '其他' },
];

export const TEMPLATE_STATUS = [
  { value: 'draft', label: '草稿' },
  { value: 'published', label: '已发布' },
];

export const PAGE_SIZES = [
  { value: 'A4', label: 'A4 (210mm × 297mm)' },
  { value: 'A3', label: 'A3 (297mm × 420mm)' },
  { value: 'Letter', label: 'Letter (216mm × 279mm)' },
  { value: 'Legal', label: 'Legal (216mm × 356mm)' },
];

export const PAGE_ORIENTATIONS = [
  { value: 'portrait', label: '纵向' },
  { value: 'landscape', label: '横向' },
];

export const SEAL_TYPES = [
  { value: 'company', label: '公司公章' },
  { value: 'department', label: '部门章' },
  { value: 'personal', label: '个人章' },
  { value: 'contract', label: '合同专用章' },
  { value: 'finance', label: '财务专用章' },
];

// ==================== 字体 ====================

export interface FontOption {
  label: string;
  value: string;
}

/**
 * 获取服务器支持的字体列表
 */
export function getAvailableFontsApi() {
  return requestClient.get<FontOption[]>(
    '/api/online_dev/document-generator/fonts',
  );
}
