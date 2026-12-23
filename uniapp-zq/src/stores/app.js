/**
 * 应用全局状态管理
 * 主题、语言、系统信息等
 */
import { defineStore } from 'pinia'
import { ref, watch } from 'vue'
import { setStorage, getStorage } from '../utils/storage'
import { getSystemTheme, getSystemLanguage } from '../utils/platform'
import { getThemeColors } from '../styles/theme-colors'
import i18n from '../i18n/index'

// 主题模式：light / dark / system
const THEME_KEY = 'theme_mode'
// 语言：zh-CN / zh-TW / en / system
const LOCALE_KEY = 'locale'

export const useAppStore = defineStore(
  'app',
  () => {
    // 主题模式设置（用户选择）：light / dark / system
    const themeMode = ref(getStorage(THEME_KEY, 'system'))
    // 实际生效的主题：light / dark
    const activeTheme = ref('light')
    // 语言设置（用户选择）：zh-CN / zh-TW / en / system
    const localeMode = ref(getStorage(LOCALE_KEY, 'system'))
    // 实际生效的语言
    const activeLocale = ref('zh-CN')

    /**
     * 解析实际主题
     */
    function resolveTheme() {
      if (themeMode.value === 'system') {
        activeTheme.value = getSystemTheme()
      } else {
        activeTheme.value = themeMode.value
      }
      applyTheme()
    }

    /**
     * 设置主题模式
     */
    function setThemeMode(mode) {
      themeMode.value = mode
      setStorage(THEME_KEY, mode)
      resolveTheme()
    }

    /**
     * 应用主题到页面
     * CSS 变量通过 useTheme composable 在页面级别设置
     * 这里只处理原生 API 相关的主题设置
     */
    function applyTheme() {
      const isDark = activeTheme.value === 'dark'
      const theme = getThemeColors(isDark)
      
      // 设置导航栏样式（原生导航栏，自定义导航栏不需要）
      try {
        uni.setNavigationBarColor({
          frontColor: isDark ? '#ffffff' : '#000000',
          backgroundColor: isDark ? theme.bgPage : '#ffffff',
          animation: { duration: 200, timingFunc: 'easeIn' },
          fail: () => {},
        })
      } catch (e) {
        // 部分平台不支持
      }

      // 设置页面背景色（下拉刷新区域等）
      try {
        uni.setBackgroundColor({
          backgroundColor: theme.bgPage,
          backgroundColorTop: theme.bgPage,
          backgroundColorBottom: theme.bgPage,
        })
      } catch (e) {
        // 部分平台不支持
      }
    }

    /**
     * 解析实际语言
     */
    function resolveLocale() {
      if (localeMode.value === 'system') {
        activeLocale.value = getSystemLanguage()
      } else {
        activeLocale.value = localeMode.value
      }
      // 更新 i18n
      i18n.global.locale.value = activeLocale.value
    }

    /**
     * 设置语言模式
     */
    function setLocaleMode(mode) {
      localeMode.value = mode
      setStorage(LOCALE_KEY, mode)
      resolveLocale()
    }

    /**
     * 初始化（应用启动时调用）
     */
    function init() {
      resolveTheme()
      resolveLocale()

      // 监听系统主题变化
      // #ifdef MP-WEIXIN
      uni.onThemeChange && uni.onThemeChange((res) => {
        if (themeMode.value === 'system') {
          activeTheme.value = res.theme
          applyTheme()
        }
      })
      // #endif

      // #ifdef APP-PLUS
      // App 平台监听系统主题变化（需要 manifest.json 配置 darkmode: true）
      uni.onThemeChange && uni.onThemeChange((res) => {
        if (themeMode.value === 'system') {
          activeTheme.value = res.theme
          applyTheme()
        }
      })
      // #endif

      // #ifdef H5
      // H5 平台监听系统主题变化（prefers-color-scheme）
      if (typeof window !== 'undefined' && window.matchMedia) {
        const darkModeQuery = window.matchMedia('(prefers-color-scheme: dark)')
        const handleThemeChange = (e) => {
          if (themeMode.value === 'system') {
            activeTheme.value = e.matches ? 'dark' : 'light'
            applyTheme()
          }
        }
        // 使用 addEventListener 兼容性更好
        if (darkModeQuery.addEventListener) {
          darkModeQuery.addEventListener('change', handleThemeChange)
        } else if (darkModeQuery.addListener) {
          // 兼容旧版浏览器
          darkModeQuery.addListener(handleThemeChange)
        }
      }
      // #endif
    }

    return {
      themeMode,
      activeTheme,
      localeMode,
      activeLocale,
      setThemeMode,
      setLocaleMode,
      resolveTheme,
      resolveLocale,
      applyTheme,
      init,
    }
  },
  {
    persist: {
      paths: ['themeMode', 'localeMode'],
    },
  }
)
