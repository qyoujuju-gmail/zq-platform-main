import { createI18n } from 'vue-i18n'

import en, { chromeMessages as enChrome } from './en'
import zhCN, { chromeMessages as zhCNChrome } from './zh-CN'
import zhTW, { chromeMessages as zhTWChrome } from './zh-TW'

const FLAT_SECTIONS = [
  'slash',
  'bubble',
  'blockMenu',
  'turnInto',
  'search',
  'link',
  'math',
  'color',
  'codeBlock',
  'headingFold',
  'table',
  'image',
  'attachment',
  'toc',
  'toggle',
  'upload',
  'draw',
  'drawio',
  'excalidraw',
  'wisemapping',
]

function mergeLocale(editor: typeof en, chrome: typeof enChrome) {
  return {
    'zq-editor': editor,
    ...chrome,
  }
}

const i18n = createI18n({
  legacy: false,
  locale: 'zh-CN',
  fallbackLocale: 'en',
  messages: {
    en: mergeLocale(en, enChrome),
    'zh-CN': mergeLocale(zhCN, zhCNChrome),
    'zh-TW': mergeLocale(zhTW, zhTWChrome),
  },
})

export function setMarkEditorLocale(locale: string) {
  ;(i18n.global.locale as any).value = locale
}

export function getMarkEditorLocale(): string {
  return String((i18n.global.locale as any).value || (i18n.global as any).locale || 'zh-CN')
}

/** Reactive locale ref from package i18n (for diagram plugins) */
export function useMarkEditorLocale() {
  return (i18n.global as any).locale as { value: string }
}

export function $t(key: string, ...args: any[]): string {
  if (key.startsWith('zq-editor.')) {
    const rest = key.slice('zq-editor.'.length)
    const dotIdx = rest.indexOf('.')
    if (dotIdx > 0) {
      const section = rest.slice(0, dotIdx)
      const subKey = rest.slice(dotIdx + 1)
      if (FLAT_SECTIONS.includes(section)) {
        const locale =
          (i18n.global as any).locale?.value || (i18n.global as any).locale || 'zh-CN'
        const msgs = (i18n.global as any).messages?.value || (i18n.global as any).messages
        const localeData = msgs?.[locale]?.['zq-editor']?.[section]
        if (localeData && subKey in localeData) {
          return localeData[subKey]
        }
        for (const fb of ['zh-CN', 'en']) {
          const fbData = msgs?.[fb]?.['zq-editor']?.[section]
          if (fbData && subKey in fbData) return fbData[subKey]
        }
      }
    }
  }
  return (i18n.global as any).t(key, ...args)
}

export { i18n }

export const markEditorLocaleMessages = {
  en,
  'zh-CN': zhCN,
  'zh-TW': zhTW,
}

/** Full message trees (editor + dialog/export/menu chrome) for host merge */
export const markEditorFullLocaleMessages = {
  en: mergeLocale(en, enChrome),
  'zh-CN': mergeLocale(zhCN, zhCNChrome),
  'zh-TW': mergeLocale(zhTW, zhTWChrome),
}
