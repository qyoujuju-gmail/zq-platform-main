import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import {
  getMessageListApi,
  getUnreadCountApi,
  markMessageReadApi,
  markAllReadApi,
  deleteMessageApi,
  clearReadMessagesApi,
  getUserAnnouncementListApi,
  getAnnouncementUnreadCountApi,
  markAnnouncementReadApi,
} from '../api/message'

export const useNotificationStore = defineStore('notification', () => {
  // ============ 消息 ============
  const messages = ref([])
  const messageTotal = ref(0)
  const messagePage = ref(1)
  const messagePageSize = 20
  const messageLoading = ref(false)
  const messageHasMore = ref(true)
  const messageUnreadCount = ref(0)

  // ============ 公告 ============
  const announcements = ref([])
  const announcementTotal = ref(0)
  const announcementPage = ref(1)
  const announcementPageSize = 20
  const announcementLoading = ref(false)
  const announcementHasMore = ref(true)
  const announcementUnreadCount = ref(0)

  // ============ 总未读 ============
  const totalUnreadCount = computed(() => messageUnreadCount.value + announcementUnreadCount.value)

  // ============ 消息操作 ============

  async function loadMessages(refresh = false) {
    if (messageLoading.value) return
    if (!refresh && !messageHasMore.value) return

    if (refresh) {
      messagePage.value = 1
      messageHasMore.value = true
    }

    messageLoading.value = true
    try {
      const res = await getMessageListApi({
        page: messagePage.value,
        pageSize: messagePageSize,
      })
      const items = res.items || []
      if (refresh) {
        messages.value = items
      } else {
        messages.value = [...messages.value, ...items]
      }
      messageTotal.value = res.total || 0
      messageHasMore.value = messages.value.length < messageTotal.value
      if (!refresh) messagePage.value++
    } catch (e) {
      console.error('加载消息失败', e)
    } finally {
      messageLoading.value = false
    }
  }

  async function loadMessageUnreadCount() {
    try {
      const res = await getUnreadCountApi()
      messageUnreadCount.value = res.total || 0
    } catch (e) {
      console.error('加载消息未读数失败', e)
    }
  }

  async function markMessageRead(messageId) {
    try {
      await markMessageReadApi(messageId)
      const msg = messages.value.find((m) => m.id === messageId)
      if (msg && msg.status === 'unread') {
        msg.status = 'read'
        messageUnreadCount.value = Math.max(0, messageUnreadCount.value - 1)
      }
    } catch (e) {
      console.error('标记已读失败', e)
    }
  }

  async function markAllMessagesRead() {
    try {
      await markAllReadApi({})
      messages.value.forEach((m) => (m.status = 'read'))
      messageUnreadCount.value = 0
    } catch (e) {
      console.error('全部已读失败', e)
      throw e
    }
  }

  async function deleteMessage(messageId) {
    try {
      await deleteMessageApi(messageId)
      const idx = messages.value.findIndex((m) => m.id === messageId)
      if (idx >= 0) {
        const msg = messages.value[idx]
        if (msg.status === 'unread') {
          messageUnreadCount.value = Math.max(0, messageUnreadCount.value - 1)
        }
        messages.value.splice(idx, 1)
        messageTotal.value = Math.max(0, messageTotal.value - 1)
      }
    } catch (e) {
      console.error('删除消息失败', e)
      throw e
    }
  }

  async function clearReadMessages() {
    try {
      await clearReadMessagesApi()
      messages.value = messages.value.filter((m) => m.status !== 'read')
      messageTotal.value = messages.value.length
    } catch (e) {
      console.error('清空已读失败', e)
      throw e
    }
  }

  // ============ 公告操作 ============

  async function loadAnnouncements(refresh = false, unreadOnly = false) {
    if (announcementLoading.value) return
    if (!refresh && !announcementHasMore.value) return

    if (refresh) {
      announcementPage.value = 1
      announcementHasMore.value = true
    }

    announcementLoading.value = true
    try {
      const params = {
        page: announcementPage.value,
        pageSize: announcementPageSize,
      }
      if (unreadOnly) params.unread_only = true
      const res = await getUserAnnouncementListApi(params)
      const items = res.items || []
      if (refresh) {
        announcements.value = items
      } else {
        announcements.value = [...announcements.value, ...items]
      }
      announcementTotal.value = res.total || 0
      announcementHasMore.value = announcements.value.length < announcementTotal.value
      if (!refresh) announcementPage.value++
    } catch (e) {
      console.error('加载公告失败', e)
    } finally {
      announcementLoading.value = false
    }
  }

  async function loadAnnouncementUnreadCount() {
    try {
      const res = await getAnnouncementUnreadCountApi()
      announcementUnreadCount.value = res.count || 0
    } catch (e) {
      console.error('加载公告未读数失败', e)
    }
  }

  async function markAnnouncementRead(announcementId) {
    try {
      await markAnnouncementReadApi(announcementId)
      const item = announcements.value.find((a) => a.id === announcementId)
      if (item && !item.is_read) {
        item.is_read = true
        announcementUnreadCount.value = Math.max(0, announcementUnreadCount.value - 1)
      }
    } catch (e) {
      console.error('标记公告已读失败', e)
    }
  }

  // ============ 初始化 ============

  async function init() {
    await Promise.all([loadMessageUnreadCount(), loadAnnouncementUnreadCount()])
  }

  return {
    // 消息
    messages,
    messageTotal,
    messageLoading,
    messageHasMore,
    messageUnreadCount,
    loadMessages,
    loadMessageUnreadCount,
    markMessageRead,
    markAllMessagesRead,
    deleteMessage,
    clearReadMessages,

    // 公告
    announcements,
    announcementTotal,
    announcementLoading,
    announcementHasMore,
    announcementUnreadCount,
    loadAnnouncements,
    loadAnnouncementUnreadCount,
    markAnnouncementRead,

    // 总计
    totalUnreadCount,
    init,
  }
})
