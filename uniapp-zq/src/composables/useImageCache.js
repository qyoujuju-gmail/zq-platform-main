/**
 * 图片本地缓存 Composable
 * 统一管理所有图片的本地缓存，支持下载、存储、过期清理
 * 支持平台：微信小程序、App、H5
 */
import { ref, watch, computed } from 'vue'

// 缓存配置
const IMAGE_CACHE_KEY = 'zq_image_cache'
const DEFAULT_CACHE_EXPIRE = 7 * 24 * 60 * 60 * 1000 // 默认7天过期
const MAX_CACHE_SIZE = 100 // 最大缓存数量

// 内存缓存（避免频繁读取 storage）
let memoryCacheMap = null

// #ifdef H5
// IndexedDB 配置
const DB_NAME = 'zq_image_cache_db'
const DB_VERSION = 1
const STORE_NAME = 'images'
let dbInstance = null

/**
 * 初始化 IndexedDB
 */
function initIndexedDB() {
  return new Promise((resolve, reject) => {
    if (dbInstance) {
      resolve(dbInstance)
      return
    }
    
    const request = indexedDB.open(DB_NAME, DB_VERSION)
    
    request.onerror = () => reject(request.error)
    request.onsuccess = () => {
      dbInstance = request.result
      resolve(dbInstance)
    }
    
    request.onupgradeneeded = (event) => {
      const db = event.target.result
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME)
      }
    }
  })
}

/**
 * 保存 Blob 到 IndexedDB
 */
async function saveToIndexedDB(key, blob) {
  const db = await initIndexedDB()
  return new Promise((resolve, reject) => {
    const transaction = db.transaction([STORE_NAME], 'readwrite')
    const store = transaction.objectStore(STORE_NAME)
    const request = store.put(blob, key)
    
    request.onsuccess = () => resolve()
    request.onerror = () => reject(request.error)
  })
}

/**
 * 从 IndexedDB 读取 Blob
 */
async function getFromIndexedDB(key) {
  const db = await initIndexedDB()
  return new Promise((resolve, reject) => {
    const transaction = db.transaction([STORE_NAME], 'readonly')
    const store = transaction.objectStore(STORE_NAME)
    const request = store.get(key)
    
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
}

/**
 * 从 IndexedDB 删除
 */
async function deleteFromIndexedDB(key) {
  try {
    const db = await initIndexedDB()
    return new Promise((resolve, reject) => {
      const transaction = db.transaction([STORE_NAME], 'readwrite')
      const store = transaction.objectStore(STORE_NAME)
      const request = store.delete(key)
      
      request.onsuccess = () => resolve()
      request.onerror = () => reject(request.error)
    })
  } catch (e) {
    // 忽略删除错误
  }
}
// #endif

/**
 * 获取缓存映射
 */
function getCacheMap() {
  if (memoryCacheMap) return memoryCacheMap
  
  try {
    const data = uni.getStorageSync(IMAGE_CACHE_KEY)
    memoryCacheMap = data ? JSON.parse(data) : {}
    return memoryCacheMap
  } catch (e) {
    memoryCacheMap = {}
    return memoryCacheMap
  }
}

/**
 * 保存缓存映射
 */
function saveCacheMap() {
  if (!memoryCacheMap) return
  
  try {
    uni.setStorageSync(IMAGE_CACHE_KEY, JSON.stringify(memoryCacheMap))
  } catch (e) {
    console.error('保存图片缓存失败:', e)
  }
}

/**
 * 清理过期缓存
 */
function cleanupExpiredCache(expireTime = DEFAULT_CACHE_EXPIRE) {
  const cacheMap = getCacheMap()
  const now = Date.now()
  let hasDeleted = false
  
  for (const key of Object.keys(cacheMap)) {
    if (now - cacheMap[key].timestamp > expireTime) {
      // 删除本地文件
      deleteLocalFile(cacheMap[key].localPath)
      delete cacheMap[key]
      hasDeleted = true
    }
  }
  
  if (hasDeleted) {
    saveCacheMap()
  }
}

/**
 * 限制缓存数量（LRU策略）
 */
function limitCacheSize() {
  const cacheMap = getCacheMap()
  const keys = Object.keys(cacheMap)
  
  if (keys.length <= MAX_CACHE_SIZE) return
  
  // 按时间戳排序，删除最旧的
  const sorted = keys.sort((a, b) => cacheMap[a].timestamp - cacheMap[b].timestamp)
  const toDelete = sorted.slice(0, keys.length - MAX_CACHE_SIZE)
  
  for (const key of toDelete) {
    deleteLocalFile(cacheMap[key].localPath)
    delete cacheMap[key]
  }
  
  saveCacheMap()
}

/**
 * 删除本地文件
 */
function deleteLocalFile(filePath) {
  if (!filePath) return
  
  // #ifdef MP-WEIXIN
  try {
    const fs = uni.getFileSystemManager()
    fs.unlinkSync(filePath)
  } catch (e) {
    // 文件可能不存在，忽略错误
  }
  // #endif
  
  // #ifdef APP-PLUS
  try {
    plus.io.resolveLocalFileSystemURL(filePath, (entry) => {
      entry.remove(() => {}, () => {})
    }, () => {})
  } catch (e) {
    // 文件可能不存在，忽略错误
  }
  // #endif
  
  // #ifdef H5
  // H5 平台的 IndexedDB 删除在 clearImageCache 中处理
  if (filePath.startsWith('indexeddb://')) {
    const key = filePath.replace('indexeddb://', '')
    deleteFromIndexedDB(key)
  }
  // #endif
}

/**
 * 检查本地文件是否存在
 */
function checkFileExists(filePath) {
  if (!filePath) return false
  
  // #ifdef MP-WEIXIN
  try {
    const fs = uni.getFileSystemManager()
    fs.accessSync(filePath)
    return true
  } catch (e) {
    return false
  }
  // #endif
  
  // #ifdef APP-PLUS
  try {
    const result = plus.io.resolveLocalFileSystemURL(filePath)
    return !!result
  } catch (e) {
    return false
  }
  // #endif
  
  // #ifdef H5
  // H5 平台的 IndexedDB 路径
  if (filePath.startsWith('indexeddb://')) {
    return true // IndexedDB 存在性在读取时检查
  }
  // 临时文件路径
  return true
  // #endif
}

/**
 * 获取缓存的本地路径
 * @param {string} cacheKey - 缓存键（通常是 fileId 或 URL 的 hash）
 * @param {number} expireTime - 过期时间（毫秒）
 * @returns {string|Promise<string>|null} 本地路径、Promise<ObjectURL> 或 null
 */
export function getCachedImagePath(cacheKey, expireTime = DEFAULT_CACHE_EXPIRE) {
  if (!cacheKey) return null
  
  const cacheMap = getCacheMap()
  const cached = cacheMap[cacheKey]
  
  if (!cached) return null
  
  // 检查是否过期
  if (Date.now() - cached.timestamp > expireTime) {
    deleteLocalFile(cached.localPath)
    delete cacheMap[cacheKey]
    saveCacheMap()
    return null
  }
  
  // 验证文件是否存在
  if (!checkFileExists(cached.localPath)) {
    delete cacheMap[cacheKey]
    saveCacheMap()
    return null
  }
  
  // 更新访问时间（LRU）
  cached.timestamp = Date.now()
  saveCacheMap()
  
  // #ifdef H5
  // H5 平台：从 IndexedDB 读取 Blob 并转换为 ObjectURL
  if (cached.localPath.startsWith('indexeddb://')) {
    return getFromIndexedDB(cacheKey).then(blob => {
      if (blob) {
        return URL.createObjectURL(blob)
      }
      return null
    }).catch(() => {
      delete cacheMap[cacheKey]
      saveCacheMap()
      return null
    })
  }
  // #endif
  
  return cached.localPath
}

/**
 * 保存图片到缓存
 * @param {string} cacheKey - 缓存键
 * @param {string} localPath - 本地路径
 */
export function setCachedImagePath(cacheKey, localPath) {
  if (!cacheKey || !localPath) return
  
  const cacheMap = getCacheMap()
  cacheMap[cacheKey] = {
    localPath,
    timestamp: Date.now()
  }
  
  saveCacheMap()
  limitCacheSize()
}

/**
 * 下载并缓存图片
 * @param {string} cacheKey - 缓存键
 * @param {string} remoteUrl - 远程 URL
 * @returns {Promise<string|null>} 本地路径或 null
 */
export async function downloadAndCacheImage(cacheKey, remoteUrl) {
  if (!cacheKey || !remoteUrl) return null
  
  try {
    const res = await new Promise((resolve, reject) => {
      uni.downloadFile({
        url: remoteUrl,
        success: resolve,
        fail: reject
      })
    })
    
    if (res.statusCode === 200 && res.tempFilePath) {
      // 保存到本地永久存储
      const savedPath = await saveToLocalStorage(cacheKey, res.tempFilePath, remoteUrl)
      setCachedImagePath(cacheKey, savedPath)
      return savedPath
    }
  } catch (e) {
    console.error('下载图片失败:', e)
  }
  
  return null
}

/**
 * 保存到本地永久存储
 */
async function saveToLocalStorage(cacheKey, tempFilePath, remoteUrl) {
  // 从 URL 提取扩展名
  let ext = 'png'
  const urlPath = remoteUrl.split('?')[0]
  const match = urlPath.match(/\.(\w+)$/)
  if (match) {
    ext = match[1]
  }
  
  // 生成安全的文件名
  const safeKey = cacheKey.replace(/[^a-zA-Z0-9]/g, '_')
  
  // #ifdef MP-WEIXIN
  try {
    const fs = uni.getFileSystemManager()
    const localPath = `${wx.env.USER_DATA_PATH}/img_${safeKey}.${ext}`
    
    await new Promise((resolve, reject) => {
      fs.saveFile({
        tempFilePath,
        filePath: localPath,
        success: resolve,
        fail: reject
      })
    })
    
    return localPath
  } catch (e) {
    console.error('微信小程序保存图片失败:', e)
    return tempFilePath
  }
  // #endif
  
  // #ifdef APP-PLUS
  try {
    const localPath = `_doc/img_cache/img_${safeKey}.${ext}`
    
    await new Promise((resolve, reject) => {
      plus.io.resolveLocalFileSystemURL(tempFilePath, (entry) => {
        // 确保缓存目录存在
        plus.io.resolveLocalFileSystemURL('_doc/', (docEntry) => {
          docEntry.getDirectory('img_cache', { create: true }, (cacheDir) => {
            entry.copyTo(cacheDir, `img_${safeKey}.${ext}`, 
              () => resolve(),
              (error) => reject(error)
            )
          }, reject)
        }, reject)
      }, reject)
    })
    
    return localPath
  } catch (e) {
    console.error('App 保存图片失败:', e)
    return tempFilePath
  }
  // #endif
  
  // #ifdef H5
  try {
    // H5 平台：将图片转为 Blob 存储到 IndexedDB
    const blob = await fetch(tempFilePath).then(r => r.blob())
    await saveToIndexedDB(cacheKey, blob)
    // 返回特殊标记，表示存储在 IndexedDB
    return `indexeddb://${cacheKey}`
  } catch (e) {
    console.error('H5 保存图片失败:', e)
    return tempFilePath
  }
  // #endif
}

/**
 * 清除指定缓存
 * @param {string} cacheKey - 缓存键
 */
export function clearImageCache(cacheKey) {
  if (!cacheKey) return
  
  const cacheMap = getCacheMap()
  if (cacheMap[cacheKey]) {
    deleteLocalFile(cacheMap[cacheKey].localPath)
    delete cacheMap[cacheKey]
    saveCacheMap()
  }
}

/**
 * 清除所有缓存
 */
export function clearAllImageCache() {
  const cacheMap = getCacheMap()
  
  for (const key of Object.keys(cacheMap)) {
    deleteLocalFile(cacheMap[key].localPath)
  }
  
  memoryCacheMap = {}
  saveCacheMap()
}

/**
 * 获取缓存统计信息
 */
export function getImageCacheStats() {
  const cacheMap = getCacheMap()
  return {
    count: Object.keys(cacheMap).length,
    maxSize: MAX_CACHE_SIZE
  }
}

/**
 * 异步获取缓存路径（统一处理所有平台）
 * @param {string} cacheKey - 缓存键
 * @param {number} expireTime - 过期时间
 * @returns {Promise<string|null>} 缓存路径或 null
 */
export async function getCachedImagePathAsync(cacheKey, expireTime = DEFAULT_CACHE_EXPIRE) {
  const result = getCachedImagePath(cacheKey, expireTime)
  
  // 如果返回的是 Promise（H5 平台），等待它
  if (result && typeof result.then === 'function') {
    return await result
  }
  
  return result
}

/**
 * useCachedImage Composable
 * 用于在组件中响应式地获取带缓存的图片 URL
 * 支持所有平台：微信小程序、App、H5
 * 
 * @example
 * ```vue
 * <script setup>
 * import { useCachedImage } from '@/composables/useImageCache'
 * import { useFileUrl } from '@/composables/useFileUrl'
 * 
 * const fileId = ref('xxx')
 * const { url: remoteUrl } = useFileUrl(() => fileId.value)
 * const { imageUrl, loading, error, refresh } = useCachedImage(
 *   () => fileId.value,
 *   () => remoteUrl.value
 * )
 * </script>
 * <template>
 *   <image :src="imageUrl" @error="handleError" />
 * </template>
 * ```
 * 
 * @param {string|Function} cacheKey - 缓存键或返回缓存键的函数（通常是 fileId）
 * @param {string|Function} remoteUrl - 远程 URL 或返回 URL 的函数
 * @param {Object} options - 选项
 * @param {number} options.expireTime - 过期时间（毫秒），默认 7 天
 * @param {boolean} options.immediate - 是否立即加载，默认 true
 * @returns {Object} { imageUrl, loading, error, refresh, clearCache }
 */
export function useCachedImage(cacheKey, remoteUrl, options = {}) {
  const { expireTime = DEFAULT_CACHE_EXPIRE, immediate = true } = options
  
  const imageUrl = ref('')
  const loading = ref(false)
  const error = ref(null)
  const usingCache = ref(false)
  
  const getCacheKeyValue = () => {
    return typeof cacheKey === 'function' ? cacheKey() : cacheKey
  }
  
  const getRemoteUrlValue = () => {
    return typeof remoteUrl === 'function' ? remoteUrl() : remoteUrl
  }
  
  async function load() {
    const key = getCacheKeyValue()
    const url = getRemoteUrlValue()
    
    if (!key || !url) {
      imageUrl.value = ''
      usingCache.value = false
      return
    }
    
    loading.value = true
    error.value = null
    
    try {
      // 1. 先检查本地缓存
      const cachedPath = await getCachedImagePathAsync(key, expireTime)
      if (cachedPath) {
        imageUrl.value = cachedPath
        usingCache.value = true
        loading.value = false
        return
      }
      
      // 2. 没有缓存，先使用远程 URL 显示
      imageUrl.value = url
      usingCache.value = false
      
      // 3. 后台下载并缓存（不阻塞显示）
      downloadAndCacheImage(key, url).then(savedPath => {
        if (savedPath && getCacheKeyValue() === key) {
          // 确保 key 没有变化
          imageUrl.value = savedPath
          usingCache.value = true
        }
      }).catch(e => {
        console.error('缓存图片失败:', e)
        // 缓存失败不影响显示，继续使用远程 URL
      })
    } catch (e) {
      error.value = e
      console.error('加载图片失败:', e)
    } finally {
      loading.value = false
    }
  }
  
  /**
   * 处理图片加载错误
   * 如果是缓存文件加载失败，清除缓存并回退到远程 URL
   */
  function handleError() {
    const key = getCacheKeyValue()
    const url = getRemoteUrlValue()
    
    if (usingCache.value && key) {
      // 缓存文件加载失败，清除缓存
      clearImageCache(key)
      usingCache.value = false
      
      // 回退到远程 URL
      if (url) {
        imageUrl.value = url
        return true // 表示已处理，不需要显示 fallback
      }
    }
    
    // 远程 URL 也失败，需要显示 fallback
    error.value = new Error('Image load failed')
    return false
  }
  
  /**
   * 刷新图片（清除缓存并重新加载）
   */
  async function refresh() {
    const key = getCacheKeyValue()
    if (key) {
      clearImageCache(key)
    }
    usingCache.value = false
    await load()
  }
  
  /**
   * 清除当前图片的缓存
   */
  function clearCache() {
    const key = getCacheKeyValue()
    if (key) {
      clearImageCache(key)
    }
    usingCache.value = false
  }
  
  // 监听 cacheKey 变化
  if (typeof cacheKey === 'function') {
    watch(cacheKey, (newKey, oldKey) => {
      if (newKey !== oldKey) {
        load()
      }
    })
  }
  
  // 监听 remoteUrl 变化
  if (typeof remoteUrl === 'function') {
    watch(remoteUrl, (newUrl, oldUrl) => {
      if (newUrl !== oldUrl && newUrl) {
        load()
      }
    })
  }
  
  // 立即加载
  if (immediate) {
    load()
  }
  
  return {
    imageUrl,
    loading,
    error,
    usingCache,
    load,
    refresh,
    clearCache,
    handleError
  }
}

/**
 * useImageCache Composable (兼容旧版 API)
 * @deprecated 请使用 useCachedImage
 */
export function useImageCache(cacheKey, remoteUrl, options = {}) {
  const result = useCachedImage(cacheKey, remoteUrl, options)
  return {
    localUrl: result.imageUrl,
    loading: result.loading,
    refresh: result.refresh,
    load: result.load
  }
}

// 启动时清理过期缓存
cleanupExpiredCache()

export default useImageCache
