/**
 * 文件管理 API
 */
import { get, post, put, del } from '../utils/request'
import { config } from '../utils/config'
import { getToken } from '../utils/storage'

/**
 * 获取文件列表
 * @param {Object} params - 查询参数
 * @param {string} [params.parent_id] - 父文件夹ID
 * @param {string} [params.type] - 类型 file/folder
 * @param {number} [params.page] - 页码
 * @param {number} [params.pageSize] - 每页数量
 */
export function getFileListApi(params) {
  return get('/api/core/file_manager', params)
}

/**
 * 获取文件夹树
 */
export function getFolderTreeApi() {
  return get('/api/core/file_manager/tree')
}

/**
 * 创建文件夹
 * @param {Object} data - { name, parent_id }
 */
export function createFolderApi(data) {
  return post('/api/core/file_manager/folder', data)
}

/**
 * 获取文件信息
 * @param {string} fileId - 文件ID
 */
export function getFileInfoApi(fileId) {
  return get(`/api/core/file_manager/file_info/${fileId}`)
}

/**
 * 获取文件访问URL（带临时令牌）
 * @param {string} fileId - 文件ID
 * @param {number} [expiresIn=3600] - 过期时间（秒）
 */
export function getFileUrlWithTokenApi(fileId, expiresIn = 3600) {
  return get(`/api/core/file_manager/access-token/url/${fileId}`, { expiresIn })
}

/**
 * 创建临时访问令牌
 * @param {Object} params - { fileId, expiresIn }
 */
export function createAccessTokenApi(params) {
  return post('/api/core/file_manager/access-token', params)
}

/**
 * 撤销临时访问令牌
 * @param {string} token - 令牌
 */
export function revokeAccessTokenApi(token) {
  return del(`/api/core/file_manager/access-token/${token}`)
}

/**
 * 重命名文件/文件夹
 * @param {string} id - 文件/文件夹ID
 * @param {Object} data - { name }
 */
export function renameItemApi(id, data) {
  return put(`/api/core/file_manager/${id}/rename`, data)
}

/**
 * 移动文件/文件夹
 * @param {Object} data - { source_ids, target_parent_id }
 */
export function moveItemsApi(data) {
  return put('/api/core/file_manager/move', data)
}

/**
 * 删除文件/文件夹
 * @param {string} id - 文件/文件夹ID
 */
export function deleteItemApi(id) {
  return del(`/api/core/file_manager/${id}`)
}

/**
 * 批量删除文件/文件夹
 * @param {Object} data - { ids: string[] }
 */
export function batchDeleteApi(data) {
  return post('/api/core/file_manager/batch/delete', data)
}

/**
 * 上传文件
 * @param {string} filePath - 本地文件路径
 * @param {Object} options - 上传选项
 * @param {string} [options.parentId] - 父文件夹ID
 * @param {boolean} [options.isPublic=false] - 是否公开
 * @param {string} [options.source] - 来源标识
 * @param {Function} [options.onProgress] - 进度回调
 * @returns {Promise}
 */
export function uploadFile(filePath, options = {}) {
  const { parentId, isPublic = false, source, onProgress } = options
  const token = getToken()

  return new Promise((resolve, reject) => {
    const formData = {}
    if (parentId) formData.parent_id = parentId
    if (isPublic) formData.is_public = 'true'
    if (source) formData.source = source

    const uploadTask = uni.uploadFile({
      url: `${config.BASE_URL}/api/core/file_manager/upload`,
      filePath,
      name: 'file',
      formData,
      header: {
        Authorization: token ? `Bearer ${token}` : '',
      },
      success: (res) => {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          try {
            const data = JSON.parse(res.data)
            resolve(data)
          } catch (e) {
            resolve(res.data)
          }
        } else {
          reject(new Error(`Upload failed: ${res.statusCode}`))
        }
      },
      fail: (err) => {
        reject(new Error(err.errMsg || 'Upload failed'))
      },
    })

    // 监听上传进度
    if (onProgress && uploadTask) {
      uploadTask.onProgressUpdate((res) => {
        onProgress({
          progress: res.progress,
          totalBytesSent: res.totalBytesSent,
          totalBytesExpectedToSend: res.totalBytesExpectedToSend,
        })
      })
    }
  })
}

/**
 * H5 专用文件上传（使用 File 对象）
 * @param {File} file - File 对象
 * @param {Object} options - 上传选项
 * @returns {Promise}
 */
export function uploadFileH5(file, options = {}) {
  const { parentId, isPublic = false, source, onProgress } = options
  const token = getToken()

  return new Promise((resolve, reject) => {
    const formData = new FormData()
    formData.append('file', file)
    if (parentId) formData.append('parent_id', parentId)
    if (isPublic) formData.append('is_public', 'true')
    if (source) formData.append('source', source)

    const xhr = new XMLHttpRequest()
    xhr.open('POST', `${config.BASE_URL}/api/core/file_manager/upload`)
    
    if (token) {
      xhr.setRequestHeader('Authorization', `Bearer ${token}`)
    }

    // 进度监听
    if (onProgress) {
      xhr.upload.onprogress = (e) => {
        if (e.lengthComputable) {
          onProgress({
            progress: Math.round((e.loaded / e.total) * 100),
            totalBytesSent: e.loaded,
            totalBytesExpectedToSend: e.total,
          })
        }
      }
    }

    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          const data = JSON.parse(xhr.responseText)
          resolve(data)
        } catch (e) {
          resolve(xhr.responseText)
        }
      } else {
        reject(new Error(`Upload failed: ${xhr.status}`))
      }
    }

    xhr.onerror = () => {
      reject(new Error('Upload failed: Network error'))
    }

    xhr.send(formData)
  })
}

/**
 * 选择并上传图片
 * @param {Object} options - 选项
 * @param {number} [options.count=1] - 最多选择数量
 * @param {string[]} [options.sizeType=['original', 'compressed']] - 图片尺寸
 * @param {string[]} [options.sourceType=['album', 'camera']] - 来源
 * @param {string} [options.parentId] - 父文件夹ID
 * @param {boolean} [options.isPublic=false] - 是否公开
 * @param {string} [options.source] - 来源标识
 * @param {Function} [options.onProgress] - 进度回调
 * @returns {Promise<Array>} 上传结果数组
 */
export function chooseAndUploadImages(options = {}) {
  const {
    count = 1,
    sizeType = ['original', 'compressed'],
    sourceType = ['album', 'camera'],
    parentId,
    isPublic = false,
    source,
    onProgress,
  } = options

  return new Promise((resolve, reject) => {
    uni.chooseImage({
      count,
      sizeType,
      sourceType,
      success: async (res) => {
        const results = []
        const tempFilePaths = res.tempFilePaths

        for (let i = 0; i < tempFilePaths.length; i++) {
          try {
            const result = await uploadFile(tempFilePaths[i], {
              parentId,
              isPublic,
              source,
              onProgress: onProgress
                ? (progress) => onProgress({ ...progress, index: i, total: tempFilePaths.length })
                : undefined,
            })
            results.push(result)
          } catch (e) {
            results.push({ error: e.message, path: tempFilePaths[i] })
          }
        }

        resolve(results)
      },
      fail: (err) => {
        reject(new Error(err.errMsg || 'Choose image failed'))
      },
    })
  })
}

/**
 * 选择并上传文件（仅支持部分平台）
 * @param {Object} options - 选项
 * @param {number} [options.count=1] - 最多选择数量
 * @param {string} [options.type='all'] - 文件类型 all/video/image/file
 * @param {string[]} [options.extension] - 文件扩展名限制
 * @param {string} [options.parentId] - 父文件夹ID
 * @param {boolean} [options.isPublic=false] - 是否公开
 * @param {string} [options.source] - 来源标识
 * @param {Function} [options.onProgress] - 进度回调
 * @returns {Promise<Array>} 上传结果数组
 */
export function chooseAndUploadFiles(options = {}) {
  const {
    count = 1,
    type = 'all',
    extension,
    parentId,
    isPublic = false,
    source,
    onProgress,
  } = options

  return new Promise((resolve, reject) => {
    // #ifdef MP-WEIXIN
    wx.chooseMessageFile({
      count,
      type,
      extension,
      success: async (res) => {
        const results = []
        const tempFiles = res.tempFiles

        for (let i = 0; i < tempFiles.length; i++) {
          try {
            const result = await uploadFile(tempFiles[i].path, {
              parentId,
              isPublic,
              source,
              onProgress: onProgress
                ? (progress) => onProgress({ ...progress, index: i, total: tempFiles.length })
                : undefined,
            })
            results.push(result)
          } catch (e) {
            results.push({ error: e.message, path: tempFiles[i].path })
          }
        }

        resolve(results)
      },
      fail: (err) => {
        reject(new Error(err.errMsg || 'Choose file failed'))
      },
    })
    // #endif

    // #ifdef H5
    // H5 使用 input[type=file]
    const input = document.createElement('input')
    input.type = 'file'
    input.multiple = count > 1
    if (extension && extension.length > 0) {
      input.accept = extension.map((ext) => `.${ext}`).join(',')
    }

    input.onchange = async (e) => {
      const files = e.target.files
      const results = []

      for (let i = 0; i < files.length && i < count; i++) {
        try {
          // H5 使用 File 对象直接上传
          const result = await uploadFileH5(files[i], {
            parentId,
            isPublic,
            source,
            onProgress: onProgress
              ? (progress) => onProgress({ ...progress, index: i, total: files.length })
              : undefined,
          })
          results.push({ ...result, name: files[i].name })
        } catch (err) {
          results.push({ error: err.message, name: files[i].name })
        }
      }

      resolve(results)
    }

    input.click()
    // #endif

    // #ifdef APP-PLUS
    // App 端暂不支持选择文件，只能选择图片/视频
    reject(new Error('App platform does not support file selection, use chooseAndUploadImages instead'))
    // #endif
  })
}

/**
 * 获取公开文件的URL（无需认证）
 * @param {string} fileId - 文件ID
 * @returns {string} 文件访问URL
 */
export function getPublicFileUrl(fileId) {
  if (!fileId) return ''
  return `${config.BASE_URL}/api/core/file_manager/stream/${fileId}`
}

/**
 * 获取文件流式传输URL（带 Authorization header 的请求需要使用此 URL）
 * @param {string} fileId - 文件ID
 * @returns {string} 文件访问URL
 */
export function getFileStreamUrl(fileId) {
  if (!fileId) return ''
  const token = getToken()
  // 对于需要认证的文件，将 token 作为查询参数传递
  return `${config.BASE_URL}/api/core/file_manager/stream/${fileId}${token ? `?token=${token}` : ''}`
}

/**
 * 获取文件流式传输URL（带临时令牌）
 * @param {string} fileId - 文件ID
 * @param {string} token - 临时访问令牌
 * @returns {string} 文件访问URL
 */
export function getFileStreamUrlWithToken(fileId, token) {
  if (!fileId || !token) return ''
  return `${config.BASE_URL}/api/core/file_manager/stream/${fileId}?token=${token}`
}
