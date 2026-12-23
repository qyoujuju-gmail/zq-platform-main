/**
 * 网络请求封装
 * 基于 uni.request 封装，支持 token 自动携带、刷新、错误处理
 */
import { config } from './config'
import { getToken, getRefreshToken, setToken, setRefreshToken, removeToken, isTokenExpired } from './storage'

// 是否正在刷新 token
let isRefreshing = false
// 等待 token 刷新的请求队列
let requestQueue = []

/**
 * 执行队列中的请求
 */
function executeQueue(error) {
  requestQueue.forEach((cb) => cb(error))
  requestQueue = []
}

/**
 * 刷新 Token
 */
async function refreshTokenRequest() {
  const refreshToken = getRefreshToken()
  if (!refreshToken) {
    return Promise.reject(new Error('No refresh token'))
  }

  try {
    const res = await new Promise((resolve, reject) => {
      uni.request({
        url: `${config.BASE_URL}/refresh_token`,
        method: 'POST',
        data: { refresh_token: refreshToken },
        header: { 'Content-Type': 'application/json' },
        success: (response) => resolve(response),
        fail: (err) => reject(err),
      })
    })

    if (res.statusCode === 200 && res.data) {
      const { accessToken, refreshToken: newRefreshToken, expireTime } = res.data
      setToken(accessToken, expireTime)
      setRefreshToken(newRefreshToken)
      return accessToken
    }
    return Promise.reject(new Error('Refresh token failed'))
  } catch (e) {
    return Promise.reject(e)
  }
}

/**
 * 处理 token 过期
 */
function handleTokenExpired() {
  removeToken()
  // 跳转到登录页
  const pages = getCurrentPages()
  const currentPage = pages[pages.length - 1]
  const currentRoute = currentPage ? `/${currentPage.route}` : ''

  if (currentRoute !== '/pages/login/index') {
    uni.reLaunch({
      url: '/pages/login/index',
    })
  }
}

/**
 * 核心请求方法
 * @param {Object} options - 请求配置
 * @param {string} options.url - 请求路径（相对路径）
 * @param {string} [options.method='GET'] - 请求方法
 * @param {Object} [options.data] - 请求数据
 * @param {Object} [options.header] - 自定义请求头
 * @param {boolean} [options.auth=true] - 是否需要认证
 * @param {boolean} [options.showLoading=false] - 是否显示加载提示
 * @param {string} [options.loadingText=''] - 加载提示文字
 * @param {boolean} [options.showError=true] - 是否显示错误提示
 * @returns {Promise}
 */
export function request(options = {}) {
  const {
    url,
    method = 'GET',
    data,
    header = {},
    auth = true,
    showLoading = false,
    loadingText = '',
    showError = true,
  } = options

  return new Promise(async (resolve, reject) => {
    // 显示加载
    if (showLoading) {
      uni.showLoading({ title: loadingText, mask: true })
    }

    // 构建请求头
    const requestHeader = {
      'Content-Type': 'application/json',
      ...header,
    }

    // 添加 token
    if (auth) {
      const token = getToken()
      if (token) {
        // 检查 token 是否即将过期，提前刷新
        if (isTokenExpired() && !isRefreshing) {
          isRefreshing = true
          try {
            const newToken = await refreshTokenRequest()
            requestHeader['Authorization'] = `Bearer ${newToken}`
            isRefreshing = false
            executeQueue(null)
          } catch (e) {
            isRefreshing = false
            executeQueue(e)
            handleTokenExpired()
            if (showLoading) uni.hideLoading()
            return reject(new Error('Token expired'))
          }
        } else if (isRefreshing) {
          // 正在刷新 token，加入队列等待
          return new Promise((qResolve, qReject) => {
            requestQueue.push((error) => {
              if (error) {
                qReject(error)
              } else {
                requestHeader['Authorization'] = `Bearer ${getToken()}`
                qResolve()
              }
            })
          }).then(() => {
            return doRequest(url, method, data, requestHeader, showLoading, showError, auth, resolve, reject)
          }).catch((err) => {
            if (showLoading) uni.hideLoading()
            reject(err)
          })
        } else {
          requestHeader['Authorization'] = `Bearer ${token}`
        }
      }
    }

    doRequest(url, method, data, requestHeader, showLoading, showError, auth, resolve, reject)
  })
}

/**
 * 解析 FastAPI 错误 detail
 */
function parseErrorDetail(responseData) {
  const detail = responseData?.detail
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0]
    const message =
      first?.msg || first?.message || (typeof first === 'string' ? first : JSON.stringify(first))
    return { message, captchaRequired: false }
  }
  if (typeof detail === 'object' && detail) {
    return {
      message:
        detail.message ||
        detail.msg ||
        JSON.stringify(detail),
      captchaRequired: !!detail.captchaRequired,
    }
  }
  if (typeof detail === 'string') {
    return { message: detail, captchaRequired: false }
  }
  return {
    message: responseData?.message || 'Request Error',
    captchaRequired: false,
  }
}

/**
 * 执行实际请求
 */
function doRequest(url, method, data, header, showLoading, showError, auth, resolve, reject) {
  const fullUrl = url.startsWith('http') ? url : `${config.BASE_URL}${url}`

  uni.request({
    url: fullUrl,
    method,
    data,
    header,
    timeout: config.REQUEST_TIMEOUT,
    success: (res) => {
      if (showLoading) uni.hideLoading()

      const { statusCode, data: responseData } = res
      if (statusCode >= 200 && statusCode < 300) {
        resolve(responseData)
      } else if (statusCode === 401) {
        const { message, captchaRequired } = parseErrorDetail(responseData)
        // 未登录态的业务 401（如账号密码错误），不应触发 token 过期跳转
        if (!auth) {
          const err = new Error(message)
          err.captchaRequired = captchaRequired
          err.statusCode = 401
          reject(err)
          return
        }
        const unauthorizedMsg = message || '登录已过期，请重新登录'
        uni.showToast({
          title: unauthorizedMsg,
          icon: 'none',
          duration: 1500,
        })
        setTimeout(() => {
          handleTokenExpired()
        }, 1500)
        const err = new Error(unauthorizedMsg)
        err.statusCode = 401
        reject(err)
      } else if (statusCode === 403) {
        const forbiddenMsg = responseData?.detail || 'Forbidden'
        const forbiddenStr = typeof forbiddenMsg === 'object' ? JSON.stringify(forbiddenMsg) : String(forbiddenMsg)
        if (showError) {
          uni.showToast({
            title: forbiddenStr.slice(0, 50),
            icon: 'none',
          })
        }
        reject(new Error(forbiddenStr))
      } else {
        const { message: errorMsg, captchaRequired } = parseErrorDetail(responseData)
        if (showError) {
          uni.showToast({ title: String(errorMsg).slice(0, 50), icon: 'none' })
        }
        const err = new Error(errorMsg)
        err.captchaRequired = captchaRequired
        err.statusCode = statusCode
        reject(err)
      }
    },
    fail: (err) => {
      if (showLoading) uni.hideLoading()
      const errorMsg = err.errMsg || 'Network Error'
      if (showError) {
        uni.showToast({ title: errorMsg, icon: 'none' })
      }
      reject(new Error(errorMsg))
    },
  })
}

// 快捷方法
export function get(url, data, options = {}) {
  return request({ url, method: 'GET', data, ...options })
}

export function post(url, data, options = {}) {
  return request({ url, method: 'POST', data, ...options })
}

export function put(url, data, options = {}) {
  return request({ url, method: 'PUT', data, ...options })
}

export function del(url, data, options = {}) {
  return request({ url, method: 'DELETE', data, ...options })
}

export default {
  request,
  get,
  post,
  put,
  del,
}
