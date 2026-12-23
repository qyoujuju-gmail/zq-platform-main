/**
 * 文件URL管理 Composable
 * 用于管理文件的临时访问URL，支持缓存和自动刷新
 *
 * 支持两种访问模式：
 * - 私有文件：需要临时访问令牌，URL会自动缓存
 * - 公开文件：直接返回URL，无需认证
 */
import { ref, watch } from 'vue'
import { getFileUrlWithTokenApi, getPublicFileUrl, getFileStreamUrlWithToken } from '../api/file'
import { config } from '../utils/config'

// 全局URL缓存（临时令牌URL）
const urlCache = new Map()

// 默认过期时间（秒）
const DEFAULT_EXPIRES_IN = 3600

// 提前刷新时间（秒）- 在过期前5分钟刷新
const REFRESH_BEFORE = 300

/**
 * 清理过期的缓存
 */
function cleanupExpiredCache() {
  const now = Date.now()
  for (const [key, value] of urlCache.entries()) {
    if (value.expiresAt < now) {
      urlCache.delete(key)
    }
  }
}

/**
 * 获取公开文件的URL（无需认证，同步返回）
 * @param {string} fileId - 文件ID
 * @returns {string} 文件访问URL
 */
export function getFileUrlPublic(fileId) {
  if (!fileId) return ''
  return getPublicFileUrl(fileId)
}

/**
 * 获取文件的访问URL（带缓存）
 * @param {string} fileId - 文件ID
 * @param {number} [expiresIn=3600] - 过期时间（秒）
 * @returns {Promise<string>} 文件访问URL
 */
export async function getFileUrl(fileId, expiresIn = DEFAULT_EXPIRES_IN) {
  if (!fileId) return ''

  const now = Date.now()
  const cached = urlCache.get(fileId)

  // 检查缓存是否有效（提前5分钟刷新）
  if (cached && cached.expiresAt - REFRESH_BEFORE * 1000 > now) {
    return cached.url
  }

  try {
    const result = await getFileUrlWithTokenApi(fileId, expiresIn)
    // iOS 兼容：将 "yyyy-MM-dd HH:mm:ss" 格式转换为 "yyyy/MM/dd HH:mm:ss"
    const expiresAtStr = result.expiresAt.replace(/-/g, '/')
    const expiresAt = new Date(expiresAtStr).getTime()
    const url = `${config.BASE_URL}${result.url}`

    urlCache.set(fileId, { url, expiresAt })
    return url
  } catch (error) {
    console.error('获取文件URL失败:', error)
    // 如果有缓存，即使过期也返回
    if (cached) return cached.url
    return ''
  }
}

/**
 * 获取带 download=true 的文件下载 URL
 */
export async function getFileDownloadUrl(fileId, expiresIn = DEFAULT_EXPIRES_IN) {
  const url = await getFileUrl(fileId, expiresIn)
  if (!url) return ''
  return `${url}${url.includes('?') ? '&' : '?'}download=true`
}

/**
 * 批量获取文件URL
 * @param {string[]} fileIds - 文件ID数组
 * @param {number} [expiresIn=3600] - 过期时间（秒）
 * @returns {Promise<Map<string, string>>} 文件ID到URL的映射
 */
export async function getFileUrls(fileIds, expiresIn = DEFAULT_EXPIRES_IN) {
  const result = new Map()
  const promises = fileIds.map(async (fileId) => {
    const url = await getFileUrl(fileId, expiresIn)
    result.set(fileId, url)
  })

  await Promise.all(promises)
  return result
}

/**
 * 清除文件URL缓存
 * @param {string} [fileId] - 可选，指定文件ID；不传则清除所有缓存
 */
export function clearFileUrlCache(fileId) {
  if (fileId) {
    urlCache.delete(fileId)
  } else {
    urlCache.clear()
  }
}

/**
 * useFileUrl Composable
 * 用于在组件中响应式地获取文件URL
 *
 * @example
 * ```vue
 * <script setup>
 * import { useFileUrl } from '@/composables/useFileUrl'
 * const { url, loading, refresh } = useFileUrl(fileId)
 * </script>
 * <template>
 *   <image v-if="!loading" :src="url" />
 * </template>
 * ```
 *
 * @param {string|Function} fileId - 文件ID或返回文件ID的函数
 * @param {Object} [options] - 选项
 * @param {number} [options.expiresIn=3600] - 过期时间（秒）
 * @param {boolean} [options.immediate=true] - 是否立即加载
 * @returns {Object} { url, loading, error, refresh, load }
 */
export function useFileUrl(fileId, options = {}) {
  const { expiresIn = DEFAULT_EXPIRES_IN, immediate = true } = options

  const url = ref('')
  const loading = ref(false)
  const error = ref(null)

  const getFileIdValue = () => {
    if (typeof fileId === 'function') {
      return fileId()
    }
    return fileId
  }

  async function refresh() {
    const id = getFileIdValue()
    if (!id) {
      url.value = ''
      return
    }

    loading.value = true
    error.value = null

    try {
      // 清除缓存以强制刷新
      clearFileUrlCache(id)
      url.value = await getFileUrl(id, expiresIn)
    } catch (e) {
      error.value = e
      console.error('获取文件URL失败:', e)
    } finally {
      loading.value = false
    }
  }

  async function load() {
    const id = getFileIdValue()
    if (!id) {
      url.value = ''
      return
    }

    loading.value = true
    error.value = null

    try {
      url.value = await getFileUrl(id, expiresIn)
    } catch (e) {
      error.value = e
      console.error('获取文件URL失败:', e)
    } finally {
      loading.value = false
    }
  }

  // 监听 fileId 变化
  if (typeof fileId === 'function') {
    watch(fileId, (newId) => {
      if (newId) {
        load()
      } else {
        url.value = ''
      }
    })
  }

  // 立即加载
  if (immediate) {
    load()
  }

  return {
    url,
    loading,
    error,
    refresh,
    load,
  }
}

/**
 * useFileUrls Composable
 * 用于批量获取多个文件的URL
 *
 * @param {string[]|Function} fileIds - 文件ID数组或返回文件ID数组的函数
 * @param {Object} [options] - 选项
 * @param {number} [options.expiresIn=3600] - 过期时间（秒）
 * @param {boolean} [options.immediate=true] - 是否立即加载
 * @returns {Object} { urls, loading, error, refresh, load, getUrl }
 */
export function useFileUrls(fileIds, options = {}) {
  const { expiresIn = DEFAULT_EXPIRES_IN, immediate = true } = options

  const urls = ref(new Map())
  const loading = ref(false)
  const error = ref(null)

  const getFileIdsValue = () => {
    if (typeof fileIds === 'function') {
      return fileIds()
    }
    return fileIds
  }

  async function load() {
    const ids = getFileIdsValue()
    if (!ids || ids.length === 0) {
      urls.value = new Map()
      return
    }

    loading.value = true
    error.value = null

    try {
      urls.value = await getFileUrls(ids, expiresIn)
    } catch (e) {
      error.value = e
      console.error('批量获取文件URL失败:', e)
    } finally {
      loading.value = false
    }
  }

  async function refresh() {
    const ids = getFileIdsValue()
    ids.forEach((id) => clearFileUrlCache(id))
    await load()
  }

  // 监听 fileIds 变化
  if (typeof fileIds === 'function') {
    watch(fileIds, () => {
      load()
    })
  }

  // 立即加载
  if (immediate) {
    load()
  }

  /**
   * 获取单个文件的URL
   * @param {string} fileId - 文件ID
   * @returns {string} 文件URL
   */
  function getUrl(fileId) {
    return urls.value.get(fileId) || ''
  }

  return {
    urls,
    loading,
    error,
    refresh,
    load,
    getUrl,
  }
}

// 定期清理过期缓存（每5分钟）
setInterval(cleanupExpiredCache, 5 * 60 * 1000)

export default useFileUrl
