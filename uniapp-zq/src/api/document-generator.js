/**
 * 单据生成（文档生成）API
 */
import { get, post } from '../utils/request'

const BASE_URL = '/api/online_dev/document-generator'

/**
 * 根据表单编码获取已发布的单据模板
 * @param {string} formCode
 */
export function getTemplatesByFormCodeApi(formCode) {
  return get(`${BASE_URL}/templates/by-form/${formCode}`)
}

/**
 * 生成单据
 * @param {{ template_id: string, form_data_id: string }} data
 */
export function generateDocumentApi(data) {
  return post(`${BASE_URL}/generate`, data)
}

/**
 * 获取已生成单据列表
 * @param {{ formDataId?: string, formCode?: string, templateId?: string, page?: number, pageSize?: number }} params
 */
export function getDocumentListApi(params = {}) {
  return get(`${BASE_URL}/documents`, params)
}
