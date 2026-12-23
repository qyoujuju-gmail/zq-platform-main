/**
 * 部门相关 API
 */
import { get, post } from '../utils/request'

/**
 * 获取部门树
 */
export function getDeptTreeApi() {
  return get('/api/core/dept/tree')
}

/**
 * 根据父部门ID获取子部门
 * @param {string|null} parentId 父部门ID，null 表示获取顶级部门
 */
export function getDeptByParentApi(parentId) {
  const url = parentId
    ? `/api/core/dept/by/parent/${parentId}`
    : '/api/core/dept/by/parent/null'
  return get(url)
}

/**
 * 搜索部门
 * @param {string} keyword 搜索关键词
 */
export function searchDeptApi(keyword) {
  return get('/api/core/dept/search', { keyword })
}

/**
 * 批量获取部门信息
 * @param {string[]} ids 部门ID列表
 */
export function getDeptsByIdsApi(ids) {
  return post('/api/core/dept/batch_info', { ids })
}

/**
 * 获取部门详情
 * @param {string} deptId 部门ID
 */
export function getDeptDetailApi(deptId) {
  return get(`/api/core/dept/${deptId}`)
}

/**
 * 获取部门用户列表
 * @param {string} deptId 部门ID
 * @param {{ includeChildren?: boolean }} params
 */
export function getDeptUsersApi(deptId, params = {}) {
  return get(`/api/core/dept/users/${deptId}`, params)
}
