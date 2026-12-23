/**
 * 主题颜色配置
 * 统一管理所有主题颜色，方便后续更换主题色
 * 
 * 使用方式：
 * 1. CSS 变量定义在 theme.scss 中
 * 2. JS 中需要使用颜色时（如 SVG 图标），从这里导入
 */

// 浅色主题（iOS Light Mode 标准配色）
export const lightTheme = {
  // 主色（iOS Blue - Light）
  primary: '#007aff',
  primaryLight: '#409cff',
  primaryDark: '#0062cc',
  primaryBg: 'rgba(0, 122, 255, 0.25)',

  // 状态色（iOS System Colors - Light）
  success: '#34c759',
  warning: '#ff9500',
  error: '#ff3b30',
  info: '#8e8e93',

  // 文本色（iOS Label Colors - Light）
  textPrimary: '#000000',
  textRegular: '#1c1c1e',
  textSecondary: 'rgba(60, 60, 67, 0.6)',
  textPlaceholder: 'rgba(60, 60, 67, 0.3)',
  textDisabled: 'rgba(60, 60, 67, 0.18)',

  // 背景色（iOS Background Colors - Light）
  bgPage: '#f0f1f3',
  bgCard: '#ffffff',
  bgInput: '#f0f1f3',
  bgHover: '#f2f2f7',

  // 边框色（iOS Separator - Light）
  border: 'rgba(60, 60, 67, 0.08)',
  borderLight: 'rgba(60, 60, 67, 0.05)',
  divider: 'rgba(60, 60, 67, 0.08)',
}

// 深色主题（iOS Dark Mode 标准配色）
export const darkTheme = {
  // 主色（iOS Blue - Dark）
  primary: '#0a84ff',
  primaryLight: '#409cff',
  primaryDark: '#0071e3',
  primaryBg: 'rgba(10, 132, 255, 0.3)',

  // 状态色（iOS System Colors - Dark）
  success: '#30d158',
  warning: '#ffd60a',
  error: '#ff453a',
  info: '#636366',

  // 文本色（iOS Label Colors - Dark）
  textPrimary: '#ffffff',
  textRegular: '#ebebf5',
  textSecondary: 'rgba(235, 235, 245, 0.6)',
  textPlaceholder: 'rgba(235, 235, 245, 0.3)',
  textDisabled: 'rgba(235, 235, 245, 0.18)',

  // 背景色（iOS Background Colors - Dark）
  bgPage: '#000000',
  bgCard: '#1c1c1e',
  bgInput: '#2c2c2e',
  bgHover: '#3a3a3c',

  // 边框色（iOS Separator - Dark）
  border: '#3a3a3c',
  borderLight: '#2c2c2e',
  divider: '#3a3a3c',
}

/**
 * 获取当前主题颜色
 * @param {boolean} isDark - 是否深色主题
 * @returns {object} 主题颜色对象
 */
export function getThemeColors(isDark) {
  return isDark ? darkTheme : lightTheme
}

/**
 * CSS 变量名到主题 key 的映射
 */
const cssVarToKey = {
  '--color-primary': 'primary',
  '--color-primary-light': 'primaryLight',
  '--color-primary-dark': 'primaryDark',
  '--color-primary-bg': 'primaryBg',
  '--color-success': 'success',
  '--color-warning': 'warning',
  '--color-error': 'error',
  '--color-info': 'info',
  '--color-text-primary': 'textPrimary',
  '--color-text-regular': 'textRegular',
  '--color-text-secondary': 'textSecondary',
  '--color-text-placeholder': 'textPlaceholder',
  '--color-text-disabled': 'textDisabled',
  '--color-bg-page': 'bgPage',
  '--color-bg-card': 'bgCard',
  '--color-bg-input': 'bgInput',
  '--color-bg-hover': 'bgHover',
  '--color-border': 'border',
  '--color-border-light': 'borderLight',
  '--color-divider': 'divider',
}

/**
 * 解析 CSS 变量为实际颜色值
 * @param {string} cssVar - CSS 变量，如 'var(--color-primary)'
 * @param {boolean} isDark - 是否深色主题
 * @returns {string} 实际颜色值
 */
export function resolveCssVar(cssVar, isDark) {
  if (!cssVar || !cssVar.startsWith('var(')) {
    return cssVar
  }
  
  // 提取变量名：var(--color-primary) -> --color-primary
  const match = cssVar.match(/var\((--[^)]+)\)/)
  if (!match) return cssVar
  
  const varName = match[1]
  const key = cssVarToKey[varName]
  
  if (!key) return cssVar
  
  const theme = isDark ? darkTheme : lightTheme
  return theme[key] || cssVar
}
