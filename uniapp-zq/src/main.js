import App from './App'
import { createSSRApp } from 'vue'
import pinia from './stores/index'
import i18n from './i18n/index'
import { setupRouteGuard } from './utils/route-guard'
import 'uno.css'

export function createApp() {
  const app = createSSRApp(App)

  // 注册 Pinia
  app.use(pinia)
  // 注册 i18n
  app.use(i18n)
  // 设置路由守卫
  setupRouteGuard()

  return {
    app,
  }
}