import { get, post, del } from '../utils/request'

const MESSAGE_URL = '/api/core/message'
const ANNOUNCEMENT_URL = '/api/core/announcement'

// ============ 消息 API ============

/**
 * 获取消息列表
 */
export function getMessageListApi(params) {
  return get(`${MESSAGE_URL}/list`, params)
}

/**
 * 获取未读消息数量
 */
export function getUnreadCountApi() {
  return get(`${MESSAGE_URL}/unread-count`)
}

/**
 * 标记单条消息已读
 */
export function markMessageReadApi(messageId) {
  return post(`${MESSAGE_URL}/${messageId}/read`)
}

/**
 * 全部标记已读
 */
export function markAllReadApi(data) {
  return post(`${MESSAGE_URL}/read-all`, data)
}

/**
 * 删除消息
 */
export function deleteMessageApi(messageId) {
  return del(`${MESSAGE_URL}/${messageId}`)
}

/**
 * 清空已读消息
 */
export function clearReadMessagesApi() {
  return del(`${MESSAGE_URL}/clear-read`)
}

// ============ 公告 API ============

/**
 * 获取用户公告列表
 */
export function getUserAnnouncementListApi(params) {
  return get(`${ANNOUNCEMENT_URL}/user/list`, params)
}

/**
 * 获取未读公告数量
 */
export function getAnnouncementUnreadCountApi() {
  return get(`${ANNOUNCEMENT_URL}/user/unread-count`)
}

/**
 * 获取公告详情（自动标记已读）
 */
export function getAnnouncementDetailApi(announcementId) {
  return get(`${ANNOUNCEMENT_URL}/user/${announcementId}`)
}

/**
 * 标记公告已读
 */
export function markAnnouncementReadApi(announcementId) {
  return post(`${ANNOUNCEMENT_URL}/user/${announcementId}/read`)
}
