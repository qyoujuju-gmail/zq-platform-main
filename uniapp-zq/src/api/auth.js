/**
 * 认证相关 API
 */
import { post, get } from '../utils/request'

/**
 * 用户登录
 * @param {Object} data - { username, password }
 * @returns {Promise<{accessToken, refreshToken, tokenType, expireTime}>}
 */
export function loginApi(data) {
  return post('/api/core/login', data, { auth: false, showError: false })
}

/**
 * 获取图形验证码
 */
export function getCaptchaApi() {
  return get('/api/core/auth/captcha', {}, { auth: false, showError: false })
}

/**
 * 查询登录是否需要图形验证码（username 可传手机号）
 */
export function getLoginCaptchaRequiredApi(username) {
  return get(
    '/api/core/auth/login/captcha-required',
    { username },
    { auth: false },
  )
}

/**
 * 发送短信验证码
 * @param {Object} data - { mobile, captcha_id, captcha_code }
 */
export function sendSmsCodeApi(data) {
  return post('/api/core/auth/sms/send', data, { auth: false, showError: false })
}

/**
 * 短信验证码登录
 * @param {Object} data - { mobile, code }
 */
export function smsLoginApi(data) {
  return post('/api/core/auth/sms/login', data, { auth: false, showError: false })
}

/**
 * 用户登出
 */
export function logoutApi() {
  return get('/api/core/logout')
}

/**
 * 获取当前用户信息
 */
export function getUserInfoApi() {
  return get('/api/core/userinfo')
}

/**
 * 获取用户权限
 */
export function getPermissionsApi() {
  return get('/api/core/permissions')
}

/**
 * 获取用户菜单
 */
export function getMenusApi() {
  return get('/api/core/menus')
}

/**
 * 获取钉钉 OAuth 授权 URL
 * @param {string} [state] - 状态参数
 */
export function getDingTalkAuthorizeUrlApi(state) {
  const params = state ? { state } : {}
  return get('/api/core/oauth/dingtalk/authorize', params, { auth: false })
}

/**
 * 钉钉 OAuth 回调处理（用 code 换 token）
 * @param {Object} data - { code, state }
 */
export function dingtalkOAuthCallbackApi(data) {
  return post('/api/core/oauth/dingtalk/callback', data, { auth: false })
}

/**
 * 获取企业微信 OAuth 授权 URL
 * @param {string} [state] - 状态参数
 */
export function getWeComAuthorizeUrlApi(state) {
  const params = state ? { state } : {}
  return get('/api/core/oauth/wecom/authorize', params, { auth: false })
}

/**
 * 企业微信 OAuth 回调处理（用 code 换 token）
 * @param {Object} data - { code, state }
 */
export function wecomOAuthCallbackApi(data) {
  return post('/api/core/oauth/wecom/callback', data, { auth: false })
}

/**
 * 获取飞书 OAuth 授权 URL
 * @param {string} [state] - 状态参数
 */
export function getFeishuAuthorizeUrlApi(state) {
  const params = state ? { state } : {}
  return get('/api/core/oauth/feishu/authorize', params, { auth: false })
}

/**
 * 飞书 OAuth 回调处理（用 code 换 token）
 * @param {Object} data - { code, state }
 */
export function feishuOAuthCallbackApi(data) {
  return post('/api/core/oauth/feishu/callback', data, { auth: false })
}
