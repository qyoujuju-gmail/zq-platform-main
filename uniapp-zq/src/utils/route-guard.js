/**
 * 路由守卫（页面拦截器）
 * UniApp 没有 Vue Router 的 beforeEach，通过拦截器实现
 */
import { getToken } from './storage'

// 不需要登录的白名单页面
const WHITE_LIST = [
  '/pages/login/index',
  '/pages/oauth-callback/index',
  '/pages/oauth/dingtalk/callback',
  '/pages/oauth/wecom/callback',
  '/pages/oauth/feishu/callback',
  '/pages-demo/index',
  '/pages-demo/list',
  '/pages-demo/basic',
  '/pages-demo/form',
  '/pages-demo/feedback',
  '/pages-demo/display',
  '/pages-demo/navigation',
  '/pages-demo/splash',
]

/**
 * 初始化路由守卫
 */
export function setupRouteGuard() {
  // 拦截 navigateTo
  uni.addInterceptor('navigateTo', createInterceptor())
  // 拦截 redirectTo
  uni.addInterceptor('redirectTo', createInterceptor())
  // 拦截 reLaunch
  uni.addInterceptor('reLaunch', createInterceptor())
  // 拦截 switchTab
  uni.addInterceptor('switchTab', createInterceptor())
}

/**
 * 创建拦截器
 */
function createInterceptor() {
  return {
    invoke(args) {
      const url = args.url || ''
      const path = url.split('?')[0]

      // 白名单页面直接放行
      if (WHITE_LIST.includes(path)) {
        return args
      }

      // 检查 token
      const token = getToken()
      if (!token) {
        // 未登录，跳转到登录页
        uni.reLaunch({
          url: '/pages/login/index',
        })
        return false
      }

      return args
    },
  }
}
