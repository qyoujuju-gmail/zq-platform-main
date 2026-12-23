import { ref } from 'vue'
import { getFileInfoApi } from '@/api/file'
import { parseListLikeValue } from '@/utils/parse-list-like-value'

/**
 * 列表页文件字段名称缓存（按文件 ID 批量解析）
 */
export function useFileNameCache() {
  const fileNameCache = ref({})
  const cacheVersion = ref(0)
  const pendingIds = new Set()

  function getCachedFileNames(value) {
    void cacheVersion.value
    const ids = parseListLikeValue(value)
    if (!ids.length) return ''
    return ids.map((id) => fileNameCache.value[id] || id).join(', ')
  }

  async function resolveFileName(id) {
    if (!id || fileNameCache.value[id]) {
      return fileNameCache.value[id]
    }
    if (pendingIds.has(id)) {
      return fileNameCache.value[id] || id
    }

    pendingIds.add(id)
    try {
      const info = await getFileInfoApi(id)
      fileNameCache.value[id] =
        info?.original_name || info?.name || info?.file_name || id
    } catch {
      fileNameCache.value[id] = id
    } finally {
      pendingIds.delete(id)
      cacheVersion.value++
    }
    return fileNameCache.value[id]
  }

  async function prefetchFileNamesForItems(items, columns) {
    const fileColumns = (columns || []).filter(
      (col) => col.originalComponent === 'file-selector' && col.field,
    )
    if (!fileColumns.length || !items?.length) return

    const ids = new Set()
    items.forEach((item) => {
      fileColumns.forEach((col) => {
        parseListLikeValue(item[col.field]).forEach((id) => ids.add(id))
      })
    })

    await Promise.all([...ids].map((id) => resolveFileName(id)))
  }

  return {
    getCachedFileNames,
    prefetchFileNamesForItems,
  }
}
