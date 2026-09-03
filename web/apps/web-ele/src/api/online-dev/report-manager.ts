import { requestClient } from '#/api/request';

/** 报表模板 */
export interface ReportTemplate {
  id: string;
  application_id?: string;
  name: string;
  code: string;
  category: string;
  description: string;
  status: string;
  allow_export: boolean;
  allow_print: boolean;
  allow_watermark: boolean;
  watermark_config: Record<string, any>;
  sort: number;
  active_version_id?: string;
  sys_create_datetime: string;
  sys_update_datetime: string;
}

export interface ReportTemplateListItem {
  id: string;
  application_id?: string;
  application_name?: string;
  application_code?: string;
  name: string;
  code: string;
  category: string;
  description: string;
  status: string;
  has_release_menu?: boolean;
  sort: number;
  sys_create_datetime: string;
  sys_update_datetime: string;
}

export interface ReportVersion {
  id: string;
  template_id: string;
  version: number;
  state: number;
  snapshot: Record<string, any>;
  cells: Record<string, any>;
  query_list: any[];
  sort_list: any[];
  column_list: any[];
  fence_list: any[];
  convert_config: Record<string, any>;
  datasets: ReportDatasetItem[];
  sys_create_datetime: string;
  sys_update_datetime: string;
}

export interface ReportDatasetItem {
  id?: string;
  data_source_id: string;
  data_source_code?: string;
  data_source_name?: string;
  alias: string;
  field_mapping?: Record<string, any>;
  convert_config?: Record<string, any>;
  sort?: number;
}

export interface ReportTemplateCreateInput {
  application_id?: string;
  name: string;
  code: string;
  category?: string;
  description?: string;
  sort?: number;
}

export interface ReportTemplateUpdateInput {
  name?: string;
  category?: string;
  description?: string;
  sort?: number;
  allow_export?: boolean;
  allow_print?: boolean;
  allow_watermark?: boolean;
  watermark_config?: Record<string, any>;
}

export interface ReportSaveInput {
  id: string;
  versionId?: string;
  type?: number;
  snapshot?: string | Record<string, any>;
  cells?: string | Record<string, any>;
  queryList?: any[];
  sortList?: any[];
  columnList?: any[];
  fenceList?: any[];
  convertConfig?: any;
  dataSetList?: ReportDatasetItem[];
}

export interface ReportSaveResult {
  template_id: string;
  version_id: string;
  state: number;
}

export interface ReportListParams {
  page?: number;
  pageSize?: number;
  applicationId?: string;
  name?: string;
  code?: string;
  category?: string;
  status?: string;
}

interface PaginatedResponse<T> {
  items: T[];
  total: number;
}

export async function getReportListApi(params?: ReportListParams) {
  return requestClient.get<PaginatedResponse<ReportTemplateListItem>>(
    '/api/online_dev/report/list',
    { params },
  );
}

export async function getReportCategoriesApi(applicationId?: string) {
  return requestClient.get<string[]>('/api/online_dev/report/categories', {
    params: { applicationId },
  });
}

export async function getReportDetailApi(templateId: string) {
  return requestClient.get<ReportTemplate>(
    `/api/online_dev/report/${templateId}`,
  );
}

export async function getReportByCodeApi(code: string) {
  return requestClient.get<ReportTemplate>(
    `/api/online_dev/report/code/${code}`,
  );
}

export async function createReportApi(data: ReportTemplateCreateInput) {
  return requestClient.post<ReportTemplate>('/api/online_dev/report', data);
}

export async function updateReportApi(
  templateId: string,
  data: ReportTemplateUpdateInput,
) {
  return requestClient.put<ReportTemplate>(
    `/api/online_dev/report/${templateId}`,
    data,
  );
}

export async function deleteReportApi(templateId: string) {
  return requestClient.delete<ReportTemplate>(
    `/api/online_dev/report/${templateId}`,
  );
}

export async function getReportVersionsApi(templateId: string) {
  return requestClient.get<
    Array<{
      id: string;
      template_id: string;
      version: number;
      state: number;
      sys_create_datetime: string;
      sys_update_datetime: string;
    }>
  >(`/api/online_dev/report/${templateId}/versions`);
}

export async function getReportVersionApi(versionId: string) {
  return requestClient.get<ReportVersion>(
    `/api/online_dev/report/version/${versionId}`,
  );
}

export async function saveReportVersionApi(data: ReportSaveInput) {
  return requestClient.post<ReportSaveResult>(
    '/api/online_dev/report/save',
    data,
  );
}

export async function copyReportApi(
  templateId: string,
  newCode: string,
  newName?: string,
) {
  return requestClient.post<ReportTemplate>(
    `/api/online_dev/report/${templateId}/copy`,
    null,
    { params: { newCode, newName } },
  );
}

export async function copyReportVersionApi(versionId: string) {
  return requestClient.post<ReportSaveResult>(
    `/api/online_dev/report/version/${versionId}/copy`,
  );
}

export async function deleteReportVersionApi(versionId: string) {
  return requestClient.delete<{ success: boolean }>(
    `/api/online_dev/report/version/${versionId}`,
  );
}

export interface ReportReleaseMenuInfo {
  published: boolean;
  menu: {
    id: string;
    title: string;
    path: string;
    parent_id?: string;
    icon?: string;
    order?: number;
  } | null;
}

export async function getReportReleaseMenuApi(templateId: string) {
  return requestClient.get<ReportReleaseMenuInfo>(
    `/api/online_dev/report/${templateId}/release-menu`,
  );
}

export interface ReportSelectorCategory {
  category: string;
  children: Array<{
    id: string;
    name: string;
    code: string;
    status: string;
  }>;
}

export async function getReportSelectorApi(applicationId?: string) {
  return requestClient.get<ReportSelectorCategory[]>(
    '/api/online_dev/report/selector',
    { params: { applicationId } },
  );
}

export async function exportReportPdfApi(
  templateId: string,
  params?: Record<string, any>,
) {
  return requestClient.post<Blob>(
    '/api/online_dev/report/data/export-pdf/template',
    { params: params || {} },
    {
      params: { templateId },
      responseType: 'blob',
    },
  );
}

export async function previewReportVersionApi(
  versionId: string,
  params?: Record<string, any>,
) {
  return requestClient.post<Record<string, any>>(
    `/api/online_dev/report/data/${versionId}/preview`,
    { params: params || {} },
  );
}

export async function previewReportTemplateApi(
  templateId: string,
  params?: Record<string, any>,
) {
  return requestClient.post<Record<string, any>>(
    '/api/online_dev/report/data/preview-template',
    { params: params || {} },
    { params: { templateId } },
  );
}

export async function previewReportDesignApi(
  versionId: string,
  params?: Record<string, any>,
  draft?: {
    snapshot?: string;
    cells?: string;
    queryList?: any[];
    sortList?: any[];
    columnList?: any[];
    fenceList?: any[];
    convertConfig?: any[];
  },
) {
  return requestClient.post<Record<string, any>>(
    `/api/online_dev/report/data/${versionId}/preview-design`,
    {
      params: params || {},
      ...(draft || {}),
    },
  );
}

export async function getReportQueryListApi(templateId: string) {
  return requestClient.get<{ queryList: any[] }>(
    `/api/online_dev/report/data/query-list/${templateId}`,
  );
}

export async function getReportQueryListByCodeApi(code: string) {
  return requestClient.get<{
    queryList: any[];
    templateId: string;
    fullName?: string;
  }>(`/api/online_dev/report/data/query-list/code/${code}`);
}

export async function checkImportReportApi(code: string) {
  return requestClient.post<{ code_exists: boolean; can_import: boolean }>(
    '/api/online_dev/report/import/check',
    { code },
  );
}

export interface ReportImportInput {
  schema_version?: number;
  application_id?: string;
  name: string;
  code: string;
  category?: string;
  description?: string;
  sort?: number;
  allow_export?: boolean;
  allow_print?: boolean;
  allow_watermark?: boolean;
  watermark_config?: Record<string, any>;
  version?: Record<string, any>;
  datasets?: ReportDatasetItem[];
}

export async function exportReportConfigApi(templateId: string) {
  return requestClient.get<Blob>(`/api/online_dev/report/${templateId}/export`, {
    responseType: 'blob',
  });
}

export async function importReportConfigApi(data: ReportImportInput) {
  return requestClient.post<ReportTemplate>('/api/online_dev/report/import', data);
}

export async function uploadReportFileApi(file: File) {
  const form = new FormData();
  form.append('file', file);
  return requestClient.post<{ name: string; url: string }>(
    '/api/online_dev/report/data/upload/file',
    form,
    { headers: { 'Content-Type': 'multipart/form-data' } },
  );
}

export async function downloadReportImageApi(
  imgValue: string,
  imgType: 'BASE64' | 'URL' = 'URL',
) {
  return requestClient.post<{ name: string; url: string }>(
    '/api/online_dev/report/data/downImg',
    { imgValue, imgType },
  );
}

export interface ReportPublishInput {
  menu_name: string;
  menu_parent_id?: string;
  menu_icon?: string;
  menu_order?: number;
}

export async function publishReportApi(
  templateId: string,
  data: ReportPublishInput,
) {
  return requestClient.post<ReportTemplate>(
    `/api/online_dev/report/${templateId}/publish`,
    data,
  );
}

export async function unpublishReportApi(templateId: string) {
  return requestClient.post<ReportTemplate>(
    `/api/online_dev/report/${templateId}/unpublish`,
  );
}

export async function exportReportDesignExcelApi(
  versionId: string,
  params?: Record<string, any>,
  draft?: {
    snapshot?: string;
    cells?: string;
    queryList?: any[];
    sortList?: any[];
    columnList?: any[];
    fenceList?: any[];
    convertConfig?: any[];
  },
) {
  return requestClient.post<Blob>(
    `/api/online_dev/report/data/${versionId}/export-excel-design`,
    {
      params: params || {},
      ...(draft || {}),
    },
    { responseType: 'blob' },
  );
}

export async function exportReportExcelApi(
  templateId: string,
  params?: Record<string, any>,
) {
  return requestClient.post<Blob>(
    '/api/online_dev/report/data/export-excel/template',
    { params: params || {} },
    {
      params: { templateId },
      responseType: 'blob',
    },
  );
}
