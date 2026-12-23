/**
 * 表单脚本平台能力探测与通用工具
 */
import { ts } from './script-i18n'

/**
 * H5 / App 支持完整用户脚本（new Function）；小程序仅受限 DSL
 */
export function supportsFullFormScript() {
  // #ifdef MP-WEIXIN || MP-ALIPAY || MP-BAIDU || MP-TOUTIAO || MP-QQ
  return false
  // #endif
  return true
}

/**
 * @param {string} feature
 * @param {{ showToast?: boolean, reason?: string }} [options]
 */
export function warnScriptSkipped(feature, options = {}) {
  const msg = `[FormScript] skipped ${feature}${options.reason ? `: ${options.reason}` : ''} (platform does not support full script)`
  console.warn(msg)
  if (options.showToast) {
    uni.showToast({
      title: options.reason || ts('scriptNotSupportedOnMp'),
      icon: 'none',
    })
  }
}

/**
 * 替换生命周期模板变量 {field}、{id}
 */
export function replaceLifecycleVariables(template, formData, savedId) {
  if (!template) return ''
  let result = template.replace(/\{id\}/g, savedId ? String(savedId) : '{id}')
  result = result.replace(/\{(\w+)\}/g, (match, key) => {
    if (key === 'id') {
      return savedId === undefined ? match : String(savedId)
    }
    return formData[key] === undefined ? match : String(formData[key])
  })
  return result
}

export const FIELD_STATES_KEY = '__fieldStates__'

export function getFieldStates(root) {
  if (!root || typeof root !== 'object') return {}
  if (!root[FIELD_STATES_KEY]) {
    root[FIELD_STATES_KEY] = {}
  }
  return root[FIELD_STATES_KEY]
}

export function isFieldScriptHidden(formData, field) {
  if (!field || !formData) return false
  const states = formData[FIELD_STATES_KEY]
  return states?.[field]?.hidden === true
}

export function isFieldScriptDisabled(formData, field) {
  if (!field || !formData) return false
  const states = formData[FIELD_STATES_KEY]
  return states?.[field]?.disabled === true
}
