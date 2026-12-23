/**
 * 主题 Composable
 * 统一处理所有平台的主题样式
 */
import { computed } from 'vue'
import { useAppStore } from '../stores/app'
import { getThemeColors } from '../styles/theme-colors'

/**
 * 获取主题相关的响应式数据和样式
 */
export function useTheme() {
  const appStore = useAppStore()
  
  const isDark = computed(() => appStore.activeTheme === 'dark')
  const theme = computed(() => getThemeColors(isDark.value))
  
  /**
   * 页面根元素的 CSS 变量样式
   * 用法：<view class="page" :style="themeVars">
   */
  const themeVars = computed(() => ({
    '--color-primary': theme.value.primary,
    '--color-primary-light': theme.value.primaryLight,
    '--color-primary-dark': theme.value.primaryDark,
    '--color-primary-bg': theme.value.primaryBg,
    '--color-success': theme.value.success,
    '--color-warning': theme.value.warning,
    '--color-error': theme.value.error,
    '--color-info': theme.value.info,
    '--color-text-primary': theme.value.textPrimary,
    '--color-text-regular': theme.value.textRegular,
    '--color-text-secondary': theme.value.textSecondary,
    '--color-text-placeholder': theme.value.textPlaceholder,
    '--color-text-disabled': theme.value.textDisabled,
    '--color-bg-page': theme.value.bgPage,
    '--color-bg-card': theme.value.bgCard,
    '--color-bg-input': theme.value.bgInput,
    '--color-bg-hover': theme.value.bgHover,
    '--color-border': theme.value.border,
    '--color-border-light': theme.value.borderLight,
    '--color-divider': theme.value.divider,
  }))
  
  return {
    isDark,
    theme,
    themeVars,
  }
}
