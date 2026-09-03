import { requestClient } from '#/api/request';

/**
 * 大屏设计器 API
 * 大屏项目的 CRUD、发布、复制、导入导出
 */

// ============ 类型定义 ============

/** 大屏项目 */
export interface ScreenProject {
  id: string;
  application_id?: string;
  name: string;
  code: string;
  description: string;
  status: string;
  version: number;
  thumbnail: string;
  screen_config: Record<string, any>;
  sort: number;
  access_password: string;
  published_at: null | string;
  sys_create_datetime: string;
  sys_update_datetime: string;
}

/** 大屏项目列表项 */
export interface ScreenProjectListItem {
  id: string;
  application_id?: string;
  name: string;
  code: string;
  description: string;
  status: string;
  version: number;
  thumbnail: string;
  sort: number;
  access_password: string;
  published_at: null | string;
  sys_create_datetime: string;
  sys_update_datetime: string;
}

/** 创建大屏项目请求 */
export interface ScreenProjectCreateInput {
  application_id?: string;
  name: string;
  code: string;
  description?: string;
  sort?: number;
  screen_config?: Record<string, any>;
  thumbnail?: string;
}

/** 更新大屏项目请求 */
export interface ScreenProjectUpdateInput {
  name?: string;
  description?: string;
  sort?: number;
  screen_config?: Record<string, any>;
  thumbnail?: string;
}

/** 导入大屏请求 */
export interface ScreenImportInput {
  application_id?: string;
  name: string;
  code: string;
  description?: string;
  screen_config?: Record<string, any>;
}

/** 导入预检查请求 */
export interface ScreenImportCheckInput {
  code: string;
}

/** 导入预检查结果 */
export interface ScreenImportCheckResult {
  code_exists: boolean;
  can_import: boolean;
}

/** 列表查询参数 */
export interface ScreenListParams {
  page?: number;
  pageSize?: number;
  name?: string;
  code?: string;
  status?: string;
  applicationId?: string;
}

/** 发布配置 */
export interface ScreenPublishInput {
  /** 访问密码 */
  access_password?: string;
}

/** 设置密码请求 */
export interface ScreenSetPasswordInput {
  /** 访问密码，空字符串表示清除密码 */
  access_password: string;
}

/** 分页响应 */
interface ScreenPaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
}

// ============ 大屏项目 API ============

/**
 * 获取大屏项目列表（分页）
 */
export async function getScreenListApi(params?: ScreenListParams) {
  return requestClient.get<ScreenPaginatedResponse<ScreenProjectListItem>>(
    '/api/online_dev/screen/list',
    { params },
  );
}

/**
 * 获取大屏项目详情
 */
export async function getScreenDetailApi(projectId: string) {
  return requestClient.get<ScreenProject>(
    `/api/online_dev/screen/${projectId}`,
  );
}

/**
 * 根据编码获取大屏项目
 */
export async function getScreenByCodeApi(code: string) {
  return requestClient.get<ScreenProject>(
    `/api/online_dev/screen/code/${code}`,
  );
}

/**
 * 创建大屏项目
 */
export async function createScreenApi(data: ScreenProjectCreateInput) {
  return requestClient.post<ScreenProject>('/api/online_dev/screen', data);
}

/**
 * 更新大屏项目
 */
export async function updateScreenApi(
  projectId: string,
  data: ScreenProjectUpdateInput,
) {
  return requestClient.put<ScreenProject>(
    `/api/online_dev/screen/${projectId}`,
    data,
  );
}

/**
 * 删除大屏项目
 */
export async function deleteScreenApi(projectId: string) {
  return requestClient.delete<ScreenProject>(
    `/api/online_dev/screen/${projectId}`,
  );
}

/**
 * 批量删除大屏项目
 */
export async function batchDeleteScreenApi(ids: string[]) {
  return requestClient.delete<{ count: number }>(
    '/api/online_dev/screen/batch',
    {
      params: { ids },
    },
  );
}

/**
 * 发布大屏
 */
export async function publishScreenApi(
  projectId: string,
  data: ScreenPublishInput,
) {
  return requestClient.post<ScreenProject>(
    `/api/online_dev/screen/${projectId}/publish`,
    data,
  );
}

/**
 * 取消发布大屏
 */
export async function unpublishScreenApi(projectId: string) {
  return requestClient.post<ScreenProject>(
    `/api/online_dev/screen/${projectId}/unpublish`,
  );
}

/**
 * 设置访问密码
 */
export async function setScreenPasswordApi(
  projectId: string,
  data: ScreenSetPasswordInput,
) {
  return requestClient.post<ScreenProject>(
    `/api/online_dev/screen/${projectId}/set-password`,
    data,
  );
}

/**
 * 验证访问密码
 */
export async function verifyScreenPasswordApi(
  projectId: string,
  password: string,
) {
  return requestClient.post<{ valid: boolean }>(
    `/api/online_dev/screen/${projectId}/verify-password`,
    { access_password: password },
  );
}

/**
 * 复制大屏项目
 */
export async function copyScreenApi(
  projectId: string,
  newCode: string,
  newName?: string,
) {
  return requestClient.post<ScreenProject>(
    `/api/online_dev/screen/${projectId}/copy`,
    null,
    {
      params: { newCode, newName },
    },
  );
}

/**
 * 导出大屏配置（返回 JSON 文件）
 */
export async function exportScreenConfigApi(projectId: string) {
  return requestClient.get<Blob>(`/api/online_dev/screen/${projectId}/export`, {
    responseType: 'blob',
  });
}

/**
 * 导入预检查
 */
export async function checkImportScreenApi(data: ScreenImportCheckInput) {
  return requestClient.post<ScreenImportCheckResult>(
    '/api/online_dev/screen/import/check',
    data,
  );
}

/**
 * 导入大屏配置
 */
export async function importScreenConfigApi(data: ScreenImportInput) {
  return requestClient.post<ScreenProject>(
    '/api/online_dev/screen/import',
    data,
  );
}

// ============ 素材分类类型定义 ============

/** 素材分类 */
export interface MaterialCategory {
  id: string;
  name: string;
  code: string;
  icon: string;
  sort: number;
  material_count: number;
}

/** 创建素材分类请求 */
export interface MaterialCategoryCreateInput {
  name: string;
  code: string;
  icon?: string;
  sort?: number;
}

/** 更新素材分类请求 */
export interface MaterialCategoryUpdateInput {
  name?: string;
  icon?: string;
  sort?: number;
}

// ============ 素材类型定义 ============

/** 素材 */
export interface Material {
  id: string;
  name: string;
  category_id: string;
  category_name: string;
  file_id: null | string;
  file_url: string;
  file_type: string;
  file_size: number;
  sort: number;
  sys_create_datetime: string;
}

/** 创建素材请求 */
export interface MaterialCreateInput {
  category_id?: string;
  name: string;
  file_id: string;
}

/** 更新素材请求 */
export interface MaterialUpdateInput {
  name?: string;
  category_id?: string;
  sort?: number;
}

// ============ 素材分类 API ============

/**
 * 获取素材分类列表
 */
export async function getMaterialCategoriesApi() {
  return requestClient.get<MaterialCategory[]>(
    '/api/online_dev/screen/material/categories',
  );
}

/**
 * 创建素材分类
 */
export async function createMaterialCategoryApi(
  data: MaterialCategoryCreateInput,
) {
  return requestClient.post<MaterialCategory>(
    '/api/online_dev/screen/material/categories',
    data,
  );
}

/**
 * 更新素材分类
 */
export async function updateMaterialCategoryApi(
  categoryId: string,
  data: MaterialCategoryUpdateInput,
) {
  return requestClient.put<MaterialCategory>(
    `/api/online_dev/screen/material/categories/${categoryId}`,
    data,
  );
}

/**
 * 删除素材分类
 */
export async function deleteMaterialCategoryApi(categoryId: string) {
  return requestClient.delete<{ success: boolean }>(
    `/api/online_dev/screen/material/categories/${categoryId}`,
  );
}

// ============ 素材 API ============

/**
 * 获取素材列表
 */
export async function getMaterialsApi(categoryId?: string) {
  return requestClient.get<Material[]>('/api/online_dev/screen/material/list', {
    params: categoryId ? { category_id: categoryId } : undefined,
  });
}

/**
 * 创建素材
 */
export async function createMaterialApi(data: MaterialCreateInput) {
  return requestClient.post<Material>(
    '/api/online_dev/screen/material/create',
    data,
  );
}

/**
 * 更新素材
 */
export async function updateMaterialApi(
  materialId: string,
  data: MaterialUpdateInput,
) {
  return requestClient.put<Material>(
    `/api/online_dev/screen/material/${materialId}`,
    data,
  );
}

/**
 * 删除素材
 */
export async function deleteMaterialApi(materialId: string) {
  return requestClient.delete<{ success: boolean }>(
    `/api/online_dev/screen/material/${materialId}`,
  );
}

/**
 * 批量删除素材
 */
export async function batchDeleteMaterialsApi(ids: string[]) {
  return requestClient.delete<{ count: number }>(
    '/api/online_dev/screen/material/batch',
    {
      params: { ids },
    },
  );
}
