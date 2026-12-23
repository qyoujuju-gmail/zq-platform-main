/**
 * 用户相关 API
 */
import { get, put, post } from '../utils/request'

/**
 * 获取当前用户详细信息
 */
export function getUserProfileApi() {
  return get('/api/core/user/profile')
}

/**
 * 更新用户个人信息
 * @param {Object} data - 用户信息
 * @param {string} [data.name] - 姓名
 * @param {string} [data.email] - 邮箱
 * @param {string} [data.mobile] - 手机号
 * @param {string} [data.avatar] - 头像ID
 * @param {number} [data.gender] - 性别：0-未知, 1-男, 2-女
 * @param {string} [data.birthday] - 生日
 * @param {string} [data.city] - 城市
 * @param {string} [data.address] - 地址
 * @param {string} [data.bio] - 个人简介
 */
export function updateUserProfileApi(data) {
  return put('/api/core/user/profile', data)
}

/**
 * 获取用户列表（分页）
 * @param {Object} params - 查询参数
 * @param {number} [params.page] - 页码
 * @param {number} [params.pageSize] - 每页数量
 * @param {string} [params.name] - 姓名
 * @param {string} [params.username] - 用户名
 * @param {string[]} [params.dept_ids] - 部门ID列表
 */
export function getUserListApi(params) {
  return get('/api/core/user', params)
}

/**
 * 获取用户详情
 * @param {string} userId - 用户ID
 */
export function getUserDetailApi(userId) {
  return get(`/api/core/user/${userId}`)
}

/**
 * 批量获取用户信息
 * @param {string[]} ids - 用户ID列表
 */
export function getUsersByIdsApi(ids) {
  return post('/api/core/user/batch_info', { ids })
}
