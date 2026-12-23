/**
 * 岗位相关 API
 */
import { get, post } from '../utils/request'

/**
 * 获取所有岗位（简化版，用于选择器）
 */
export function getAllPostsApi() {
  return get('/api/core/post/all')
}

/**
 * 获取岗位列表（分页）
 * @param {Object} params - { page, pageSize, name, code, status }
 */
export function getPostListApi(params) {
  return get('/api/core/post', params)
}

/**
 * 获取岗位详情
 * @param {string} id - 岗位ID
 */
export function getPostDetailApi(id) {
  return get(`/api/core/post/${id}`)
}

/**
 * 批量获取岗位信息
 * @param {string[]} ids - 岗位ID列表
 */
export function getPostsByIdsApi(ids) {
  return post('/api/core/post/batch_info', { ids })
}
