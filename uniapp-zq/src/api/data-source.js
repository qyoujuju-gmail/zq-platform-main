/**
 * 数据源 API
 */
import { get } from '../utils/request'

/**
 * 执行数据源
 * @param {string} code
 * @param {Record<string, any>} params
 */
export function executeDataSourceApi(code, params = {}) {
  return get(`/api/core/data-source/execute/${code}`, params)
}
