/**
 * 用户状态管理
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'
import { setToken, setRefreshToken, removeToken, getToken } from '../utils/storage'
import {
  loginApi,
  smsLoginApi,
  logoutApi,
  getUserInfoApi,
  dingtalkOAuthCallbackApi,
  wecomOAuthCallbackApi,
  feishuOAuthCallbackApi,
} from '../api/auth'

export const useUserStore = defineStore(
  'user',
  () => {
    // 用户信息
    const userInfo = ref(null)
    // 是否已登录
    const isLoggedIn = ref(false)
    // 权限列表
    const permissions = ref([])
    // 是否超级管理员
    const isSuperuser = ref(false)

    /**
     * 登录
     */
    async function login(username, password, captcha) {
      const payload = { username, password }
      if (captcha?.captcha_id && captcha?.captcha_code) {
        payload.captcha_id = captcha.captcha_id
        payload.captcha_code = captcha.captcha_code
      }
      const res = await loginApi(payload)
      setToken(res.accessToken, res.expireTime)
      setRefreshToken(res.refreshToken)
      isLoggedIn.value = true
      await fetchUserInfo()
      return res
    }

    /**
     * 短信验证码登录
     */
    async function loginBySms(mobile, code) {
      const res = await smsLoginApi({ mobile, code })
      setToken(res.accessToken, res.expireTime)
      setRefreshToken(res.refreshToken)
      isLoggedIn.value = true
      await fetchUserInfo()
      return res
    }

    /**
     * 钉钉 OAuth 登录
     */
    async function dingtalkLogin(code, state) {
      const res = await dingtalkOAuthCallbackApi({ code, state })
      setToken(res.access_token, res.expire)
      setRefreshToken(res.refresh_token)
      isLoggedIn.value = true
      await fetchUserInfo()
      return res
    }

    /**
     * 企业微信 OAuth 登录
     */
    async function wecomLogin(code, state) {
      const res = await wecomOAuthCallbackApi({ code, state })
      setToken(res.access_token, res.expire)
      setRefreshToken(res.refresh_token)
      isLoggedIn.value = true
      await fetchUserInfo()
      return res
    }

    /**
     * 飞书 OAuth 登录
     */
    async function feishuLogin(code, state) {
      const res = await feishuOAuthCallbackApi({ code, state })
      setToken(res.access_token, res.expire)
      setRefreshToken(res.refresh_token)
      isLoggedIn.value = true
      await fetchUserInfo()
      return res
    }

    /**
     * 获取用户信息
     */
    async function fetchUserInfo() {
      try {
        const info = await getUserInfoApi()
        userInfo.value = info
        isLoggedIn.value = true
        return info
      } catch (e) {
        isLoggedIn.value = false
        userInfo.value = null
        throw e
      }
    }

    /**
     * 登出
     */
    async function logout() {
      try {
        await logoutApi()
      } catch (e) {
        // 即使接口失败也要清除本地状态
        console.warn('[UserStore] logout api error:', e)
      }
      resetState()
      uni.reLaunch({ url: '/pages/login/index' })
    }

    /**
     * 更新用户信息（局部更新，不请求接口）
     * @param {Object} data - 要更新的字段
     */
    function updateUserInfo(data) {
      if (userInfo.value) {
        userInfo.value = { ...userInfo.value, ...data }
      }
    }

    /**
     * 重置状态
     */
    function resetState() {
      userInfo.value = null
      isLoggedIn.value = false
      permissions.value = []
      isSuperuser.value = false
      removeToken()
    }

    /**
     * 检查登录状态
     */
    function checkLogin() {
      const token = getToken()
      if (token && userInfo.value) {
        isLoggedIn.value = true
        return true
      }
      if (token && !userInfo.value) {
        return fetchUserInfo()
          .then(() => true)
          .catch(() => {
            resetState()
            return false
          })
      }
      isLoggedIn.value = false
      return false
    }

    return {
      userInfo,
      isLoggedIn,
      permissions,
      isSuperuser,
      login,
      loginBySms,
      dingtalkLogin,
      wecomLogin,
      feishuLogin,
      logout,
      fetchUserInfo,
      updateUserInfo,
      resetState,
      checkLogin,
    }
  },
  {
    persist: {
      paths: ['userInfo', 'isLoggedIn'],
    },
  }
)
