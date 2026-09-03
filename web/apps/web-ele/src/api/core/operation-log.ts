import type { PaginatedResponse } from './user';

import { requestClient } from '#/api/request';

export interface OperationLog {
  id: string;
  operator_id?: string;
  operator_name?: string;
  dept_id?: string;
  module?: string;
  title?: string;
  business_type?: string;
  method: string;
  request_url: string;
  request_params?: Record<string, any>;
  response_code?: number;
  status: number;
  error_msg?: string;
  cost_time?: number;
  client_ip?: string;
  ip_location?: string;
  user_agent?: string;
  browser_type?: string;
  os_type?: string;
  device_type?: string;
  remark?: string;
  status_display?: string;
  business_type_display?: string;
  module_display?: string;
  sys_create_datetime?: string;
}

export interface OperationLogListParams {
  page?: number;
  pageSize?: number;
  operatorName?: string;
  module?: string;
  businessType?: string;
  status?: number;
  method?: string;
  clientIp?: string;
  startDatetime?: string;
  endDatetime?: string;
  keyword?: string;
}

export interface OperationLogStats {
  total_count: number;
  success_count: number;
  failed_count: number;
  success_rate: number;
  unique_operators: number;
  unique_modules: number;
}

export async function getOperationLogListApi(params?: OperationLogListParams) {
  return requestClient.get<PaginatedResponse<OperationLog>>(
    '/api/core/operation-log',
    { params },
  );
}

export async function getOperationLogDetailApi(logId: string) {
  return requestClient.get<OperationLog>(`/api/core/operation-log/${logId}`);
}

export async function deleteOperationLogApi(logId: string) {
  return requestClient.delete(`/api/core/operation-log/${logId}`);
}

export async function batchDeleteOperationLogApi(ids: string[]) {
  return requestClient.delete('/api/core/operation-log/batch/delete', {
    params: { ids },
  });
}

export interface OperationLogCleanResult {
  message?: string;
  data?: {
    deleted_count?: number;
  };
}

export async function cleanOperationLogsApi(days: number = 90) {
  return requestClient.post<OperationLogCleanResult>(
    '/api/core/operation-log/clean',
    {},
    { params: { days } },
  );
}

export async function exportOperationLogsApi(params?: OperationLogListParams) {
  return requestClient.get<Blob>('/api/core/operation-log/export', {
    params,
    responseType: 'blob',
  });
}

export async function getOperationLogStatsApi(days: number = 30) {
  return requestClient.get<OperationLogStats>(
    '/api/core/operation-log/stats/overview',
    { params: { days } },
  );
}
