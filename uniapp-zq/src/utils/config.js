/**
 * 应用全局配置
 */

// 根据平台和环境设置 API 地址
function getBaseUrl() {
  const isDev = process.env.NODE_ENV === 'development'
  // #ifdef H5
  // H5 开发环境使用相对路径，走 Vite 代理（代理会将 /basic-api 转发到后端）
  if (isDev) {
    return '/basic-api'
  }
  return '/basic-api'
  // #endif
  // #ifndef H5
  // 小程序/App 直接请求后端（不需要 /basic-api 前缀）
  if (isDev) {
    return 'https://h5.zq-platform.com/basic-api'
  }
  return 'http://127.0.0.1:8000'
  // #endif
}

export const config = {
  BASE_URL: getBaseUrl(),
  // 请求超时时间（毫秒）
  REQUEST_TIMEOUT: 30000,
  // Token 刷新提前量（秒）
  TOKEN_REFRESH_AHEAD: 60,
  // 应用名称
  APP_NAME: 'ZQ Platform',
  // 版本号
  APP_VERSION: '1.0.0',
}

export default config
