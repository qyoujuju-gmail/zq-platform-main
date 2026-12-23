/**
 * UI 配置 API
 */
import { get } from '../utils/request'

/**
 * 获取前端偏好配置（含 loginConfig）
 */
export function getPreferencesConfigApi() {
  return get('/api/core/ui_config/preferences', {}, { auth: false })
}
