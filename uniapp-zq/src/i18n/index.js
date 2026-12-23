/**
 * 国际化配置
 */
import { createI18n } from 'vue-i18n'
import zhCN from './zh-CN'
import zhTW from './zh-TW'
import en from './en'
import { getStorage } from '../utils/storage'
import { getSystemLanguage } from '../utils/platform'

const messages = {
  'zh-CN': zhCN,
  'zh-TW': zhTW,
  'en': en,
}

/**
 * 获取初始语言
 * 优先级：用户设置 > 系统语言 > 默认中文
 */
function getInitialLocale() {
  const savedLocale = getStorage('locale')
  if (savedLocale && messages[savedLocale]) {
    return savedLocale
  }
  const systemLang = getSystemLanguage()
  if (messages[systemLang]) {
    return systemLang
  }
  return 'zh-CN'
}

const i18n = createI18n({
  legacy: false,
  locale: getInitialLocale(),
  fallbackLocale: 'zh-CN',
  messages,
})

export const LOCALE_OPTIONS = [
  { label: '简体中文', value: 'zh-CN', icon: 'type' },
  { label: '繁體中文', value: 'zh-TW', icon: 'text' },
  { label: 'English', value: 'en', icon: 'a-large-small' },
]

export default i18n
