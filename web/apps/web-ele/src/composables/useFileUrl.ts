/**
 * 文件URL管理 Composable
 * 用于管理文件的临时访问URL，支持缓存和自动刷新
 *
 * 支持两种访问模式：
 * - 私有文件：需要临时访问令牌，URL会自动缓存和刷新
 * - 公开文件：直接返回URL，无需认证
 * - 表单业务上下文：跟随 form:view 签发令牌（FormFileContext）
 */
import { ref, watch } from 'vue';

import {
  getFileUrlWithToken,
  getPublicFileUrl,
  recordRecentOpened,
} from '#/api/core/file';
import type { FormFileContext } from '#/api/online-dev/form-data-api';

export type { FormFileContext };

// 全局URL缓存（临时令牌URL）
const urlCache = new Map<string, { expiresAt: number; url: string }>();

// 全局 Blob ObjectURL 缓存（图片等二进制内容，长期有效）
const blobCache = new Map<string, string>();

// 正在进行的请求去重（避免同一 fileId 并发重复请求）
const pendingRequests = new Map<string, Promise<string>>();

// 失败短时负缓存：避免 403/网络错误时组件重渲染反复打接口
const failedCache = new Map<string, number>();
const FAILED_CACHE_TTL_MS = 30_000;

// Blob 缓存最大条目数，防止内存无限增长
const BLOB_CACHE_MAX_SIZE = 500;

// 超过此大小不再缓存为 Blob（大文件预览直接用令牌 URL 流式访问）
const BLOB_CACHE_MAX_BYTES = 5 * 1024 * 1024;

// 默认过期时间（秒）
const DEFAULT_EXPIRES_IN = 3600;

// 提前刷新时间（秒）- 在过期前5分钟刷新
const REFRESH_BEFORE = 300;

function isFailedRecently(cacheKey: string): boolean {
  const until = failedCache.get(cacheKey);
  if (until == null) return false;
  if (until > Date.now()) return true;
  failedCache.delete(cacheKey);
  return false;
}

function markFailed(cacheKey: string) {
  failedCache.set(cacheKey, Date.now() + FAILED_CACHE_TTL_MS);
}

function clearFailed(cacheKey: string) {
  failedCache.delete(cacheKey);
}

function resolveCacheKey(fileId: string, formContext?: FormFileContext) {
  if (formContext?.formCode && formContext?.pk) {
    return `${formContext.formCode}:${formContext.pk}:${fileId}`;
  }
  return fileId;
}

/**
 * 清理过期的缓存
 */
function cleanupExpiredCache() {
  const now = Date.now();
  for (const [key, value] of urlCache.entries()) {
    if (value.expiresAt < now) {
      urlCache.delete(key);
    }
  }
}

/**
 * 获取公开文件的URL（无需认证，同步返回）
 * @param fileId 文件ID
 * @returns string 文件访问URL
 */
export function getFileUrlPublic(fileId: string): string {
  if (!fileId) return '';
  return getPublicFileUrl(fileId);
}

/**
 * 获取临时令牌URL（内部方法，不含 Blob 缓存）
 * 仅当缓存剩余有效期能覆盖本次请求的 expiresIn 时才复用，
 * 避免媒体预览申请 4h 令牌却命中此前 1h 缓存
 */
async function getTokenUrl(
  fileId: string,
  expiresIn: number = DEFAULT_EXPIRES_IN,
  formContext?: FormFileContext,
): Promise<string> {
  const cacheKey = resolveCacheKey(fileId, formContext);
  const now = Date.now();
  const cached = urlCache.get(cacheKey);
  const requiredExpiresAt = now + expiresIn * 1000 - REFRESH_BEFORE * 1000;

  if (cached && cached.expiresAt >= requiredExpiresAt) {
    return cached.url;
  }

  const result = await getFileUrlWithToken(fileId, expiresIn, formContext);
  // 以本地时间 + expiresIn 计算过期，避免后端 UTC 无时区字符串被 Date 误解析
  const expiresAt = Date.now() + expiresIn * 1000;
  const path = result?.url || '';
  if (!path) {
    throw new Error('empty file access url');
  }
  const url = path.startsWith('http')
    ? path
    : `/basic-api${path.startsWith('/') ? '' : '/'}${path}`;
  urlCache.set(cacheKey, { url, expiresAt });
  return url;
}

/**
 * 获取流式访问 URL（临时令牌 HTTP 地址，绝不转成 Blob）
 * 音视频预览必须用此方法，以便浏览器 Range 拖动进度条
 */
export async function getFileStreamUrl(
  fileId: string,
  expiresIn: number = DEFAULT_EXPIRES_IN,
  formContext?: FormFileContext,
): Promise<string> {
  if (!fileId) return '';
  return getTokenUrl(fileId, expiresIn, formContext);
}

/**
 * 获取带 download=true 的文件下载 URL（HTTP 地址，非 blob ObjectURL）
 * 大文件应直接用此 URL 触发浏览器下载，避免整文件进内存
 */
export async function getFileDownloadUrl(
  fileId: string,
  expiresIn: number = DEFAULT_EXPIRES_IN,
  formContext?: FormFileContext,
): Promise<string> {
  const tokenUrl = await getTokenUrl(fileId, expiresIn, formContext);
  if (!tokenUrl) return '';
  return `${tokenUrl}${tokenUrl.includes('?') ? '&' : '?'}download=true`;
}

/**
 * 触发浏览器下载文件（流式直链，支持大文件，不把文件读入 JS 内存）
 */
export async function downloadFileById(
  fileId: string,
  fileName: string = 'download',
  expiresIn: number = DEFAULT_EXPIRES_IN,
  formContext?: FormFileContext,
): Promise<void> {
  if (!fileId) return;

  const downloadUrl = await getFileDownloadUrl(fileId, expiresIn, formContext);
  if (!downloadUrl) {
    throw new Error('empty download url');
  }

  const link = document.createElement('a');
  link.href = downloadUrl;
  link.download = fileName || 'download';
  link.rel = 'noopener';
  // 同源代理下由后端 Content-Disposition: attachment 保证另存为
  document.body.append(link);
  link.click();
  link.remove();

  void recordRecentOpened(fileId).catch(() => {
    // ignore
  });
}

/**
 * 获取文件的访问URL（带 Blob 缓存 + 令牌URL缓存）
 *
 * 缓存策略：
 * 1. 如果 Blob 缓存命中（ObjectURL），直接返回，零网络请求
 * 2. 否则获取临时令牌URL，fetch 下载为 Blob，生成 ObjectURL 缓存
 * 3. 如果 fetch 失败，降级返回临时令牌URL
 * 4. 并发请求同一 fileId 会自动去重
 *
 * @param fileId 文件ID
 * @param expiresIn 过期时间（秒）
 * @param formContext 表单业务上下文
 * @returns Promise<string> 文件访问URL
 */
export async function getFileUrl(
  fileId: string,
  expiresIn: number = DEFAULT_EXPIRES_IN,
  formContext?: FormFileContext,
): Promise<string> {
  if (!fileId) return '';

  const cacheKey = resolveCacheKey(fileId, formContext);

  // 1. Blob 缓存命中，直接返回
  const blobUrl = blobCache.get(cacheKey);
  if (blobUrl) {
    return blobUrl;
  }

  // 1.5 近期失败：直接返回空，避免列表/卡片重渲染打爆接口
  if (isFailedRecently(cacheKey)) {
    return '';
  }

  // 2. 去重：如果已有相同 cacheKey 的请求在进行中，等待它完成
  const pending = pendingRequests.get(cacheKey);
  if (pending) {
    return pending;
  }

  // 3. 发起新请求
  const request = (async () => {
    try {
      const tokenUrl = await getTokenUrl(fileId, expiresIn, formContext);
      clearFailed(cacheKey);

      // 尝试 fetch 并缓存为 Blob ObjectURL（仅小文件，避免大文件撑爆内存）
      try {
        const response = await fetch(tokenUrl);
        if (response.ok) {
          const contentLength = Number(
            response.headers.get('content-length') || 0,
          );
          if (contentLength > BLOB_CACHE_MAX_BYTES) {
            return tokenUrl;
          }
          const blob = await response.blob();
          if (blob.size > BLOB_CACHE_MAX_BYTES) {
            return tokenUrl;
          }
          // 限制缓存大小：超出时清理最早的条目
          if (blobCache.size >= BLOB_CACHE_MAX_SIZE) {
            const firstKey = blobCache.keys().next().value;
            if (firstKey) {
              const oldUrl = blobCache.get(firstKey);
              if (oldUrl) URL.revokeObjectURL(oldUrl);
              blobCache.delete(firstKey);
            }
          }
          const objectUrl = URL.createObjectURL(blob);
          blobCache.set(cacheKey, objectUrl);
          return objectUrl;
        }
      } catch {
        // fetch 失败，降级返回令牌URL
      }

      return tokenUrl;
    } catch (error) {
      console.error('获取文件URL失败:', error);
      const cached = urlCache.get(cacheKey);
      if (cached) return cached.url;
      markFailed(cacheKey);
      return '';
    } finally {
      pendingRequests.delete(cacheKey);
    }
  })();

  pendingRequests.set(cacheKey, request);
  return request;
}

/**
 * 批量获取文件URL
 * @param fileIds 文件ID数组
 * @param expiresIn 过期时间（秒）
 * @param formContext 表单业务上下文
 * @returns Promise<Map<string, string>> 文件ID到URL的映射
 */
export async function getFileUrls(
  fileIds: string[],
  expiresIn: number = DEFAULT_EXPIRES_IN,
  formContext?: FormFileContext,
): Promise<Map<string, string>> {
  const result = new Map<string, string>();
  const promises = fileIds.map(async (fileId) => {
    const url = await getFileUrl(fileId, expiresIn, formContext);
    result.set(fileId, url);
  });

  await Promise.all(promises);
  return result;
}

/**
 * 清除文件URL缓存
 * @param fileId 可选，指定文件ID；不传则清除所有缓存
 * @param formContext 与写入缓存时一致的业务上下文；仅传 fileId 时清除该文件在所有上下文下的缓存
 */
export function clearFileUrlCache(
  fileId?: string,
  formContext?: FormFileContext,
) {
  if (fileId) {
    const keysToDelete: string[] = [];
    if (formContext?.formCode && formContext?.pk) {
      keysToDelete.push(resolveCacheKey(fileId, formContext));
    } else {
      // 无上下文：清除裸 key，以及所有 `*:fileId` 形式的业务上下文缓存
      for (const key of urlCache.keys()) {
        if (key === fileId || key.endsWith(`:${fileId}`)) {
          keysToDelete.push(key);
        }
      }
      for (const key of blobCache.keys()) {
        if (
          (key === fileId || key.endsWith(`:${fileId}`)) &&
          !keysToDelete.includes(key)
        ) {
          keysToDelete.push(key);
        }
      }
    }

    for (const cacheKey of keysToDelete) {
      urlCache.delete(cacheKey);
      clearFailed(cacheKey);
      const blobUrl = blobCache.get(cacheKey);
      if (blobUrl) {
        URL.revokeObjectURL(blobUrl);
        blobCache.delete(cacheKey);
      }
    }
  } else {
    urlCache.clear();
    failedCache.clear();
    for (const url of blobCache.values()) {
      URL.revokeObjectURL(url);
    }
    blobCache.clear();
  }
}

/**
 * useFileUrl Composable
 * 用于在组件中响应式地获取文件URL
 *
 * @example
 * ```vue
 * <script setup>
 * const { url, loading, refresh } = useFileUrl(fileId);
 * </script>
 * <template>
 *   <img v-if="!loading" :src="url" />
 * </template>
 * ```
 */
export function useFileUrl(
  fileId: (() => string | undefined) | string | undefined,
  options: {
    expiresIn?: number;
    formContext?: FormFileContext | (() => FormFileContext | undefined);
    immediate?: boolean;
  } = {},
) {
  const { expiresIn = DEFAULT_EXPIRES_IN, immediate = true } = options;

  const url = ref('');
  const loading = ref(false);
  const error = ref<Error | null>(null);

  const getFileIdValue = () => {
    if (typeof fileId === 'function') {
      return fileId();
    }
    return fileId;
  };

  const getFormContext = () => {
    if (typeof options.formContext === 'function') {
      return options.formContext();
    }
    return options.formContext;
  };

  async function refresh() {
    const id = getFileIdValue();
    if (!id) {
      url.value = '';
      return;
    }

    loading.value = true;
    error.value = null;

    try {
      const ctx = getFormContext();
      // 清除缓存以强制刷新
      clearFileUrlCache(id, ctx);
      url.value = await getFileUrl(id, expiresIn, ctx);
    } catch (error_) {
      error.value = error_ as Error;
      console.error('获取文件URL失败:', error_);
    } finally {
      loading.value = false;
    }
  }

  async function load() {
    const id = getFileIdValue();
    if (!id) {
      url.value = '';
      return;
    }

    loading.value = true;
    error.value = null;

    try {
      url.value = await getFileUrl(id, expiresIn, getFormContext());
    } catch (error_) {
      error.value = error_ as Error;
      console.error('获取文件URL失败:', error_);
    } finally {
      loading.value = false;
    }
  }

  // 监听fileId变化
  if (typeof fileId === 'function') {
    watch(fileId, (newId) => {
      if (newId) {
        load();
      } else {
        url.value = '';
      }
    });
  }

  // 业务上下文变化时重新拉取（避免先无后有导致仍用 ACL URL）
  if (typeof options.formContext === 'function') {
    watch(
      () => {
        const ctx = getFormContext();
        return ctx ? `${ctx.formCode}:${ctx.pk}` : '';
      },
      () => {
        const id = getFileIdValue();
        if (id) load();
      },
    );
  }

  // 立即加载
  if (immediate) {
    load();
  }

  return {
    url,
    loading,
    error,
    refresh,
    load,
  };
}

/**
 * useFileUrls Composable
 * 用于批量获取多个文件的URL
 */
export function useFileUrls(
  fileIds: (() => string[]) | string[],
  options: {
    expiresIn?: number;
    formContext?: FormFileContext | (() => FormFileContext | undefined);
    immediate?: boolean;
  } = {},
) {
  const { expiresIn = DEFAULT_EXPIRES_IN, immediate = true } = options;

  const urls = ref<Map<string, string>>(new Map());
  const loading = ref(false);
  const error = ref<Error | null>(null);

  const getFileIdsValue = () => {
    if (typeof fileIds === 'function') {
      return fileIds();
    }
    return fileIds;
  };

  const getFormContext = () => {
    if (typeof options.formContext === 'function') {
      return options.formContext();
    }
    return options.formContext;
  };

  async function load() {
    const ids = getFileIdsValue();
    if (!ids || ids.length === 0) {
      urls.value = new Map();
      return;
    }

    loading.value = true;
    error.value = null;

    try {
      urls.value = await getFileUrls(ids, expiresIn, getFormContext());
    } catch (error_) {
      error.value = error_ as Error;
      console.error('批量获取文件URL失败:', error_);
    } finally {
      loading.value = false;
    }
  }

  async function refresh() {
    const ids = getFileIdsValue();
    const ctx = getFormContext();
    ids.forEach((id) => clearFileUrlCache(id, ctx));
    await load();
  }

  // 监听fileIds变化
  if (typeof fileIds === 'function') {
    watch(fileIds, () => {
      load();
    });
  }

  if (typeof options.formContext === 'function') {
    watch(
      () => {
        const ctx = getFormContext();
        return ctx ? `${ctx.formCode}:${ctx.pk}` : '';
      },
      () => {
        load();
      },
    );
  }

  // 立即加载
  if (immediate) {
    load();
  }

  /**
   * 获取单个文件的URL
   */
  function getUrl(fileId: string): string {
    return urls.value.get(fileId) || '';
  }

  return {
    urls,
    loading,
    error,
    refresh,
    load,
    getUrl,
  };
}

// 定期清理过期缓存（每5分钟）
setInterval(cleanupExpiredCache, 5 * 60 * 1000);

export default useFileUrl;
