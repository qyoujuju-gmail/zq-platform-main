/**
 * 表单相关 API
 */
import { get, post, put, del } from '../utils/request'

/**
 * 根据编码获取表单元数据
 * @param {string} code - 表单编码
 */
export function getFormByCodeApi(code) {
  return get(`/api/online_dev/form/code/${code}`)
}

/**
 * 获取表单数据列表
 * @param {string} formCode - 表单编码
 * @param {Object} params - 查询参数
 */
export function getFormDataListApi(formCode, params = {}) {
  return get(`/api/online_dev/form-data/${formCode}/list`, params)
}

/**
 * 获取表单数据详情
 * @param {string} formCode - 表单编码
 * @param {string} id - 数据ID
 */
export function getFormDataDetailApi(formCode, id) {
  return get(`/api/online_dev/form-data/${formCode}/detail/${id}`)
}

/**
 * 创建表单数据
 * @param {string} formCode - 表单编码
 * @param {Object} data - 表单数据 { main: {}, sub_tables: {} }
 */
export function createFormDataApi(formCode, data) {
  return post(`/api/online_dev/form-data/${formCode}`, data)
}

/**
 * 更新表单数据
 * @param {string} formCode - 表单编码
 * @param {string} id - 数据ID
 * @param {Object} data - 表单数据 { main: {}, sub_tables: {} }
 */
export function updateFormDataApi(formCode, id, data) {
  return put(`/api/online_dev/form-data/${formCode}/${id}`, data)
}

/**
 * 删除表单数据
 * @param {string} formCode - 表单编码
 * @param {string} id - 数据ID
 */
export function deleteFormDataApi(formCode, id) {
  return del(`/api/online_dev/form-data/${formCode}/${id}`)
}

/**
 * 获取用户表单权限
 * @param {string} formCode - 表单编码
 */
export function getFormPermissionsApi(formCode) {
  return get(`/api/online_dev/form-data/${formCode}/permissions`)
}

/**
 * 获取字段权限
 * @param {string} formCode - 表单编码
 */
export function getFieldPermissionsApi(formCode) {
  return get(`/api/online_dev/form-data/${formCode}/field-permissions`)
}

/**
 * 获取已发布的表单列表（简单版，用于移动端入口）
 * @param {Object} params - 查询参数
 */
export function getPublishedFormsApi(params = {}) {
  return get('/api/online_dev/form/published/simple', params)
}

/**
 * 获取表单列表
 * @param {Object} params - 查询参数
 */
export function getFormListApi(params = {}) {
  return get('/api/online_dev/form/list', params)
}
