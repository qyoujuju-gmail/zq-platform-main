/**
 * -*- coding: utf-8 -*-
 * time: 2024/12/19
 * author: 臧成龙
 * QQ: 939589097
 */
import { requestClient } from '#/api/request';

export namespace SystemFileManagerApi {
  export interface FileItem {
    [key: string]: any;
    id?: string;
    name: string;
    path: string;
    file_type: 'file' | 'folder'; // 后端返回 file_type
    file_size?: number; // 后端返回 file_size
    file_ext?: string;
    parent_id?: string;
    updated_time?: string; // 后端返回 updated_time
    deleted_at?: null | string;
    original_parent_id?: null | string;
    has_children?: boolean;
    /** 当前用户有效权限: view/edit/manage/owner */
    myPermission?: null | string;
    my_permission?: null | string;
    sys_creator_id?: string;
    is_system?: boolean;
  }

  export interface FolderTree {
    id: string;
    name: string;
    path: string;
    parent_id?: string;
    children?: FolderTree[];
  }

  export type BrowseSortBy =
    | 'created'
    | 'default'
    | 'name'
    | 'size'
    | 'type'
    | 'updated';
  export type BrowseSortOrder = 'asc' | 'desc';
  /** 与后端 fileKinds 对齐 */
  export type BrowseFileKind =
    | 'archive'
    | 'audio'
    | 'doc'
    | 'image'
    | 'torrent'
    | 'video';

  export interface FileListParams {
    path?: string;
    parent_id?: null | string;
    type?: 'file' | 'folder';
    name?: string;
    page?: number;
    pageSize?: number;
    /** 逗号分隔或数组均可，request 会序列化 */
    fileKinds?: BrowseFileKind[] | string;
    /**
     * 编辑器树筛选：逗号分隔扩展名；服务端仍返回文件夹。
     * 与 fileKinds 不同（kinds 启用时不返回文件夹）。
     */
    fileExts?: string[] | string;
    /** 无扩展名特殊文件（dockerfile,makefile 等） */
    fileBasenames?: string[] | string;
    sortBy?: BrowseSortBy;
    sortOrder?: BrowseSortOrder;
  }

  export interface FileListResult {
    items: FileItem[];
    total: number;
  }

  export interface StorageConfig {
    [key: string]: any;
    storage_type?: string;
    max_file_size?: number;
    allowed_extensions?: string[];
  }

  export interface MoveParams {
    ids: string[];
    targetFolderId?: null | string;
  }

  export interface RenameParams {
    name: string;
  }

  export interface BatchDeleteParams {
    ids: string[];
    hard?: boolean;
  }

  export interface FolderCreateParams {
    name: string;
    parent_id?: string;
    path?: string;
    /** 同名文件夹已存在时直接返回已有项（文件夹上传保留目录结构） */
    exist_ok?: boolean;
  }

  export interface CreateAccessTokenParams {
    fileId: string;
    expiresIn?: number;
  }

  export interface AccessTokenResponse {
    token: string;
    expiresAt: string;
    fileId: string;
  }

  export interface AccessTokenUrlResponse {
    url: string;
    token: string;
    expiresAt: string;
  }

  export type ShareLinkStatus = 'active' | 'expired' | 'revoked' | 'exhausted';

  export interface FileShareLink {
    id: string;
    token: string;
    fileId: string;
    sharePath: string;
    hasPassword: boolean;
    /** 仅创建成功时返回明文提取码 */
    password?: string;
    expiresAt?: null | string;
    maxAccessCount?: null | number;
    accessCount: number;
    revoked: boolean;
    status: ShareLinkStatus;
    createdBy?: null | string;
    createdAt?: null | string;
  }

  export interface CreateShareLinkParams {
    password?: string;
    expiresIn?: '1d' | '7d' | '30d' | 'never' | string;
    expiresAt?: string;
    maxAccessCount?: number;
  }

  export type ShareRootType = 'file' | 'folder';

  export interface ShareLinkMeta {
    token: string;
    fileId: string;
    rootType: ShareRootType;
    name: string;
    fileExt?: null | string;
    mimeType?: null | string;
    fileSize: number;
    needPassword: boolean;
    expiresAt?: null | string;
    status: ShareLinkStatus;
  }

  export interface ShareLinkUnlockResult {
    accessToken: string;
    fileId: string;
    rootType: ShareRootType;
    expiresAt?: null | string;
    name: string;
    fileExt?: null | string;
    mimeType?: null | string;
    fileSize: number;
    streamPath?: null | string;
    downloadPath?: null | string;
    childrenPath?: null | string;
  }

  export interface ShareLinkBreadcrumb {
    id: string;
    name: string;
    isRoot?: boolean;
  }

  export interface ShareLinkChildItem {
    id: string;
    name: string;
    type: 'file' | 'folder';
    fileExt?: null | string;
    mimeType?: null | string;
    fileSize: number;
    updatedAt?: null | string;
  }

  export interface ShareLinkChildrenResult {
    rootId: string;
    rootName: string;
    parentId: string;
    breadcrumb: ShareLinkBreadcrumb[];
    items: ShareLinkChildItem[];
    total: number;
    truncated: boolean;
  }

  export interface InitChunkUploadParams {
    filename: string;
    totalSize: number;
    chunkSize?: number;
    parentId?: string;
    isPublic?: boolean;
    fileHash?: string;
    replaceFileId?: string;
    nameConflictPolicy?: 'rename' | 'replace' | 'reject';
  }

  export interface CheckFileNameResult {
    conflict: boolean;
    existingFileId?: null | string;
    existingName?: null | string;
  }

  export interface InitChunkUploadResult {
    uploadId: string;
    chunkSize: number;
    totalChunks: number;
    uploadedChunks: number[];
    fileExists: boolean;
    fileId?: string;
  }

  export interface ChunkUploadStatus {
    uploadId: string;
    filename: string;
    totalSize: number;
    totalChunks: number;
    uploadedChunks: number[];
    completed: boolean;
  }

  export interface PathBreadcrumbItem {
    id: string;
    name: string;
  }

  export interface FileSearchParams {
    q: string;
    scope?: 'all' | 'mine' | 'shared';
    type?: 'file' | 'folder';
    fileKind?:
      | 'archive'
      | 'audio'
      | 'code'
      | 'doc'
      | 'image'
      | 'other'
      | 'video';
    sort?: 'name_asc' | 'relevance' | 'size_desc' | 'updated_desc';
    updatedAfter?: string;
    updatedBefore?: string;
    sizeMin?: number;
    sizeMax?: number;
    page?: number;
    pageSize?: number;
  }

  export interface FileSearchResultItem extends FileItem {
    path_breadcrumb?: PathBreadcrumbItem[];
    pathBreadcrumb?: PathBreadcrumbItem[];
    parent_name?: null | string;
    /** 定位视图提示: mine / shared */
    layout_hint?: 'mine' | 'shared';
    layoutHint?: 'mine' | 'shared';
  }

  export interface FileRecentOpenedItem extends FileSearchResultItem {
    last_accessed_at?: null | string;
    lastAccessedAt?: null | string;
    access_count?: number;
    accessCount?: number;
  }
}

/**
 * 获取文件列表
 * @param params 查询参数
 */
async function getFileList(params?: SystemFileManagerApi.FileListParams) {
  return requestClient.get<SystemFileManagerApi.FileListResult>(
    '/api/core/file_manager',
    { params },
  );
}

/**
 * 全局文件搜索
 */
async function searchFiles(params: SystemFileManagerApi.FileSearchParams) {
  return requestClient.get<SystemFileManagerApi.FileListResult>(
    '/api/core/file_manager/search',
    { params },
  );
}

/**
 * 获取最近上传的图片
 * @param limit 数量，默认20
 */
async function getRecentImages(limit: number = 20) {
  return requestClient.get<SystemFileManagerApi.FileItem[]>(
    '/api/core/file_manager/recent/images',
    { params: { limit } },
  );
}

/**
 * 获取最近上传的文件（所有类型）
 * @param limit 数量，默认20
 */
async function getRecentFiles(limit: number = 20) {
  return requestClient.get<SystemFileManagerApi.FileItem[]>(
    '/api/core/file_manager/recent/files',
    { params: { limit } },
  );
}

/**
 * 最近打开的文件列表
 */
async function getRecentOpened(params?: {
  page?: number;
  pageSize?: number;
  fileKinds?: string;
  sortBy?: SystemFileManagerApi.BrowseSortBy;
  sortOrder?: SystemFileManagerApi.BrowseSortOrder;
}) {
  return requestClient.get<SystemFileManagerApi.FileListResult>(
    '/api/core/file_manager/recent/opened',
    { params },
  );
}

/**
 * 记录一次打开（失败静默，不弹全局错误）
 */
async function recordRecentOpened(fileId: string) {
  return requestClient.post(
    `/api/core/file_manager/recent/opened/${fileId}`,
    {},
    { skipErrorMessage: true },
  );
}

/**
 * 从最近打开中移除
 */
async function removeRecentOpened(fileId: string) {
  return requestClient.delete(
    `/api/core/file_manager/recent/opened/${fileId}`,
  );
}

/**
 * 清空最近打开
 */
async function clearRecentOpened() {
  return requestClient.delete('/api/core/file_manager/recent/opened');
}

/**
 * 按类型浏览我的文件库（视频/图片/音频/文档）
 * @param kind 后端 kind: video | image | audio | document
 */
async function getLibraryFiles(
  kind: string,
  params?: {
    page?: number;
    pageSize?: number;
    name?: string;
    sortBy?: SystemFileManagerApi.BrowseSortBy;
    sortOrder?: SystemFileManagerApi.BrowseSortOrder;
  },
) {
  return requestClient.get<SystemFileManagerApi.FileListResult>(
    `/api/core/file_manager/library/${kind}`,
    { params },
  );
}

/**
 * 上传文件
 * @param file 文件对象
 * @param options 上传选项
 * @param options.parentId 父文件夹ID
 * @param options.isPublic 是否公开（公开文件无需认证即可访问）
 * @param options.onProgress 上传进度回调
 */
async function checkFileName(params: {
  name: string;
  parentId?: string;
}) {
  return requestClient.get<SystemFileManagerApi.CheckFileNameResult>(
    '/api/core/file_manager/check-name',
    {
      params: {
        name: params.name,
        parentId: params.parentId,
      },
    },
  );
}

async function uploadFile(
  file: File,
  options?: {
    isPublic?: boolean;
    nameConflictPolicy?: 'rename' | 'replace' | 'reject';
    onProgress?: (progressEvent: {
      loaded: number;
      percentage: number;
      total: number;
    }) => void;
    parentId?: string;
    replaceFileId?: string;
    source?: string;
  },
) {
  const {
    parentId,
    isPublic = false,
    source,
    onProgress,
    replaceFileId,
    nameConflictPolicy,
  } = options || {};
  return requestClient.upload(
    '/api/core/file_manager/upload',
    {
      file,
      parent_id: parentId || undefined,
      is_public: isPublic,
      source: source || undefined,
      replace_file_id: replaceFileId || undefined,
      name_conflict_policy: nameConflictPolicy || undefined,
    },
    {
      onUploadProgress: (progressEvent: any) => {
        if (onProgress && progressEvent.total) {
          const percentage = Math.round(
            (progressEvent.loaded * 100) / progressEvent.total,
          );
          onProgress({
            loaded: progressEvent.loaded,
            total: progressEvent.total,
            percentage,
          });
        }
      },
    },
  );
}

/**
 * 创建文件夹
 * @param data 文件夹数据
 */
async function createFolder(
  data: SystemFileManagerApi.FolderCreateParams,
  options?: { skipErrorMessage?: boolean },
) {
  return requestClient.post('/api/core/file_manager/folder', data, {
    skipErrorMessage: options?.skipErrorMessage,
  });
}

/**
 * 获取文件夹树
 */
async function getFolderTree() {
  return requestClient.get<Array<SystemFileManagerApi.FolderTree>>(
    '/api/core/file_manager/tree',
  );
}

/**
 * 重命名文件/文件夹
 * @param id 文件/文件夹ID
 * @param data 重命名数据
 */
async function renameItem(id: string, data: SystemFileManagerApi.RenameParams) {
  return requestClient.put(`/api/core/file_manager/${id}/rename`, data);
}

/**
 * 移动文件/文件夹
 * @param data 移动参数
 */
async function moveItems(data: SystemFileManagerApi.MoveParams) {
  return requestClient.put('/api/core/file_manager/move', data);
}

/**
 * 删除文件/文件夹
 * @param id 文件/文件夹ID
 */
async function deleteItem(id: string) {
  return requestClient.delete(`/api/core/file_manager/${id}`);
}

/**
 * 批量删除文件/文件夹
 * @param data 批量删除参数
 */
async function batchDelete(data: SystemFileManagerApi.BatchDeleteParams) {
  return requestClient.post('/api/core/file_manager/batch/delete', data);
}

/**
 * 获取下载链接
 * @param path 文件路径
 */
function getDownloadUrl(path: string): string {
  return `/basic-api/api/core/file_manager/file/download?path=${encodeURIComponent(path)}`;
}

/**
 * 获取存储配置
 */
async function getStorageConfig() {
  return requestClient.get<SystemFileManagerApi.StorageConfig>(
    '/api/core/file_manager/storage/config',
  );
}

/**
 * 更新存储配置
 * @param data 存储配置数据
 */
async function updateStorageConfig(data: SystemFileManagerApi.StorageConfig) {
  return requestClient.put('/api/core/file_manager/storage/config', data);
}

/**
 * 通过文件ID获取文件访问URL
 * @param fileId 文件ID
 */
async function getFileUrlById(fileId: string) {
  return requestClient.get<{ url: string }>(
    `/api/core/file_manager/url/${fileId}`,
  );
}

/**
 * 批量获取文件访问URL
 * @param fileIds 文件ID数组
 */
async function getBatchFileUrls(fileIds: string[]) {
  const ids = fileIds.join(',');
  return requestClient.get<{ data: Record<string, string> }>(
    `/api/core/file_manager/batch/urls`,
    {
      params: { ids },
    },
  );
}

/**
 * 创建临时访问令牌
 * @param params 创建参数
 */
async function createAccessToken(
  params: SystemFileManagerApi.CreateAccessTokenParams,
) {
  return requestClient.post<SystemFileManagerApi.AccessTokenResponse>(
    '/api/core/file_manager/access-token',
    params,
  );
}

/**
 * 获取带临时令牌的文件URL
 * @param fileId 文件ID
 * @param expiresIn 过期时间（秒），默认1小时
 * @param formContext 表单业务上下文（有则跟随表单数据权限签发）
 */
async function getFileUrlWithToken(
  fileId: string,
  expiresIn: number = 3600,
  formContext?: { formCode: string; pk: string },
) {
  if (formContext?.formCode && formContext?.pk) {
    const { getFormRecordFileUrlWithTokenApi } = await import(
      '#/api/online-dev/form-data-api'
    );
    return getFormRecordFileUrlWithTokenApi(formContext, fileId, expiresIn);
  }
  return requestClient.get<SystemFileManagerApi.AccessTokenUrlResponse>(
    `/api/core/file_manager/access-token/url/${fileId}`,
    {
      params: { expiresIn },
    },
  );
}

/**
 * 撤销临时访问令牌
 * @param token 令牌
 */
async function revokeAccessToken(token: string) {
  return requestClient.delete(`/api/core/file_manager/access-token/${token}`);
}

/**
 * 获取文件流式传输URL（用于img src等直接访问）
 * 注意：此方法已废弃，建议使用 getFileUrlWithToken 获取带临时令牌的URL
 * @param fileId 文件ID
 * @deprecated 使用 getFileUrlWithToken 替代
 */
function getFileStreamUrl(fileId: string): string {
  return `/basic-api/api/core/file_manager/stream/${fileId}`;
}

/**
 * 获取文件流式传输URL（带临时令牌）
 * @param fileId 文件ID
 * @param token 临时访问令牌
 */
function getFileStreamUrlWithToken(fileId: string, token: string): string {
  return `/basic-api/api/core/file_manager/stream/${encodeURIComponent(fileId)}?token=${encodeURIComponent(token)}`;
}

/**
 * 获取文件代理访问URL（用于img src等直接访问）
 * @param fileId 文件ID
 * @param download 是否下载
 */
function getFileProxyUrl(fileId: string, download = false): string {
  const params = download ? '?download=true' : '';
  return `/api/core/file_manager/proxy/${fileId}${params}`;
}

/**
 * 通过API客户端获取文件流（返回blob数据）
 * @param fileId 文件ID
 */
async function getFileStream(fileId: string) {
  return requestClient.get(`/api/core/file_manager/stream/${fileId}`, {
    responseType: 'blob',
  });
}

/**
 * 通过id获取文件信息
 * @param fileId 文件ID
 */
async function getFileInfo(
  fileId: string,
  options?: { skipErrorMessage?: boolean },
) {
  return requestClient.get(`/api/core/file_manager/file_info/${fileId}`, {
    skipErrorMessage: options?.skipErrorMessage,
  });
}

/**
 * 获取文件详情（含 parent_id 等完整字段）
 * @param fileId 文件ID
 */
async function getFileDetail(
  fileId: string,
  options?: { skipErrorMessage?: boolean },
) {
  return requestClient.get<SystemFileManagerApi.FileItem>(
    `/api/core/file_manager/${fileId}`,
    { skipErrorMessage: options?.skipErrorMessage },
  );
}

/**
 * 通过多个文件ID批量获取文件信息
 * @param fileIds 文件ID数组
 * @param formContext 表单业务上下文（有则跟随表单数据权限读取元数据）
 * @returns 所有文件信息的数组
 */
async function getFilesInfo(
  fileIds: string[],
  formContext?: { formCode: string; pk: string },
) {
  if (!fileIds || fileIds.length === 0) {
    return [];
  }

  if (formContext?.formCode && formContext?.pk) {
    const { getFormRecordFilesInfoApi } = await import(
      '#/api/online-dev/form-data-api'
    );
    return getFormRecordFilesInfoApi(formContext, fileIds);
  }

  // 使用Promise.all并行请求所有文件信息
  const promises = fileIds.map((fileId) => getFileInfo(fileId));

  try {
    return await Promise.all(promises);
  } catch (error) {
    console.error('批量获取文件信息失败:', error);
    throw error; // 可以根据需要处理错误，这里选择抛出以便上层处理
  }
}

/**
 * 通过API客户端获取文件代理数据（返回blob数据）
 * @param fileId 文件ID
 * @param download 是否下载
 */
async function getFileProxy(fileId: string, download = false) {
  return requestClient.get(`/api/core/file_manager/proxy/${fileId}`, {
    params: download ? { download: true } : undefined,
    responseType: 'blob',
  });
}

/**
 * 获取公开文件的URL（无需认证）
 * 公开文件可以直接通过URL访问，不需要临时令牌
 * @param fileId 文件ID
 */
function getPublicFileUrl(fileId: string): string {
  return `/basic-api/api/core/file_manager/stream/${fileId}`;
}

/**
 * 设置文件的公开状态
 * @param fileId 文件ID
 * @param isPublic 是否公开
 */
async function setFilePublic(fileId: string, isPublic: boolean): Promise<any> {
  return requestClient.put(`/api/core/file_manager/${fileId}/public`, null, {
    params: { isPublic },
  });
}

// ==================== 分享链接 API ====================

function normalizeShareLink(raw: any): SystemFileManagerApi.FileShareLink {
  return {
    id: raw?.id,
    token: raw?.token,
    fileId: raw?.fileId || raw?.file_id,
    sharePath: raw?.sharePath || raw?.share_path || `/file-share/${raw?.token}`,
    hasPassword: Boolean(raw?.hasPassword ?? raw?.has_password),
    password: raw?.password,
    expiresAt: raw?.expiresAt ?? raw?.expires_at ?? null,
    maxAccessCount: raw?.maxAccessCount ?? raw?.max_access_count ?? null,
    accessCount: Number(raw?.accessCount ?? raw?.access_count ?? 0),
    revoked: Boolean(raw?.revoked),
    status: (raw?.status || 'active') as SystemFileManagerApi.ShareLinkStatus,
    createdBy: raw?.createdBy ?? raw?.created_by ?? null,
    createdAt: raw?.createdAt ?? raw?.created_at ?? null,
  };
}

async function listFileShareLinks(
  fileId: string,
): Promise<SystemFileManagerApi.FileShareLink[]> {
  const res: any = await requestClient.get(
    `/api/core/file_manager/${fileId}/share-links`,
    { skipErrorMessage: true },
  );
  const data = res?.data ?? res;
  const items = Array.isArray(data?.items) ? data.items : Array.isArray(data) ? data : [];
  return items.map(normalizeShareLink);
}

async function createFileShareLink(
  fileId: string,
  data: SystemFileManagerApi.CreateShareLinkParams,
): Promise<SystemFileManagerApi.FileShareLink> {
  const res: any = await requestClient.post(
    `/api/core/file_manager/${fileId}/share-links`,
    {
      password: data.password,
      expiresIn: data.expiresIn,
      expiresAt: data.expiresAt,
      maxAccessCount: data.maxAccessCount,
    },
    { skipErrorMessage: true },
  );
  return normalizeShareLink(res?.data ?? res);
}

async function revokeFileShareLink(
  fileId: string,
  linkId: string,
): Promise<void> {
  await requestClient.delete(
    `/api/core/file_manager/${fileId}/share-links/${linkId}`,
    { skipErrorMessage: true },
  );
}

const sharePublicRequestConfig = {
  skipTokenRefresh: true,
  skipErrorMessage: true,
} as const;

function normalizeShareRootType(raw: any): SystemFileManagerApi.ShareRootType {
  // 仅认 rootType，避免误用其它字段的 type
  const value = raw?.rootType || raw?.root_type;
  return value === 'folder' ? 'folder' : 'file';
}

async function getFileShareMeta(
  token: string,
): Promise<SystemFileManagerApi.ShareLinkMeta> {
  const res: any = await requestClient.get(
    `/api/core/file-public/${token}`,
    sharePublicRequestConfig,
  );
  const raw = res?.data ?? res;
  return {
    token: raw?.token,
    fileId: raw?.fileId || raw?.file_id,
    rootType: normalizeShareRootType(raw),
    name: raw?.name,
    fileExt: raw?.fileExt ?? raw?.file_ext,
    mimeType: raw?.mimeType ?? raw?.mime_type,
    fileSize: Number(raw?.fileSize ?? raw?.file_size ?? 0),
    needPassword: Boolean(raw?.needPassword ?? raw?.need_password),
    expiresAt: raw?.expiresAt ?? raw?.expires_at ?? null,
    status: (raw?.status || 'active') as SystemFileManagerApi.ShareLinkStatus,
  };
}

async function unlockFileShare(
  token: string,
  password?: string,
): Promise<SystemFileManagerApi.ShareLinkUnlockResult> {
  const res: any = await requestClient.post(
    `/api/core/file-public/${token}/unlock`,
    { password },
    sharePublicRequestConfig,
  );
  const raw = res?.data ?? res;
  return {
    accessToken: raw?.accessToken || raw?.access_token,
    fileId: raw?.fileId || raw?.file_id,
    rootType: normalizeShareRootType(raw),
    expiresAt: raw?.expiresAt ?? raw?.expires_at ?? null,
    name: raw?.name,
    fileExt: raw?.fileExt ?? raw?.file_ext,
    mimeType: raw?.mimeType ?? raw?.mime_type,
    fileSize: Number(raw?.fileSize ?? raw?.file_size ?? 0),
    streamPath: raw?.streamPath || raw?.stream_path || null,
    downloadPath: raw?.downloadPath || raw?.download_path || null,
    childrenPath: raw?.childrenPath || raw?.children_path || null,
  };
}

async function listFileShareChildren(
  token: string,
  accessToken: string,
  parentId?: string,
): Promise<SystemFileManagerApi.ShareLinkChildrenResult> {
  const res: any = await requestClient.get(
    `/api/core/file-public/${token}/children`,
    {
      ...sharePublicRequestConfig,
      params: {
        accessToken,
        parentId: parentId || undefined,
      },
    },
  );
  const raw = res?.data ?? res;
  const breadcrumb = Array.isArray(raw?.breadcrumb)
    ? raw.breadcrumb.map((c: any) => ({
        id: c?.id,
        name: c?.name,
        isRoot: Boolean(c?.isRoot ?? c?.is_root),
      }))
    : [];
  const items = Array.isArray(raw?.items)
    ? raw.items.map((item: any) => ({
        id: item?.id,
        name: item?.name,
        type: item?.type === 'folder' ? 'folder' : 'file',
        fileExt: item?.fileExt ?? item?.file_ext,
        mimeType: item?.mimeType ?? item?.mime_type,
        fileSize: Number(item?.fileSize ?? item?.file_size ?? 0),
        updatedAt: item?.updatedAt ?? item?.updated_at ?? null,
      }))
    : [];
  return {
    rootId: raw?.rootId || raw?.root_id,
    rootName: raw?.rootName || raw?.root_name,
    parentId: raw?.parentId || raw?.parent_id,
    breadcrumb,
    items,
    total: Number(raw?.total ?? items.length),
    truncated: Boolean(raw?.truncated),
  };
}

// ==================== 回收站 API ====================

async function getTrashList(params?: { page?: number; pageSize?: number }) {
  return requestClient.get<SystemFileManagerApi.FileListResult>(
    '/api/core/file_manager/trash',
    { params },
  );
}

async function restoreTrashItems(ids: string[]) {
  return requestClient.post('/api/core/file_manager/trash/restore', { ids });
}

async function purgeTrashItems(ids: string[]) {
  return requestClient.post('/api/core/file_manager/trash/purge', { ids });
}

async function emptyTrash() {
  return requestClient.post('/api/core/file_manager/trash/empty');
}

// ==================== 分片上传 API ====================

async function initChunkUpload(
  data: SystemFileManagerApi.InitChunkUploadParams,
) {
  return requestClient.post<SystemFileManagerApi.InitChunkUploadResult>(
    '/api/core/file_manager/chunk/init',
    data,
  );
}

async function uploadChunk(params: {
  uploadId: string;
  chunkIndex: number;
  chunk: Blob;
}) {
  // 后端字段名为 chunk（非 file），需手动组装 FormData
  const formData = new FormData();
  formData.append('uploadId', params.uploadId);
  formData.append('chunkIndex', String(params.chunkIndex));
  formData.append('chunk', params.chunk);
  return requestClient.post('/api/core/file_manager/chunk/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
}

async function getChunkUploadStatus(uploadId: string) {
  return requestClient.get<SystemFileManagerApi.ChunkUploadStatus>(
    '/api/core/file_manager/chunk/status',
    { params: { uploadId } },
  );
}

async function mergeChunks(uploadId: string) {
  return requestClient.post('/api/core/file_manager/chunk/merge', { uploadId });
}

async function cancelChunkUpload(uploadId: string) {
  return requestClient.delete('/api/core/file_manager/chunk/cancel', {
    params: { uploadId },
  });
}

// ==================== 版本历史 / 活动日志 ====================

export interface FileVersionItem {
  changeSummary?: null | string;
  createdAt?: string;
  fileExt?: null | string;
  fileId: string;
  id: string;
  md5?: null | string;
  mimeType?: null | string;
  name: string;
  operatorId?: null | string;
  operatorName?: string;
  size: number;
  source: string;
  version: number;
}

export interface FileActivityItem {
  action: string;
  comment?: string;
  createdAt?: string;
  extraData?: Record<string, any>;
  fileId: string;
  id: string;
  ipAddress?: string;
  operatorId?: null | string;
  operatorName?: string;
}

async function getFileVersions(
  fileId: string,
  params?: { page?: number; pageSize?: number },
) {
  return requestClient.get<{ items: FileVersionItem[]; total: number }>(
    `/api/core/file_manager/${fileId}/versions`,
    { params },
  );
}

async function rollbackFileVersion(fileId: string, version: number) {
  return requestClient.post(
    `/api/core/file_manager/${fileId}/versions/${version}/rollback`,
  );
}

async function downloadFileVersion(
  fileId: string,
  version: number,
  fileName: string = 'download',
) {
  const blob = await requestClient.download<Blob>(
    `/api/core/file_manager/${fileId}/versions/${version}/download`,
  );
  // 错误响应常被当成 JSON Blob，避免误下“坏文件”
  if (blob.type && blob.type.includes('application/json')) {
    const text = await blob.text();
    let message = 'download failed';
    try {
      const parsed = JSON.parse(text);
      message = parsed.detail || parsed.message || message;
    } catch {
      // ignore
    }
    throw new Error(message);
  }
  const objectUrl = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = objectUrl;
  link.download = fileName;
  document.body.append(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(objectUrl);
}

async function getFileActivities(
  fileId: string,
  params?: { page?: number; pageSize?: number },
) {
  return requestClient.get<{ items: FileActivityItem[]; total: number }>(
    `/api/core/file_manager/${fileId}/activities`,
    { params },
  );
}

export interface FileAccessResult {
  canEdit: boolean;
  canManageCollaborators: boolean;
  canView: boolean;
  permission?: null | string;
}

async function getFileAccess(fileId: string) {
  return requestClient.get<FileAccessResult>(
    `/api/core/file_manager/${fileId}/access`,
    { skipErrorMessage: true },
  );
}

async function getSharedFileList(params?: SystemFileManagerApi.FileListParams) {
  return requestClient.get<SystemFileManagerApi.FileListResult>(
    '/api/core/file_manager/shared',
    { params },
  );
}

async function saveFileContent(
  fileId: string,
  data: { content: string; expectedMd5?: string },
) {
  return requestClient.put(`/api/core/file_manager/${fileId}/content`, data, {
    skipErrorMessage: true,
  });
}

// ==================== OnlyOffice API ====================

export interface OnlyOfficeStatus {
  enabled: boolean;
  dsPublicUrl: string;
}

export interface OnlyOfficeConfigResult {
  canEdit: boolean;
  canManageCollaborators: boolean;
  config: Record<string, any>;
  documentType?: string;
  dsPublicUrl: string;
  mode: 'edit' | 'view';
}

export type FileCollabPermission = 'edit' | 'manage' | 'view';
export type FileCollabSubjectType = 'dept' | 'user';

export interface FileCollaborator {
  fileId: string;
  id: string;
  name?: string;
  permission: FileCollabPermission;
  subjectId: string;
  subjectType: FileCollabSubjectType;
  /** 兼容：subjectType=user 时等于 subjectId */
  userId?: string;
  username?: string;
}

export interface MyOfficePermission {
  canEdit: boolean;
  canManageCollaborators: boolean;
  canView: boolean;
  permission?: null | string;
}

async function getOnlyOfficeStatus() {
  return requestClient.get<OnlyOfficeStatus>(
    '/api/core/file_manager/onlyoffice/status',
  );
}

async function getOnlyOfficeConfig(
  fileId: string,
  params?: { lang?: string; mode?: 'edit' | 'view'; theme?: 'dark' | 'light' },
) {
  return requestClient.get<OnlyOfficeConfigResult>(
    `/api/core/file_manager/onlyoffice/config/${fileId}`,
    { params },
  );
}

/** 分享页：查询 OnlyOffice 是否可用（无需登录） */
async function getShareOnlyOfficeStatus() {
  return requestClient.get<OnlyOfficeStatus>(
    '/api/core/file-public/onlyoffice/status',
    sharePublicRequestConfig,
  );
}

/** 分享页：获取 OnlyOffice 只读配置（无需登录） */
async function getShareOnlyOfficeConfig(
  shareToken: string,
  accessToken: string,
  params?: {
    fileId?: string;
    lang?: string;
    theme?: 'dark' | 'light';
  },
) {
  return requestClient.get<OnlyOfficeConfigResult>(
    `/api/core/file-public/${shareToken}/onlyoffice/config`,
    {
      ...sharePublicRequestConfig,
      params: {
        accessToken,
        fileId: params?.fileId || undefined,
        lang: params?.lang,
        theme: params?.theme,
      },
    },
  );
}

async function getMyOfficePermission(fileId: string) {
  return requestClient.get<MyOfficePermission>(
    `/api/core/file_manager/files/${fileId}/collaborators/me`,
  );
}

async function listFileCollaborators(
  fileId: string,
  options?: { skipErrorMessage?: boolean },
) {
  return requestClient.get<FileCollaborator[]>(
    `/api/core/file_manager/files/${fileId}/collaborators`,
    options,
  );
}

async function addFileCollaborator(
  fileId: string,
  data: {
    permission: FileCollabPermission;
    subjectId?: string;
    subjectType?: FileCollabSubjectType;
    userId?: string;
  },
) {
  return requestClient.post<FileCollaborator>(
    `/api/core/file_manager/files/${fileId}/collaborators`,
    data,
  );
}

async function updateFileCollaborator(
  fileId: string,
  collabId: string,
  data: { permission: FileCollabPermission },
) {
  return requestClient.put<FileCollaborator>(
    `/api/core/file_manager/files/${fileId}/collaborators/${collabId}`,
    data,
  );
}

async function removeFileCollaborator(fileId: string, collabId: string) {
  return requestClient.delete(
    `/api/core/file_manager/files/${fileId}/collaborators/${collabId}`,
  );
}

// ==================== 签名令牌相关 API ====================

export interface SignatureTokenResponse {
  token: string;
  callback_key: string;
  expired_at: string;
}

export interface SignatureStatusResponse {
  status: 'completed' | 'expired' | 'not_found' | 'pending';
  message: string;
  file_id?: string;
}

/**
 * 创建签名令牌（用于手机扫码签名）
 */
export async function createSignatureToken(
  source: string = 'form',
  expireMinutes: number = 30,
): Promise<SignatureTokenResponse> {
  const formData = new FormData();
  formData.append('source', source);
  formData.append('expire_minutes', String(expireMinutes));
  return requestClient.post('/api/core/file_manager/signature/token', formData);
}

/**
 * 检查签名状态（用于前端轮询）
 */
export async function checkSignatureStatus(
  callbackKey: string,
): Promise<SignatureStatusResponse> {
  return requestClient.get(
    `/api/core/file_manager/signature/status/${callbackKey}`,
  );
}

/**
 * 获取签名令牌信息（移动端使用，无需登录）
 */
export async function getSignatureTokenInfo(token: string): Promise<{
  expired_at: string;
  source: string;
  token: string;
}> {
  return requestClient.get(`/api/core/file_manager/signature/info/${token}`);
}

/**
 * 上传签名图片并完成签名（移动端使用，无需登录）
 */
export async function uploadSignatureImage(
  token: string,
  file: File,
): Promise<{ file_id: string; message: string; success: boolean }> {
  return requestClient.upload(
    `/api/core/file_manager/signature/upload/${token}`,
    { file },
  );
}

/**
 * 完成签名（移动端使用）
 */
export async function completeSignature(
  token: string,
  signatureFileId: string,
): Promise<{ file_id: string; message: string; success: boolean }> {
  const formData = new FormData();
  formData.append('signature_file_id', signatureFileId);
  return requestClient.post(
    `/api/core/file_manager/signature/complete/${token}`,
    formData,
  );
}

/**
 * Markdown 编辑器导出 PDF（服务端生成，对齐 zq-md 纸张/边距）
 */
async function exportMarkdownPdf(
  html: string,
  title: string,
  settings: {
    paperSize: string;
    orientation: string;
    margins?: string;
    marginTop: number;
    marginBottom: number;
    marginLeft: number;
    marginRight: number;
    tableSplitAcrossPages?: boolean;
    tableRepeatHeader?: boolean;
    fontFamily?: string;
  },
) {
  return requestClient.post<Blob>(
    '/api/core/file_manager/export/markdown-pdf',
    { html, title, settings },
    { responseType: 'blob', timeout: 120_000, skipErrorMessage: true },
  );
}

export {
  addFileCollaborator,
  batchDelete,
  cancelChunkUpload,
  checkFileName,
  clearRecentOpened,
  createAccessToken,
  createFileShareLink,
  createFolder,
  deleteItem,
  emptyTrash,
  exportMarkdownPdf,
  getBatchFileUrls,
  getChunkUploadStatus,
  getDownloadUrl,
  getFileAccess,
  getFileActivities,
  getFileDetail,
  getFileInfo,
  getFileList,
  getSharedFileList,
  getFileProxy,
  getFileProxyUrl,
  getFilesInfo,
  getFileShareMeta,
  listFileShareChildren,
  getFileStream,
  getFileStreamUrl,
  getFileStreamUrlWithToken,
  getFileUrlById,
  getFileUrlWithToken,
  downloadFileVersion,
  getFileVersions,
  getFolderTree,
  getMyOfficePermission,
  getOnlyOfficeConfig,
  getOnlyOfficeStatus,
  getShareOnlyOfficeConfig,
  getShareOnlyOfficeStatus,
  getPublicFileUrl,
  getLibraryFiles,
  getRecentFiles,
  getRecentImages,
  getRecentOpened,
  getStorageConfig,
  getTrashList,
  initChunkUpload,
  listFileCollaborators,
  listFileShareLinks,
  mergeChunks,
  moveItems,
  purgeTrashItems,
  recordRecentOpened,
  removeFileCollaborator,
  removeRecentOpened,
  renameItem,
  restoreTrashItems,
  revokeAccessToken,
  revokeFileShareLink,
  rollbackFileVersion,
  saveFileContent,
  searchFiles,
  setFilePublic,
  unlockFileShare,
  updateFileCollaborator,
  updateStorageConfig,
  uploadChunk,
  uploadFile,
};
