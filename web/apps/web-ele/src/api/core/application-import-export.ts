import { requestClient } from '#/api/request';

export interface ApplicationExportOptions {
  includeDatabaseConnections?: boolean;
  includeDicts?: boolean;
  includeDataSources?: boolean;
  includeForms?: boolean;
  includeFormDdlMetadata?: boolean;
  includePages?: boolean;
  includeWorkflows?: boolean;
  includeWorkflowMatrices?: boolean;
  includeReports?: boolean;
  includeDocuments?: boolean;
  includePrints?: boolean;
  includeScreens?: boolean;
  includeAiWorkflows?: boolean;
  includeAgents?: boolean;
  includeKnowledgeBases?: boolean;
  includeSchedulerJobs?: boolean;
  includeUiConfigs?: boolean;
  includeMenus?: boolean;
}

export interface ApplicationCheckResult {
  code_exists: boolean;
  name_exists: boolean;
  suggest_code?: string;
  can_import: boolean;
}

export interface ResourceCheckItem {
  ref: string;
  resource_type: string;
  code: string;
  code_exists: boolean;
  can_import: boolean;
  message: string;
}

export interface ConflictItem {
  ref: string;
  resource_type: string;
  code: string;
  suggested_action: 'skip' | 'overwrite' | 'rename';
}

export interface WarningItem {
  ref: string;
  message: string;
  severity: 'info' | 'warning' | 'error';
}

export interface ApplicationImportPreview {
  format_version: string;
  package_token: string;
  source_application: Record<string, any>;
  can_import: boolean;
  application_check: ApplicationCheckResult;
  resource_checks: ResourceCheckItem[];
  conflicts: ConflictItem[];
  warnings: WarningItem[];
  missing_dependencies: Array<{ from?: string; to?: string; from_ref?: string; to_ref?: string; ref_type: string }>;
  import_order: string[];
  stats: Record<string, number>;
  database_connections: Array<{
    code: string;
    name?: string;
    db_type?: string;
    in_package?: boolean;
    exists_in_target?: boolean;
  }>;
}

export interface FormImportDefaults {
  auto_create_tables?: boolean;
  create_schema_if_not_exists?: boolean;
  default_db_config?: string;
  default_database?: string;
  default_schema?: string;
  table_if_exists?: 'error' | 'replace' | 'skip';
}

export interface ApplicationImportRequest {
  package_token: string;
  mode: 'create_new' | 'merge' | 'overwrite';
  target_code?: string;
  target_name?: string;
  connection_map?: Record<string, string>;
  connection_passwords?: Record<string, string>;
  resource_actions?: Record<string, string>;
  rename_map?: Record<string, string>;
  form_defaults?: FormImportDefaults;
  publish_after_import?: boolean;
}

export interface ImportItemResult {
  ref: string;
  status: 'success' | 'skipped' | 'failed';
  message: string;
  new_id?: string;
}

export interface ApplicationImportResult {
  success: boolean;
  imported_application_id?: string;
  imported_application_code?: string;
  items: ImportItemResult[];
  success_count: number;
  skipped_count: number;
  failed_count: number;
  task_id?: string;
  async_mode?: boolean;
  /** 导入失败后是否已自动级联删除应用及已导入资源 */
  rolled_back?: boolean;
  rollback_message?: string;
}

export interface ImportLogEntry {
  ref: string;
  status: string;
  message: string;
  ts?: number;
}

export interface ImportTaskStatus {
  task_id: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  progress: number;
  total: number;
  current_ref: string;
  result?: ApplicationImportResult;
  error?: string;
  items?: ImportItemResult[];
  logs?: ImportLogEntry[];
  success_count?: number;
  skipped_count?: number;
  failed_count?: number;
}

export async function exportApplicationPackageApi(
  applicationId: string,
  options?: ApplicationExportOptions,
) {
  return requestClient.get<Blob>(`/api/core/applications/${applicationId}/export`, {
    params: options,
    responseType: 'blob',
  });
}

export interface ApplicationImportPreviewOptions {
  targetCode?: string;
  targetName?: string;
  mode?: ApplicationImportRequest['mode'];
}

export async function previewApplicationImportApi(
  file: File,
  options?: ApplicationImportPreviewOptions,
) {
  const formData = new FormData();
  formData.append('file', file);
  if (options?.targetCode) {
    formData.append('target_code', options.targetCode);
  }
  if (options?.targetName) {
    formData.append('target_name', options.targetName);
  }
  if (options?.mode) {
    formData.append('mode', options.mode);
  }
  return requestClient.post<ApplicationImportPreview>(
    '/api/core/applications/import/preview',
    formData,
    { headers: { 'Content-Type': 'multipart/form-data' } },
  );
}

export async function importApplicationApi(data: ApplicationImportRequest) {
  return requestClient.post<ApplicationImportResult>(
    '/api/core/applications/import',
    data,
  );
}

export async function getApplicationImportStatusApi(taskId: string) {
  return requestClient.get<ImportTaskStatus>(
    `/api/core/applications/import/${taskId}/status`,
  );
}

export async function rollbackApplicationImportApi(applicationId: string) {
  return requestClient.post(
    `/api/core/applications/import/${applicationId}/rollback`,
  );
}

export function downloadApplicationPackage(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename.endsWith('.zqapp') ? filename : `${filename}.zqapp`;
  link.click();
  URL.revokeObjectURL(url);
}
