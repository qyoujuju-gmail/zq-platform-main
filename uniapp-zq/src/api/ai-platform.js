/**
 * AI 平台 / 流程编排 API（表单脚本 $runWorkflow 使用）
 */
import { get, post } from '../utils/request'

const BASE_URL = '/api/ai'

/**
 * 获取工作流详情
 * @param {string} id
 */
export function getWorkflowDetailApi(id) {
  return get(`${BASE_URL}/workflow/${id}`)
}

/**
 * 运行工作流
 * @param {string} id
 * @param {Record<string, any>} inputs
 */
export function runWorkflowApi(id, inputs = {}) {
  return post(`${BASE_URL}/workflow/${id}/run`, { inputs })
}
