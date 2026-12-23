<template>
  <view class="page" :style="themeVars">
    <zq-navbar>
      <template #title>
        <view class="navbar-tabs">
          <view
            v-for="(tab, index) in tabItems"
            :key="index"
            class="navbar-tab-item"
            :class="{ 'navbar-tab-item--active': activeTabIndex === index }"
            @click="handleTabChange(index)"
          >
            <text class="navbar-tab-text">{{ tab.title }}</text>
            <view v-if="tab.badge > 0" class="navbar-tab-badge">
              <text class="navbar-tab-badge-text">{{ tab.badge > 99 ? '99+' : tab.badge }}</text>
            </view>
          </view>
        </view>
      </template>
      <template #right>
        <view class="navbar-actions">
          <view class="navbar-action" @click="handleDeleteReadConfirm">
            <zq-icon name="trash-2" :size="18" color="var(--color-text-secondary)" />
          </view>
        </view>
      </template>
    </zq-navbar>

    <!-- 公告筛选 pill -->
    <view v-if="activeTab === 'announcement'" class="filter-bar">
      <view class="filter-pills">
        <view
          class="filter-pill"
          :class="{ 'filter-pill--active': !filterUnread }"
          @click="setFilter(false)"
        >
          <text class="filter-pill-text">{{ t('notification.all') }}</text>
        </view>
        <view
          class="filter-pill"
          :class="{ 'filter-pill--active': filterUnread }"
          @click="setFilter(true)"
        >
          <text class="filter-pill-text">{{ t('notification.unreadOnly') }}</text>
        </view>
      </view>
    </view>

    <!-- 消息列表 -->
    <scroll-view
      v-if="activeTab === 'message'"
      class="list-scroll"
      scroll-y
      :show-scrollbar="false"
      :style="{ height: msgScrollHeight }"
      refresher-enabled
      :refresher-triggered="msgRefreshing"
      @refresherrefresh="onRefreshMessages"
      @scrolltolower="loadMoreMessages"
    >
      <template v-if="notificationStore.messageLoading && notificationStore.messages.length === 0">
        <view class="loading-container">
          <zq-loading type="zq" vertical :text="t('common.loading')" />
        </view>
      </template>

      <template v-else-if="notificationStore.messages.length > 0">
        <view
          v-for="item in notificationStore.messages"
          :key="item.id"
          class="msg-swipe-wrap"
          @touchstart="(e) => onTouchStart(e, item.id)"
          @touchmove="(e) => onTouchMove(e, item.id)"
          @touchend="(e) => onTouchEnd(e, item.id)"
        >
          <view
            class="msg-row"
            :style="{ transform: `translateX(${swipeX[item.id] || 0}px)`, transition: swipingId === item.id ? 'none' : 'transform 0.25s ease' }"
          >
            <view class="msg-item" @click="handleMessageClick(item)">
              <view v-if="item.status === 'unread'" class="unread-dot" />
              <view class="msg-icon" :class="`msg-icon--${item.msg_type}`">
                <zq-icon :name="getMsgTypeIcon(item.msg_type)" :size="20" color="#ffffff" />
              </view>
              <view class="msg-content">
                <view class="msg-top">
                  <text class="msg-title" :class="{ 'msg-title--bold': item.status === 'unread' }">{{ item.title }}</text>
                  <text class="msg-time">{{ formatTime(item.sys_create_datetime) }}</text>
                </view>
                <view class="msg-bottom">
                  <text class="msg-preview">{{ stripHtml(item.content) }}</text>
                  <zq-tag
                    :type="getMsgTagType(item.msg_type)"
                    :text="getMsgTypeLabel(item.msg_type)"
                    plain
                    size="small"
                  />
                </view>
              </view>
            </view>
            <view class="msg-delete-action" @click="handleDeleteMessage(item)">
              <text class="msg-delete-text">{{ t('common.delete') }}</text>
            </view>
          </view>
        </view>
        <view class="load-more">
          <text v-if="notificationStore.messageLoading" class="load-more-text load-more-text--loading">{{ t('common.loading') }}</text>
          <text v-else-if="!notificationStore.messageHasMore" class="load-more-text">{{ t('common.noMoreData') }}</text>
        </view>
      </template>

      <view v-else class="empty-state">
        <zq-empty :description="t('notification.noMessages')" />
      </view>
    </scroll-view>

    <!-- 公告列表 -->
    <scroll-view
      v-else
      class="list-scroll"
      scroll-y
      :show-scrollbar="false"
      :style="{ height: annScrollHeight }"
      refresher-enabled
      :refresher-triggered="annRefreshing"
      @refresherrefresh="onRefreshAnnouncements"
      @scrolltolower="loadMoreAnnouncements"
    >
      <!-- 加载遮罩层 -->
      <view v-if="notificationStore.announcementLoading && notificationStore.announcements.length === 0" class="loading-container">
        <zq-loading type="zq" vertical :text="t('common.loading')" />
      </view>

      <template v-if="notificationStore.announcements.length > 0">
        <!-- 切换过滤时的加载遮罩 -->
        <view v-if="notificationStore.announcementLoading" class="loading-overlay">
          <zq-loading type="zq" vertical :text="t('common.loading')" />
        </view>
        <view
          v-for="item in notificationStore.announcements"
          :key="item.id"
          class="ann-item"
          @click="handleAnnouncementClick(item)"
        >
          <view v-if="!item.is_read" class="ann-unread-dot" />
          <view class="ann-top">
            <text class="ann-title" :class="{ 'ann-title--bold': !item.is_read }">{{ item.title }}</text>
            <view class="ann-tags">
              <zq-tag v-if="item.is_top" type="primary" size="small" :text="t('notification.pinned')" />
              <zq-tag v-if="item.priority === 2" type="danger" size="small" :text="t('notification.urgent')" />
              <zq-tag v-else-if="item.priority === 1" type="warning" size="small" :text="t('notification.important')" />
            </view>
          </view>
          <text v-if="item.summary" class="ann-summary">{{ item.summary }}</text>
          <view class="ann-footer">
            <view class="ann-publisher">
              <zq-icon name="user" :size="12" color="var(--color-text-placeholder)" />
              <text class="ann-publisher-name">{{ item.publisher_name }}</text>
            </view>
            <text class="ann-time">{{ formatTime(item.publish_time) }}</text>
          </view>
        </view>
        <view class="load-more">
          <text v-if="notificationStore.announcementLoading" class="load-more-text load-more-text--loading">{{ t('common.loading') }}</text>
          <text v-else-if="!notificationStore.announcementHasMore" class="load-more-text">{{ t('common.noMoreData') }}</text>
        </view>
      </template>

      <view v-else class="empty-state">
        <zq-empty :description="t('notification.noAnnouncements')" />
      </view>
    </scroll-view>

    <!-- 消息操作 action-sheet -->
    <zq-action-sheet
      v-model:show="showMsgActions"
      :actions="msgActionList"
      :cancel-text="t('common.cancel')"
      @select="handleMsgAction"
    />

    <!-- 消息详情弹窗 -->
    <zq-popup v-model:show="showMsgDetail" position="bottom" :round="true" :closeable="true">
      <view v-if="selectedMsg" class="msg-detail-popup">
        <view class="msg-detail-header">
          <view class="msg-detail-icon" :class="`msg-icon--${selectedMsg.msg_type}`">
            <zq-icon :name="getMsgTypeIcon(selectedMsg.msg_type)" :size="22" color="#ffffff" />
          </view>
          <view class="msg-detail-meta">
            <text class="msg-detail-title">{{ selectedMsg.title }}</text>
            <text class="msg-detail-time">{{ formatFullTime(selectedMsg.sys_create_datetime) }}</text>
          </view>
        </view>
        <zq-divider />
        <scroll-view class="msg-detail-body" scroll-y :show-scrollbar="false" style="height: 400rpx;">
          <rich-text :nodes="selectedMsg.content" class="msg-detail-content" />
          <view v-if="selectedMsg.link_type && selectedMsg.link_id" class="msg-detail-link" @click="handleGoToLink(selectedMsg)">
            <zq-icon name="external-link" :size="14" color="var(--color-primary)" />
            <text class="msg-detail-link-text">{{ t('notification.viewDetail') }}</text>
          </view>
        </scroll-view>
      </view>
    </zq-popup>

    <zq-tabbar ref="tabbarRef" />
  </view>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useTheme } from '../../composables/useTheme'
import { useNotificationStore } from '../../stores/notification'
import { getContentHeightCSS } from '../../utils/platform'

const { t } = useI18n()
const { themeVars } = useTheme()
const notificationStore = useNotificationStore()

const tabbarRef = ref(null)

onShow(() => {
  nextTick(() => tabbarRef.value?.updateCurrentIndex())
})

const activeTab = ref('message')
const activeTabIndex = ref(0)
const filterUnread = ref(false)
const showMsgDetail = ref(false)
const selectedMsg = ref(null)
const showMsgActions = ref(false)
const msgRefreshing = ref(false)
const annRefreshing = ref(false)

const DELETE_WIDTH = uni.upx2px(160)
const swipeX = ref({})
const touchStartX = {}
const touchBaseX = {}
const swipingId = ref(null)

function onTouchStart(e, id) {
  touchStartX[id] = e.touches[0].clientX
  touchBaseX[id] = swipeX.value[id] || 0
  // 关闭其他已展开的项
  const newMap = {}
  Object.keys(swipeX.value).forEach((k) => {
    newMap[k] = k === String(id) ? (swipeX.value[id] || 0) : 0
  })
  swipeX.value = newMap
}

function onTouchMove(e, id) {
  swipingId.value = id
  const dx = e.touches[0].clientX - touchStartX[id]
  const next = Math.max(-DELETE_WIDTH, Math.min(0, touchBaseX[id] + dx))
  swipeX.value = { ...swipeX.value, [id]: next }
}

function onTouchEnd(e, id) {
  swipingId.value = null
  const x = swipeX.value[id] || 0
  if (x < -DELETE_WIDTH / 2) {
    swipeX.value = { ...swipeX.value, [id]: -DELETE_WIDTH }
  } else {
    swipeX.value = { ...swipeX.value, [id]: 0 }
  }
}

function getMsgTagType(type) {
  return { system: 'default', workflow: 'primary', todo: 'warning', announcement: 'success' }[type] || 'default'
}

// 消息列表：navbar + tabbar（tabs 已移到 navbar 中，不需要额外减去 tab-bar 高度）
const msgScrollHeight = getContentHeightCSS(true, true, false, 0)
// 公告列表：额外减去筛选 pill 栏高度（88rpx → px）
const annScrollHeight = getContentHeightCSS(true, true, false, uni.upx2px(88))

const msgActionList = computed(() => [
  {
    name: t('notification.markAllRead'),
    disabled: notificationStore.messageUnreadCount === 0,
  },
  {
    name: t('notification.clearRead'),
    color: 'var(--color-error)',
  },
])

async function handleMsgAction({ index }) {
  showMsgActions.value = false
  if (index === 0) {
    await handleMarkAllRead()
  } else if (index === 1) {
    await handleClearRead()
  }
}

const tabKeys = ['message', 'announcement']
const tabItems = computed(() => [
  { title: t('notification.messages'), badge: notificationStore.messageUnreadCount },
  { title: t('notification.announcements'), badge: notificationStore.announcementUnreadCount },
])

onMounted(async () => {
  await Promise.all([
    notificationStore.loadMessages(true),
    notificationStore.loadAnnouncements(true),
    notificationStore.loadMessageUnreadCount(),
    notificationStore.loadAnnouncementUnreadCount(),
  ])
})

function handleTabChange(index) {
  activeTabIndex.value = index
  activeTab.value = tabKeys[index]
}

async function setFilter(val) {
  filterUnread.value = val
  await notificationStore.loadAnnouncements(true, val)
}

async function loadMoreMessages() { await notificationStore.loadMessages(false) }
async function loadMoreAnnouncements() { await notificationStore.loadAnnouncements(false, filterUnread.value) }

async function onRefreshMessages() {
  msgRefreshing.value = true
  try {
    await Promise.all([
      notificationStore.loadMessages(true),
      notificationStore.loadMessageUnreadCount(),
    ])
  } finally {
    msgRefreshing.value = false
  }
}

async function onRefreshAnnouncements() {
  annRefreshing.value = true
  try {
    await Promise.all([
      notificationStore.loadAnnouncements(true, filterUnread.value),
      notificationStore.loadAnnouncementUnreadCount(),
    ])
  } finally {
    annRefreshing.value = false
  }
}

function handleMessageClick(item) {
  if (swipeX.value[item.id]) {
    swipeX.value = { ...swipeX.value, [item.id]: 0 }
    return
  }
  selectedMsg.value = item
  showMsgDetail.value = true
  if (item.status === 'unread') notificationStore.markMessageRead(item.id)
}

function handleAnnouncementClick(item) {
  if (!item.is_read) notificationStore.markAnnouncementRead(item.id)
  uni.navigateTo({ url: `/pages-other/notification/announcement-detail?id=${item.id}` })
}

async function handleMarkAllRead() {
  if (notificationStore.messageUnreadCount === 0) return
  try {
    await notificationStore.markAllMessagesRead()
    uni.showToast({ title: t('notification.markAllReadSuccess'), icon: 'none' })
  } catch (e) {
    uni.showToast({ title: t('common.fail'), icon: 'none' })
  }
}

async function handleClearRead() {
  uni.showModal({
    title: t('notification.clearReadTitle'),
    content: t('notification.clearReadConfirm'),
    success: async (res) => {
      if (res.confirm) {
        try {
          await notificationStore.clearReadMessages()
          uni.showToast({ title: t('notification.clearReadSuccess'), icon: 'none' })
        } catch (e) {
          uni.showToast({ title: t('common.fail'), icon: 'none' })
        }
      }
    },
  })
}

function handleDeleteReadConfirm() {
  uni.showModal({
    title: t('notification.clearReadTitle'),
    content: t('notification.clearReadConfirm'),
    success: async (res) => {
      if (res.confirm) {
        try {
          await notificationStore.clearReadMessages()
          uni.showToast({ title: t('notification.clearReadSuccess'), icon: 'none' })
        } catch (e) {
          uni.showToast({ title: t('common.fail'), icon: 'none' })
        }
      }
    },
  })
}

async function handleDeleteMessage(item) {
  swipeX.value = { ...swipeX.value, [item.id]: 0 }
  try {
    await notificationStore.deleteMessage(item.id)
    uni.showToast({ title: t('notification.deleteSuccess'), icon: 'none' })
  } catch (e) {
    uni.showToast({ title: t('common.fail'), icon: 'none' })
  }
}

function handleGoToLink(msg) {
  showMsgDetail.value = false
  let url = ''
  if (msg.link_type === 'workflow_task') url = `/pages-workflow/task-detail?id=${msg.link_id}`
  else if (msg.link_type === 'workflow_instance') url = `/pages-workflow/instance-detail?id=${msg.link_id}`
  if (url) uni.navigateTo({ url })
}

function getMsgTypeIcon(type) {
  return { system: 'bell', workflow: 'git-branch', todo: 'check-circle', announcement: 'megaphone' }[type] || 'bell'
}

function getMsgTypeLabel(type) {
  return { system: t('notification.typeSystem'), workflow: t('notification.typeWorkflow'), todo: t('notification.typeTodo'), announcement: t('notification.typeAnnouncement') }[type] || type
}

function stripHtml(html) {
  if (!html) return ''
  return html.replace(/<[^>]*>/g, '').replace(/[\r\n]+/g, ' ').trim().slice(0, 80)
}

function formatTime(timeStr) {
  if (!timeStr) return ''
  const date = new Date(timeStr.replace(/-/g, '/'))
  const now = new Date()
  const diff = now.getTime() - date.getTime()
  const oneDay = 86400000
  if (diff < 60000) return t('workflow.justNow')
  if (diff < 3600000) {
    const minutes = Math.floor(diff / 60000)
    const result = t('workflow.minutesAgo', { count: minutes })
    if (typeof result === 'string' && result.includes('{count}')) {
      return result.replace('{count}', minutes)
    }
    return result
  }
  if (diff < oneDay && now.getDate() === date.getDate()) {
    const hours = Math.floor(diff / 3600000)
    const result = t('workflow.hoursAgo', { count: hours })
    if (typeof result === 'string' && result.includes('{count}')) {
      return result.replace('{count}', hours)
    }
    return result
  }
  const yesterday = new Date(now.getTime() - oneDay)
  if (date.getDate() === yesterday.getDate() && date.getMonth() === yesterday.getMonth()) return t('common.yesterday')
  return `${date.getMonth() + 1}/${date.getDate()}`
}

function formatFullTime(timeStr) {
  if (!timeStr) return ''
  const date = new Date(timeStr.replace(/-/g, '/'))
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}
</script>

<style lang="scss" scoped>
.page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
}

/* navbar tabs 样式 */
.navbar-tabs {
  display: flex;
  align-items: center;
  gap: 8rpx;
}

.navbar-tab-item {
  position: relative;
  display: flex;
  align-items: center;
  padding: 12rpx 28rpx;
  border-radius: 32rpx;
  transition: all 0.2s;
}

.navbar-tab-item--active {
  background-color: var(--color-primary);
}

.navbar-tab-text {
  font-size: 28rpx;
  font-weight: 500;
  color: var(--color-text-secondary);
}

.navbar-tab-item--active .navbar-tab-text {
  color: #ffffff;
}

.navbar-tab-badge {
  position: absolute;
  top: -4rpx;
  right: -4rpx;
  min-width: 32rpx;
  height: 32rpx;
  padding: 0 8rpx;
  border-radius: 16rpx;
  background-color: var(--color-error);
  display: flex;
  align-items: center;
  justify-content: center;
}

.navbar-tab-badge-text {
  font-size: 20rpx;
  color: #ffffff;
  font-weight: 500;
}

.navbar-actions {
  display: flex;
  align-items: center;
  gap: 16rpx;
}

.navbar-action {
  width: 64rpx;
  height: 64rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
}

.navbar-action:active {
  background-color: var(--color-bg-input);
}

.filter-bar {
  height: 88rpx;
  padding: 8rpx 32rpx 4rpx 24rpx;
  display: flex;
  align-items: center;
  background-color: var(--color-bg-card);
}

.filter-pills {
  display: flex;
  align-items: center;
  background-color: var(--color-bg-input);
  border-radius: 40rpx;
  padding: 6rpx;
  gap: 4rpx;
}

.filter-pill {
  padding: 10rpx 32rpx;
  border-radius: 32rpx;
  transition: background-color 0.2s;
}

.filter-pill--active {
  background-color: var(--color-bg-card);
  box-shadow: 0 2rpx 8rpx rgba(0, 0, 0, 0.08);
}

.filter-pill-text {
  font-size: 26rpx;
  color: var(--color-text-secondary);
}

.filter-pill--active .filter-pill-text {
  color: var(--color-primary);
  font-weight: 600;
}

.list-scroll { background-color: var(--color-bg-card); }

.loading-container {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100%;
}

.loading-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: var(--color-bg-card);
  opacity: 0.95;
  z-index: 10;
}

.msg-swipe-wrap {
  overflow: hidden;
}

.msg-row {
  display: flex;
  flex-direction: row;
  width: calc(100% + 160rpx);
  will-change: transform;
}

.msg-item {
  flex-shrink: 0;
  width: 100vw;
  display: flex;
  align-items: center;
  padding: 24rpx 32rpx;
  background-color: var(--color-bg-card);
  position: relative;
  gap: 24rpx;
  min-height: 120rpx;
  box-sizing: border-box;
}

.msg-item:active { background-color: var(--color-bg-hover); }

.msg-delete-action {
  flex-shrink: 0;
  width: 160rpx;
  background-color: var(--color-error);
  display: flex;
  align-items: center;
  justify-content: center;
}

.msg-delete-text {
  font-size: 28rpx;
  color: #ffffff;
  font-weight: 500;
}

.unread-dot {
  position: absolute;
  top: 32rpx;
  left: 12rpx;
  width: 12rpx;
  height: 12rpx;
  border-radius: 50%;
  background-color: var(--color-error);
}

.msg-icon {
  width: 80rpx;
  height: 80rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.msg-icon--system { background: linear-gradient(135deg, #3e9df6, #f6cd5c); }
.msg-icon--workflow { background: linear-gradient(135deg, #3b82f6, #06b6d4); }
.msg-icon--todo { background: linear-gradient(135deg, #f59e0b, #f97316); }
.msg-icon--announcement { background: linear-gradient(135deg, #10b981, #059669); }

.msg-content {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4rpx;
}

.msg-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
}

.msg-title {
  flex: 1;
  font-size: 28rpx;
  color: var(--color-text-primary);
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.msg-title--bold { font-weight: 600; }

.msg-time {
  flex-shrink: 0;
  font-size: 22rpx;
  color: var(--color-text-placeholder);
}

.msg-bottom {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
}

.msg-preview {
  flex: 1;
  font-size: 24rpx;
  color: var(--color-text-secondary);
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}


.ann-item {
  position: relative;
  margin: 0 24rpx 16rpx 24rpx;
  padding: 28rpx 28rpx 24rpx 36rpx;
  border-radius: 20rpx;
  background-color: var(--color-bg-card);
  display: flex;
  flex-direction: column;
  gap: 14rpx;
  box-shadow: 0 2rpx 12rpx rgba(0, 0, 0, 0.06);
}

.ann-item:active { opacity: 0.85; }

.ann-unread-dot {
  position: absolute;
  top: 28rpx;
  left: 16rpx;
  width: 12rpx;
  height: 12rpx;
  border-radius: 50%;
  background-color: var(--color-error);
}

.ann-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16rpx;
}

.ann-tags {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8rpx;
  flex-shrink: 0;
}

.ann-title { font-size: 30rpx; color: var(--color-text-primary); line-height: 1.5; }
.ann-title--bold { font-weight: 600; }

.ann-summary {
  font-size: 24rpx;
  color: var(--color-text-secondary);
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.ann-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 4rpx;
}

.ann-publisher { display: flex; align-items: center; gap: 8rpx; }
.ann-publisher-name { font-size: 22rpx; color: var(--color-text-placeholder); }
.ann-time { font-size: 22rpx; color: var(--color-text-placeholder); }

.load-more {
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 32rpx;
}

.load-more-text { font-size: 24rpx; color: var(--color-text-placeholder); }
.load-more-text--loading { color: var(--color-primary); }

.empty-state {
  display: flex;
  justify-content: center;
  padding-top: 120rpx;
}

.msg-detail-popup {
  padding: 32rpx;
  padding-bottom: 60rpx;
}

.msg-detail-header {
  display: flex;
  align-items: center;
  gap: 24rpx;
  margin-bottom: 24rpx;
}

.msg-detail-icon {
  width: 88rpx;
  height: 88rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.msg-detail-meta {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}

.msg-detail-title {
  font-size: 32rpx;
  font-weight: 600;
  color: var(--color-text-primary);
  line-height: 1.4;
}

.msg-detail-time {
  font-size: 24rpx;
  color: var(--color-text-placeholder);
}

.msg-detail-body { padding: 8rpx 0; }

.msg-detail-content {
  font-size: 28rpx;
  color: var(--color-text-primary);
  line-height: 1.8;
}

.msg-detail-link {
  display: flex;
  align-items: center;
  gap: 8rpx;
  margin-top: 32rpx;
  padding: 20rpx 32rpx;
  background-color: rgba(99, 102, 241, 0.08);
  border-radius: 16rpx;
}

.msg-detail-link-text {
  font-size: 28rpx;
  color: var(--color-primary);
  font-weight: 500;
}
</style>
