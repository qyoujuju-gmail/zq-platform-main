/**
 * 平台检测工具
 */

/**
 * 获取当前平台信息
 */
export function getPlatform() {
  // #ifdef MP-WEIXIN
  return 'mp-weixin'
  // #endif
  // #ifdef APP-PLUS
  return 'app'
  // #endif
  // #ifdef H5
  return 'h5'
  // #endif
  // #ifdef MP-ALIPAY
  return 'mp-alipay'
  // #endif
  return 'unknown'
}

/**
 * 获取系统信息（兼容新旧 API）
 */
let systemInfoCache = null
export function getSystemInfo() {
  if (systemInfoCache) return systemInfoCache
  try {
    // #ifdef MP-WEIXIN
    // 微信小程序使用新 API 组合
    const deviceInfo = uni.getDeviceInfo ? uni.getDeviceInfo() : {}
    const windowInfo = uni.getWindowInfo ? uni.getWindowInfo() : {}
    const appBaseInfo = uni.getAppBaseInfo ? uni.getAppBaseInfo() : {}
    systemInfoCache = {
      ...deviceInfo,
      ...windowInfo,
      ...appBaseInfo,
      // 兼容旧字段
      statusBarHeight: windowInfo.statusBarHeight || 0,
      language: appBaseInfo.language || 'zh-Hans',
      theme: appBaseInfo.theme || 'light',
      deviceId: deviceInfo.deviceId || '',
    }
    // #endif
    // #ifndef MP-WEIXIN
    // 其他平台仍使用 getSystemInfoSync
    systemInfoCache = uni.getSystemInfoSync()
    // #endif
  } catch (e) {
    systemInfoCache = {}
  }
  return systemInfoCache
}

/**
 * 获取状态栏高度
 */
export function getStatusBarHeight() {
  const info = getSystemInfo()
  return info.statusBarHeight || 0
}

/**
 * 获取导航栏内容区高度（不含状态栏）
 * 各平台标准高度：
 * - 微信小程序：根据胶囊按钮动态计算
 * - iOS：44px
 * - Android：48px（Material Design 规范）
 * - 鸿蒙：56px（HarmonyOS 规范）
 * - H5：44px
 */
export function getNavContentHeight() {
  // #ifdef MP-WEIXIN
  try {
    const menuButton = uni.getMenuButtonBoundingClientRect()
    const statusBarHeight = getStatusBarHeight()
    // 胶囊按钮距离状态栏的间距 * 2 + 胶囊按钮高度
    return (menuButton.top - statusBarHeight) * 2 + menuButton.height
  } catch (e) {
    return 44
  }
  // #endif

  // #ifdef APP-PLUS
  const info = getSystemInfo()
  const platform = info.platform || info.osName || ''
  if (platform.toLowerCase() === 'ios') {
    return 44
  }
  // Android
  return 48
  // #endif

  // #ifdef APP-HARMONY
  // 鸿蒙系统
  return 56
  // #endif

  // #ifdef H5
  return 44
  // #endif

  return 44
}

/**
 * 获取导航栏总高度（状态栏 + 标题栏）
 */
export function getNavBarHeight() {
  const statusBarHeight = getStatusBarHeight()
  const navContentHeight = getNavContentHeight()
  return statusBarHeight + navContentHeight
}

/**
 * 获取系统主题模式
 * @returns {'light'|'dark'}
 */
export function getSystemTheme() {
  // #ifdef H5
  // H5 平台优先使用 matchMedia 检测系统主题
  if (typeof window !== 'undefined' && window.matchMedia) {
    const darkModeQuery = window.matchMedia('(prefers-color-scheme: dark)')
    if (darkModeQuery.matches) {
      return 'dark'
    }
    return 'light'
  }
  // #endif

  const info = getSystemInfo()
  return info.theme || 'light'
}

/**
 * 获取系统语言
 * @returns {string}
 */
export function getSystemLanguage() {
  const info = getSystemInfo()
  const lang = info.language || 'zh-Hans'

  if (lang.startsWith('zh-Hans') || lang === 'zh-CN' || lang === 'zh_CN') {
    return 'zh-CN'
  }
  if (lang.startsWith('zh-Hant') || lang === 'zh-TW' || lang === 'zh_TW' || lang === 'zh-HK') {
    return 'zh-TW'
  }
  if (lang.startsWith('en')) {
    return 'en'
  }
  return 'zh-CN'
}

/**
 * 获取设备唯一标识（用于后端 device_id）
 */
export function getDeviceId() {
  const info = getSystemInfo()
  // #ifdef APP-PLUS
  return plus.device.uuid || info.deviceId || ''
  // #endif
  // #ifdef MP-WEIXIN
  return info.deviceId || ''
  // #endif
  return info.deviceId || `h5_${Date.now()}`
}

/**
 * 获取底部安全区域高度
 */
export function getSafeAreaBottom() {
  // #ifdef H5
  // H5 环境下通常没有安全区域（刘海屏等由浏览器处理）
  return 0
  // #endif
  
  // #ifndef H5
  const info = getSystemInfo()
  // safeAreaInsets 或通过计算获取
  if (info.safeAreaInsets && info.safeAreaInsets.bottom) {
    return info.safeAreaInsets.bottom
  }
  if (info.safeArea && info.screenHeight) {
    return info.screenHeight - info.safeArea.bottom
  }
  return 0
  // #endif
}

/**
 * 获取自定义 tabbar 高度（内容高度 + 安全区域）
 * tabbar 内容高度固定为 50px (100rpx)
 */
export function getTabBarHeight() {
  const tabbarContentHeight = 50 // 100rpx = 50px
  const safeAreaBottom = getSafeAreaBottom()
  return tabbarContentHeight + safeAreaBottom
}

/**
 * 检测浏览器类型
 */
function detectBrowser() {
  // #ifdef H5
  if (typeof window !== 'undefined' && window.navigator) {
    const ua = window.navigator.userAgent.toLowerCase()
    return {
      isWeixin: /micromessenger/.test(ua),
      isQQ: /qq\//.test(ua),
      isSafari: /safari/.test(ua) && !/chrome/.test(ua),
      isChrome: /chrome/.test(ua),
      isIOS: /iphone|ipad|ipod/.test(ua),
      isAndroid: /android/.test(ua)
    }
  }
  // #endif
  return {}
}

/**
 * 获取实际可视区域高度
 * H5 环境下优先使用 window.innerHeight，避免移动端浏览器地址栏影响
 */
function getActualScreenHeight() {
  // #ifdef H5
  if (typeof window !== 'undefined') {
    const browser = detectBrowser()
    let height = 0
    
    // 优先使用 Visual Viewport API（最准确，支持动态变化）
    // 适用于 Chrome 61+, Safari 13+
    if (window.visualViewport && window.visualViewport.height) {
      height = window.visualViewport.height
    }
    // 其次使用 window.innerHeight
    else if (window.innerHeight) {
      height = window.innerHeight
    }
    // 最后使用 document.documentElement.clientHeight
    else if (document.documentElement && document.documentElement.clientHeight) {
      height = document.documentElement.clientHeight
    }
    
    // 针对不同浏览器的补偿调整
    // 微信浏览器和 QQ 浏览器通常有额外的工具栏
    if (browser.isWeixin || browser.isQQ) {
      // 微信/QQ 浏览器底部有工具栏，但 visualViewport 已经考虑了
      // 不需要额外调整
    }
    
    // iOS Safari 在滚动时地址栏会隐藏，visualViewport 会自动处理
    // Android Chrome 同样会自动处理
    
    return height
  }
  // #endif
  
  const info = getSystemInfo()
  return info.windowHeight || info.screenHeight || 667
}

/**
 * 获取页面内容区域高度（屏幕高度 - navbar高度 - tabbar高度 - 额外偏移）
 * @param {boolean} hasNavbar - 是否有导航栏，默认 true
 * @param {boolean} hasTabbar - 是否有底部 tabbar，默认 true
 * @param {boolean} transparentNavbar - 导航栏是否透明（透明时不占位），默认 false
 * @param {number} extraOffset - 额外减去的高度（px），如筛选栏，默认 0
 */
export function getContentHeight(hasNavbar = true, hasTabbar = true, transparentNavbar = false, extraOffset = -4) {
  // #ifdef H5
  // H5 端：uni.getSystemInfoSync().windowHeight 已经是可用内容区域高度
  // 不包含 NavigationBar 和 TabBar，所以直接使用即可
  const info = getSystemInfo()
  let contentHeight = info.windowHeight || getActualScreenHeight()
  
  // 只需要减去额外偏移（如筛选栏、tab 切换栏等）
  contentHeight -= extraOffset
  
  // 调试日志
  const browser = detectBrowser()
  console.log('[getContentHeight H5] 高度计算详情:', {
    浏览器类型: browser,
    'uni.windowHeight': info.windowHeight,
    'window.innerHeight': typeof window !== 'undefined' ? window.innerHeight : 'N/A',
    'visualViewport.height': typeof window !== 'undefined' && window.visualViewport ? window.visualViewport.height : 'N/A',
    额外偏移: extraOffset,
    最终内容高度: contentHeight
  })
  
  return contentHeight
  // #endif
  
  // #ifndef H5
  // 非 H5 端（小程序、App）：需要手动计算
  const screenHeight = getActualScreenHeight()
  const navBarHeight = hasNavbar && !transparentNavbar ? getNavBarHeight() : 0
  const tabBarHeight = hasTabbar ? getTabBarHeight() : 0
  
  let contentHeight = screenHeight
  
  // 减去导航栏高度（透明导航栏不占位）
  if (hasNavbar && !transparentNavbar) {
    contentHeight -= navBarHeight
  }
  
  // 减去 tabbar 高度
  if (hasTabbar) {
    contentHeight -= tabBarHeight
  }

  // 减去额外偏移（如筛选栏、tab 切换栏等）
  contentHeight -= extraOffset

  return contentHeight
  // #endif
}

/**
 * 获取页面内容区域高度的 CSS 字符串（推荐用于 H5 移动端）
 * 使用 CSS vh 单位并减去导航栏和 TabBar 高度
 * @param {boolean} hasNavbar - 是否有导航栏，默认 true
 * @param {boolean} hasTabbar - 是否有底部 tabbar，默认 true
 * @param {boolean} transparentNavbar - 导航栏是否透明（透明时不占位），默认 false
 * @param {number} extraOffset - 额外减去的高度（px），如筛选栏，默认 0
 * @returns {string} CSS calc 表达式，如 "calc(100vh - 88px - 50px)"
 */
export function getContentHeightCSS(hasNavbar = true, hasTabbar = true, transparentNavbar = false, extraOffset = -4) {
  // #ifdef H5
  // H5 端使用 100vh 并减去导航栏和 TabBar 的实际高度
  let parts = ['100vh']
  
  // 减去导航栏高度（透明导航栏不占位）
  if (hasNavbar && !transparentNavbar) {
    const navHeight = getNavBarHeight()
    parts.push(`${navHeight}px`)
  }
  
  // 减去 TabBar 高度
  if (hasTabbar) {
    const tabHeight = getTabBarHeight()
    parts.push(`${tabHeight}px`)
  }
  
  // 减去额外偏移
  if (extraOffset > 0) {
    parts.push(`${extraOffset - 4}px`)
  } else if (extraOffset < 0) {
    // 负数表示增加高度，转换为减法
    parts.push(`${Math.abs(extraOffset + 4)}px`)
  }
  
  if (parts.length === 1) {
    return parts[0]
  }
  
  return `calc(${parts.join(' - ')})`
  // #endif
  
  // #ifndef H5
  // 非 H5 端使用 px 固定值
  const height = getContentHeight(hasNavbar, hasTabbar, transparentNavbar, extraOffset)
  return `${height}px`
  // #endif
}
