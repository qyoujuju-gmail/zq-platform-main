/**
 * 文件操作工具函数
 * 包含文件下载、图片预览、文件类型判断等功能
 */
import { getFileUrl } from '../composables/useFileUrl'
import { getPublicFileUrl } from '../api/file'

/**
 * 图片文件扩展名
 */
export const IMAGE_EXTENSIONS = ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp', 'svg', 'ico', 'heic', 'heif']

/**
 * 视频文件扩展名
 */
export const VIDEO_EXTENSIONS = ['mp4', 'mov', 'avi', 'wmv', 'flv', 'mkv', 'webm', 'm4v', '3gp']

/**
 * 音频文件扩展名
 */
export const AUDIO_EXTENSIONS = ['mp3', 'wav', 'aac', 'flac', 'ogg', 'wma', 'm4a']

/**
 * 文档文件扩展名
 */
export const DOCUMENT_EXTENSIONS = ['pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt', 'md', 'csv']

/**
 * 判断是否为图片文件
 * @param {string} filename - 文件名或扩展名
 * @returns {boolean}
 */
export function isImageFile(filename) {
  if (!filename) return false
  const ext = getFileExtension(filename).toLowerCase()
  return IMAGE_EXTENSIONS.includes(ext)
}

/**
 * 判断是否为视频文件
 * @param {string} filename - 文件名或扩展名
 * @returns {boolean}
 */
export function isVideoFile(filename) {
  if (!filename) return false
  const ext = getFileExtension(filename).toLowerCase()
  return VIDEO_EXTENSIONS.includes(ext)
}

/**
 * 判断是否为音频文件
 * @param {string} filename - 文件名或扩展名
 * @returns {boolean}
 */
export function isAudioFile(filename) {
  if (!filename) return false
  const ext = getFileExtension(filename).toLowerCase()
  return AUDIO_EXTENSIONS.includes(ext)
}

/**
 * 判断是否为文档文件
 * @param {string} filename - 文件名或扩展名
 * @returns {boolean}
 */
export function isDocumentFile(filename) {
  if (!filename) return false
  const ext = getFileExtension(filename).toLowerCase()
  return DOCUMENT_EXTENSIONS.includes(ext)
}

/**
 * 获取文件扩展名
 * @param {string} filename - 文件名
 * @returns {string} 扩展名（不含点）
 */
export function getFileExtension(filename) {
  if (!filename) return ''
  const lastDot = filename.lastIndexOf('.')
  if (lastDot === -1) return ''
  return filename.substring(lastDot + 1)
}

/**
 * 获取文件名（不含扩展名）
 * @param {string} filename - 文件名
 * @returns {string}
 */
export function getFileNameWithoutExtension(filename) {
  if (!filename) return ''
  const lastDot = filename.lastIndexOf('.')
  if (lastDot === -1) return filename
  return filename.substring(0, lastDot)
}

/**
 * 格式化文件大小
 * @param {number} bytes - 字节数
 * @param {number} [decimals=2] - 小数位数
 * @returns {string} 格式化后的大小
 */
export function formatFileSize(bytes, decimals = 2) {
  if (bytes === 0) return '0 B'
  if (!bytes) return ''

  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB', 'TB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))

  return parseFloat((bytes / Math.pow(k, i)).toFixed(decimals)) + ' ' + sizes[i]
}

/**
 * 预览图片
 * @param {Object} options - 选项
 * @param {string[]} options.urls - 图片URL数组
 * @param {number} [options.current=0] - 当前显示图片的索引
 * @param {boolean} [options.showMenu=true] - 是否显示长按菜单
 */
export function previewImages(options) {
  const { urls, current = 0, showMenu = true } = options

  if (!urls || urls.length === 0) {
    console.warn('previewImages: urls is empty')
    return
  }

  uni.previewImage({
    urls,
    current: typeof current === 'number' ? urls[current] : current,
    showMenu,
    fail: (err) => {
      console.error('预览图片失败:', err)
      uni.showToast({
        title: '预览失败',
        icon: 'none',
      })
    },
  })
}

/**
 * 通过文件ID预览图片
 * @param {Object} options - 选项
 * @param {string[]} options.fileIds - 文件ID数组
 * @param {number} [options.current=0] - 当前显示图片的索引
 * @param {boolean} [options.isPublic=false] - 是否为公开文件
 * @param {boolean} [options.showMenu=true] - 是否显示长按菜单
 */
export async function previewImagesByIds(options) {
  const { fileIds, current = 0, isPublic = false, showMenu = true } = options

  if (!fileIds || fileIds.length === 0) {
    console.warn('previewImagesByIds: fileIds is empty')
    return
  }

  try {
    uni.showLoading({ title: '加载中...', mask: true })

    let urls
    if (isPublic) {
      // 公开文件直接获取URL
      urls = fileIds.map((id) => getPublicFileUrl(id))
    } else {
      // 私有文件需要获取临时令牌URL
      const urlPromises = fileIds.map((id) => getFileUrl(id))
      urls = await Promise.all(urlPromises)
    }

    uni.hideLoading()

    previewImages({ urls, current, showMenu })
  } catch (error) {
    uni.hideLoading()
    console.error('获取图片URL失败:', error)
    uni.showToast({
      title: '加载失败',
      icon: 'none',
    })
  }
}

/**
 * 下载文件
 * @param {Object} options - 选项
 * @param {string} options.url - 文件URL
 * @param {string} [options.filename] - 保存的文件名
 * @param {Function} [options.onProgress] - 下载进度回调
 * @returns {Promise<string>} 下载后的本地文件路径
 */
export function downloadFile(options) {
  const { url, filename, onProgress } = options

  return new Promise((resolve, reject) => {
    const downloadTask = uni.downloadFile({
      url,
      success: (res) => {
        if (res.statusCode === 200) {
          resolve(res.tempFilePath)
        } else {
          reject(new Error(`Download failed: ${res.statusCode}`))
        }
      },
      fail: (err) => {
        reject(new Error(err.errMsg || 'Download failed'))
      },
    })

    // 监听下载进度
    if (onProgress && downloadTask) {
      downloadTask.onProgressUpdate((res) => {
        onProgress({
          progress: res.progress,
          totalBytesWritten: res.totalBytesWritten,
          totalBytesExpectedToWrite: res.totalBytesExpectedToWrite,
        })
      })
    }
  })
}

/**
 * 通过文件ID下载文件
 * @param {Object} options - 选项
 * @param {string} options.fileId - 文件ID
 * @param {string} [options.filename] - 保存的文件名
 * @param {boolean} [options.isPublic=false] - 是否为公开文件
 * @param {Function} [options.onProgress] - 下载进度回调
 * @returns {Promise<string>} 下载后的本地文件路径
 */
export async function downloadFileById(options) {
  const { fileId, filename, isPublic = false, onProgress } = options

  try {
    let url
    if (isPublic) {
      url = getPublicFileUrl(fileId)
    } else {
      url = await getFileUrl(fileId)
    }

    return await downloadFile({ url, filename, onProgress })
  } catch (error) {
    console.error('下载文件失败:', error)
    throw error
  }
}

/**
 * 保存图片到相册
 * @param {string} filePath - 图片文件路径（本地路径或临时路径）
 * @returns {Promise<void>}
 */
export function saveImageToAlbum(filePath) {
  return new Promise((resolve, reject) => {
    uni.saveImageToPhotosAlbum({
      filePath,
      success: () => {
        uni.showToast({
          title: '已保存到相册',
          icon: 'success',
        })
        resolve()
      },
      fail: (err) => {
        if (err.errMsg.includes('auth deny') || err.errMsg.includes('authorize')) {
          // 用户拒绝授权
          uni.showModal({
            title: '提示',
            content: '需要您授权保存图片到相册',
            confirmText: '去设置',
            success: (res) => {
              if (res.confirm) {
                uni.openSetting()
              }
            },
          })
        } else {
          uni.showToast({
            title: '保存失败',
            icon: 'none',
          })
        }
        reject(new Error(err.errMsg || 'Save failed'))
      },
    })
  })
}

/**
 * 通过URL保存图片到相册
 * @param {string} url - 图片URL
 * @returns {Promise<void>}
 */
export async function saveImageToAlbumByUrl(url) {
  try {
    uni.showLoading({ title: '保存中...', mask: true })

    // 先下载图片
    const tempFilePath = await downloadFile({ url })

    uni.hideLoading()

    // 保存到相册
    await saveImageToAlbum(tempFilePath)
  } catch (error) {
    uni.hideLoading()
    console.error('保存图片失败:', error)
    throw error
  }
}

/**
 * 通过文件ID保存图片到相册
 * @param {string} fileId - 文件ID
 * @param {boolean} [isPublic=false] - 是否为公开文件
 * @returns {Promise<void>}
 */
export async function saveImageToAlbumById(fileId, isPublic = false) {
  try {
    let url
    if (isPublic) {
      url = getPublicFileUrl(fileId)
    } else {
      url = await getFileUrl(fileId)
    }

    await saveImageToAlbumByUrl(url)
  } catch (error) {
    console.error('保存图片失败:', error)
    throw error
  }
}

/**
 * 打开文档（PDF、Word、Excel等）
 * @param {string} filePath - 文件路径
 * @param {string} [fileType] - 文件类型，如 'pdf'、'doc' 等
 * @returns {Promise<void>}
 */
export function openDocument(filePath, fileType) {
  return new Promise((resolve, reject) => {
    uni.openDocument({
      filePath,
      fileType,
      showMenu: true,
      success: () => {
        resolve()
      },
      fail: (err) => {
        uni.showToast({
          title: '打开失败',
          icon: 'none',
        })
        reject(new Error(err.errMsg || 'Open document failed'))
      },
    })
  })
}

/**
 * 通过URL打开文档
 * @param {string} url - 文档URL
 * @param {string} [fileType] - 文件类型
 * @returns {Promise<void>}
 */
export async function openDocumentByUrl(url, fileType) {
  try {
    uni.showLoading({ title: '加载中...', mask: true })

    // 先下载文档
    const tempFilePath = await downloadFile({ url })

    uni.hideLoading()

    // 打开文档
    await openDocument(tempFilePath, fileType)
  } catch (error) {
    uni.hideLoading()
    console.error('打开文档失败:', error)
    throw error
  }
}

/**
 * 通过文件ID打开文档
 * @param {string} fileId - 文件ID
 * @param {string} [fileType] - 文件类型
 * @param {boolean} [isPublic=false] - 是否为公开文件
 * @returns {Promise<void>}
 */
export async function openDocumentById(fileId, fileType, isPublic = false) {
  try {
    let url
    if (isPublic) {
      url = getPublicFileUrl(fileId)
    } else {
      url = await getFileUrl(fileId)
    }

    await openDocumentByUrl(url, fileType)
  } catch (error) {
    console.error('打开文档失败:', error)
    throw error
  }
}

/**
 * 复制文件链接到剪贴板
 * @param {string} url - 文件URL
 */
export function copyFileLink(url) {
  uni.setClipboardData({
    data: url,
    success: () => {
      uni.showToast({
        title: '链接已复制',
        icon: 'success',
      })
    },
    fail: () => {
      uni.showToast({
        title: '复制失败',
        icon: 'none',
      })
    },
  })
}

/**
 * 分享文件
 * @param {Object} options - 选项
 * @param {string} options.filePath - 文件路径
 * @param {string} [options.title] - 分享标题
 */
export function shareFile(options) {
  const { filePath, title = '' } = options

  // #ifdef MP-WEIXIN
  wx.shareFileMessage({
    filePath,
    fileName: title,
    success: () => {
      uni.showToast({
        title: '分享成功',
        icon: 'success',
      })
    },
    fail: (err) => {
      if (!err.errMsg.includes('cancel')) {
        uni.showToast({
          title: '分享失败',
          icon: 'none',
        })
      }
    },
  })
  // #endif

  // #ifndef MP-WEIXIN
  uni.showToast({
    title: '当前平台不支持分享文件',
    icon: 'none',
  })
  // #endif
}
