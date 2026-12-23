/**
 * 表单脚本相关文案（供非组件 JS 模块使用）
 */
import i18n from '../i18n/index.js'

export function ts(key, params) {
  return i18n.global.t(`form.script.${key}`, params)
}

export function tForm(key, params) {
  return i18n.global.t(`form.${key}`, params)
}
