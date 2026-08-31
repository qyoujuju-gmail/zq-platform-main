import { requestClient } from '#/api/request';

/**
 * 合同管理 API
 */

// ============ 类型定义 ============

/** 模板状态 */
export type ContractTemplateStatus = 'disabled' | 'draft' | 'published';

/** 合同状态 */
export type ContractInstanceStatus =
  | 'canceled'
  | 'completed'
  | 'draft'
  | 'expired'
  | 'pending'
  | 'signing';

/** 合同模板 */
export interface ContractTemplate {
  id: string;
  name: string;
  code: string;
  category: string;
  description: string;
  status: ContractTemplateStatus;
  version: number;
  template_config: Record<string, any>;
  thumbnail: string;
  sys_create_datetime: string;
  sys_update_datetime: string;
}

/** 模板列表项 */
export interface ContractTemplateListItem {
  id: string;
  name: string;
  code: string;
  category: string;
  description: string;
  status: ContractTemplateStatus;
  version: number;
  thumbnail: string;
  sys_create_datetime: string;
  sys_update_datetime: string;
}

/** 创建模板请求 */
export interface ContractTemplateCreateInput {
  name: string;
  code: string;
  category?: string;
  description?: string;
  template_config?: Record<string, any>;
}

/** 更新模板请求 */
export interface ContractTemplateUpdateInput {
  name?: string;
  category?: string;
  description?: string;
  template_config?: Record<string, any>;
  thumbnail?: string;
}

/** 合同实例 */
export interface ContractInstance {
  id: string;
  contract_no: string;
  title: string;
  status: ContractInstanceStatus;
  template_id: string;
  template_name: string;
  template_code: string;
  creator_id: string;
  creator_name: string;
  contract_config: Record<string, any>;
  variable_data: Record<string, any>;
  signature_data: Record<string, string>;
  created_at: string;
  completed_at?: string;
  expired_at?: string;
  pdf_file: string;
}

/** 合同列表项 */
export interface ContractInstanceListItem {
  id: string;
  contract_no: string;
  title: string;
  status: ContractInstanceStatus;
  template_name: string;
  creator_name: string;
  created_at: string;
  completed_at?: string;
}

/** 创建合同请求 */
export interface ContractInstanceCreateInput {
  template_id: string;
  title: string;
  contract_no?: string;
  variable_data?: Record<string, any>;
}

/** 更新合同请求 */
export interface ContractInstanceUpdateInput {
  title?: string;
  variable_data?: Record<string, any>;
  signature_data?: Record<string, string>;
}

/** 签署记录 */
export interface ContractSignature {
  id: string;
  element_id: string;
  party_type: string;
  party_label: string;
  sign_type: string;
  signer_id?: string;
  signer_name: string;
  signature_image: string;
  status: string;
  signed_at?: string;
}

/** 操作日志 */
export interface ContractLog {
  id: string;
  action: string;
  operator_id: string;
  operator_name: string;
  comment: string;
  sys_create_datetime: string;
}

/** 分页响应 */
interface PaginatedResponse<T> {
  items: T[];
  page: number;
  pageSize: number;
  total: number;
}

// ============ 模板 API ============

const BASE_URL = '/api/online-dev/contract';

/**
 * 获取模板列表
 */
export async function getTemplateListApi(params?: {
  category?: string;
  code?: string;
  name?: string;
  page?: number;
  pageSize?: number;
  status?: ContractTemplateStatus;
}) {
  return requestClient.get<PaginatedResponse<ContractTemplateListItem>>(
    `${BASE_URL}/template/list`,
    { params },
  );
}

/**
 * 获取模板分类
 */
export async function getTemplateCategoriesApi() {
  return requestClient.get<string[]>(`${BASE_URL}/template/categories`);
}

/**
 * 获取模板详情
 */
export async function getTemplateDetailApi(id: string) {
  return requestClient.get<ContractTemplate>(`${BASE_URL}/template/${id}`);
}

/**
 * 根据编码获取模板
 */
export async function getTemplateByCodeApi(code: string) {
  return requestClient.get<ContractTemplate>(
    `${BASE_URL}/template/code/${code}`,
  );
}

/**
 * 创建模板
 */
export async function createTemplateApi(data: ContractTemplateCreateInput) {
  return requestClient.post<ContractTemplate>(`${BASE_URL}/template`, data);
}

/**
 * 更新模板
 */
export async function updateTemplateApi(
  id: string,
  data: ContractTemplateUpdateInput,
) {
  return requestClient.put<ContractTemplate>(
    `${BASE_URL}/template/${id}`,
    data,
  );
}

/**
 * 删除模板
 */
export async function deleteTemplateApi(id: string) {
  return requestClient.delete(`${BASE_URL}/template/${id}`);
}

/**
 * 批量删除模板
 */
export async function batchDeleteTemplatesApi(ids: string[]) {
  return requestClient.delete<{ count: number }>(`${BASE_URL}/template/batch`, {
    params: { ids },
  });
}

/**
 * 发布模板
 */
export async function publishTemplateApi(id: string) {
  return requestClient.post<ContractTemplate>(
    `${BASE_URL}/template/${id}/publish`,
  );
}

/**
 * 停用模板
 */
export async function disableTemplateApi(id: string) {
  return requestClient.post<ContractTemplate>(
    `${BASE_URL}/template/${id}/disable`,
  );
}

/**
 * 复制模板
 */
export async function copyTemplateApi(
  id: string,
  newCode: string,
  newName?: string,
) {
  return requestClient.post<ContractTemplate>(
    `${BASE_URL}/template/${id}/copy`,
    null,
    {
      params: { new_code: newCode, new_name: newName },
    },
  );
}

// ============ 合同实例 API ============

/**
 * 生成合同编号
 */
export async function generateContractNoApi() {
  return requestClient.get<{ contract_no: string }>(
    `${BASE_URL}/instance/generate-no`,
  );
}

/**
 * 检查合同编号唯一性
 */
export async function checkContractNoApi(
  contractNo: string,
  excludeId?: string,
) {
  return requestClient.get<{ exists: boolean; valid: boolean }>(
    `${BASE_URL}/instance/check-no`,
    { params: { contract_no: contractNo, exclude_id: excludeId } },
  );
}

/**
 * 获取合同列表
 */
export async function getInstanceListApi(params?: {
  contract_no?: string;
  page?: number;
  pageSize?: number;
  status?: ContractInstanceStatus;
  template_id?: string;
  title?: string;
}) {
  return requestClient.get<PaginatedResponse<ContractInstanceListItem>>(
    `${BASE_URL}/instance/list`,
    { params },
  );
}

/**
 * 获取我的合同
 */
export async function getMyInstancesApi(params?: {
  page?: number;
  pageSize?: number;
  status?: ContractInstanceStatus;
  title?: string;
}) {
  return requestClient.get<PaginatedResponse<ContractInstanceListItem>>(
    `${BASE_URL}/instance/my`,
    { params },
  );
}

/**
 * 获取合同详情
 */
export async function getInstanceDetailApi(id: string) {
  return requestClient.get<ContractInstance>(`${BASE_URL}/instance/${id}`);
}

/**
 * 创建合同
 */
export async function createInstanceApi(data: ContractInstanceCreateInput) {
  return requestClient.post<ContractInstance>(`${BASE_URL}/instance`, data);
}

/**
 * 更新合同
 */
export async function updateInstanceApi(
  id: string,
  data: ContractInstanceUpdateInput,
) {
  return requestClient.put<ContractInstance>(
    `${BASE_URL}/instance/${id}`,
    data,
  );
}

/**
 * 删除合同
 */
export async function deleteInstanceApi(id: string) {
  return requestClient.delete(`${BASE_URL}/instance/${id}`);
}

/**
 * 提交合同
 */
export async function submitInstanceApi(id: string) {
  return requestClient.post<ContractInstance>(
    `${BASE_URL}/instance/${id}/submit`,
  );
}

/**
 * 完成合同
 */
export async function completeInstanceApi(id: string) {
  return requestClient.post<ContractInstance>(
    `${BASE_URL}/instance/${id}/complete`,
  );
}

/**
 * 取消合同
 */
export async function cancelInstanceApi(id: string, comment?: string) {
  return requestClient.post(`${BASE_URL}/instance/${id}/cancel`, null, {
    params: { comment },
  });
}

/**
 * 获取合同日志
 */
export async function getInstanceLogsApi(id: string) {
  return requestClient.get<ContractLog[]>(`${BASE_URL}/instance/${id}/logs`);
}

// ============ 签署 API ============

/**
 * 签署合同
 */
export async function signInstanceApi(
  id: string,
  data: {
    element_id: string;
    signature_image: string;
    signer_name?: string;
  },
) {
  return requestClient.post<ContractSignature>(
    `${BASE_URL}/instance/${id}/sign`,
    data,
  );
}

/**
 * 获取签署记录
 */
export async function getInstanceSignaturesApi(id: string) {
  return requestClient.get<ContractSignature[]>(
    `${BASE_URL}/instance/${id}/signatures`,
  );
}

// ============ 手机签署 API ============

/** 手机签署令牌 */
export interface MobileSignToken {
  token: string;
  sign_url: string;
  expired_at: string;
  qrcode_data: string;
}

/** 移动端合同信息 */
export interface MobileContractInfo {
  id: string;
  contract_no: string;
  title: string;
  status: ContractInstanceStatus;
  contract_config: Record<string, any>;
  variable_data: Record<string, any>;
  signature_data: Record<string, string>;
  party_type: string;
  signer_name: string;
  template_name: string;
}

/**
 * 生成手机签署二维码
 */
export async function createMobileSignTokenApi(
  id: string,
  data?: {
    expire_minutes?: number;
    party_type?: string;
    signer_name?: string;
  },
) {
  return requestClient.post<MobileSignToken>(
    `${BASE_URL}/instance/${id}/mobile-sign-token`,
    data || {},
  );
}

/**
 * 获取移动端合同信息（无需登录）
 */
export async function getMobileContractApi(token: string) {
  return requestClient.get<MobileContractInfo>(
    `${BASE_URL}/mobile/contract/${token}`,
  );
}

/**
 * 移动端签署（无需登录）
 */
export async function mobileSignApi(
  token: string,
  data: {
    element_id: string;
    signature_image: string;
    signer_name?: string;
  },
) {
  return requestClient.post<ContractSignature>(
    `${BASE_URL}/mobile/sign/${token}`,
    data,
  );
}
