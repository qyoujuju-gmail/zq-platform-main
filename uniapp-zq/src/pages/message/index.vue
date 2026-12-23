<template>
  <view class="page" :style="themeVars">
    <!-- 透明导航栏 -->
    <zq-navbar transparent>
      <template #title>
        <text class="navbar-title">{{ t('tabbar.message') }}</text>
      </template>
      <template #right>
        <view class="navbar-actions">
          <view class="navbar-action" @click="showNewChatMenu = true">
            <zq-icon name="plus" :size="18" color="var(--color-text-primary)" />
          </view>
        </view>
      </template>
    </zq-navbar>

    <!-- 渐变背景头部 -->
    <view class="header-bg">
      <view class="header-content" :style="{ paddingTop: navbarHeight + 'px' }">
        <!-- 搜索栏 -->
        <view class="search-wrapper">
          <view class="search-bar">
            <zq-icon name="search" :size="14" color="var(--color-text-placeholder)" />
            <input
              v-model="searchText"
              class="search-input"
              :placeholder="t('chat.searchPlaceholder')"
              :placeholder-style="`color: var(--color-text-placeholder); font-size: 26rpx;`"
              confirm-type="search"
            />
            <zq-icon
              v-if="searchText"
              name="x-circle"
              :size="14"
              color="var(--color-text-placeholder)"
              @click.stop="searchText = ''"
            />
          </view>
        </view>
      </view>
    </view>

    <!-- 会话列表 -->
    <view class="content-area">
      <view v-if="filteredConversations.length > 0" class="conversation-list">
        <view
          v-for="conv in filteredConversations"
          :key="conv.id"
          class="conversation-item"
          :class="{ 'conversation-item--pinned': conv.is_pinned }"
          @click="handleSelectConversation(conv)"
          @longpress="handleLongPress(conv)"
        >
          <!-- 头像 -->
          <view class="conv-avatar-wrapper">
            <zq-avatar
              :src="getConvAvatar(conv)"
              :text="getConvAvatarText(conv)"
              :icon="conv.type === 'group' ? 'users' : 'user'"
              size="normal"
            />
            <view
              v-if="conv.type === 'private' && isOnline(conv)"
              class="online-dot"
            />
          </view>

          <!-- 内容 -->
          <view class="conv-content">
            <view class="conv-top">
              <text class="conv-name" :class="{ 'conv-name--unread': conv.unread_count > 0 }">
                {{ getConvName(conv) }}
              </text>
              <text class="conv-time">{{ formatTime(conv.last_message_time) }}</text>
            </view>
            <view class="conv-bottom">
              <view class="conv-preview-wrapper">
                <zq-icon
                  v-if="conv.is_muted"
                  name="bell-off"
                  :size="12"
                  color="var(--color-text-placeholder)"
                />
                <text class="conv-preview">{{ getPreview(conv) }}</text>
              </view>
              <view v-if="conv.unread_count > 0" class="unread-wrapper">
                <zq-badge
                  v-if="!conv.is_muted"
                  :value="conv.unread_count"
                />
                <view v-else class="unread-dot" />
              </view>
            </view>
          </view>
        </view>
      </view>

      <!-- 空状态 -->
      <view v-else-if="!chatStore.loadingConversations" class="empty-state">
        <view class="empty-icon-wrapper">
          <zq-icon name="message-square" :size="48" color="var(--color-text-placeholder)" />
        </view>
        <text class="empty-text">{{ t('chat.noConversations') }}</text>
        <text class="empty-sub">{{ t('chat.noConversationsDesc') }}</text>
        <view class="empty-action" @click="showNewChatMenu = true">
          <zq-icon name="plus" :size="14" color="#ffffff" />
          <text class="empty-action-text">{{ t('chat.newChat') }}</text>
        </view>
      </view>

      <!-- 加载状态 -->
      <view v-else class="loading-state">
        <zq-loading type="zq" vertical :text="t('common.loading')" />
      </view>
    </view>

    <!-- 新建聊天菜单 -->
    <zq-action-sheet
      :show="showNewChatMenu"
      :actions="newChatActions"
      cancel-text=""
      @select="handleNewChatAction"
      @close="showNewChatMenu = false"
    />

    <!-- 长按操作菜单 -->
    <zq-action-sheet
      :show="showLongPressMenu"
      :actions="longPressActions"
      cancel-text=""
      @select="handleLongPressAction"
      @close="showLongPressMenu = false"
    />

    <zq-tabbar />
  </view>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { useTheme } from '../../composables/useTheme'
import { useChatStore } from '../../stores/chat'
import { getFileUrl } from '../../composables/useFileUrl'
import { getStatusBarHeight, getNavContentHeight } from '../../utils/platform'

const navbarHeight = getStatusBarHeight() + getNavContentHeight()

const { t } = useI18n()
const { themeVars } = useTheme()
const chatStore = useChatStore()

const searchText = ref('')
const showNewChatMenu = ref(false)
const showLongPressMenu = ref(false)
const longPressConv = ref(null)

const avatarUrls = ref({})

const filteredConversations = computed(() => {
  const list = chatStore.conversations
  if (!searchText.value) {
    return [...list].sort((a, b) => {
      if (a.is_pinned && !b.is_pinned) return -1
      if (!a.is_pinned && b.is_pinned) return 1
      return 0
    })
  }
  const keyword = searchText.value.toLowerCase()
  return list.filter((c) => {
    const name = getConvName(c).toLowerCase()
    return name.includes(keyword)
  })
})

const newChatActions = computed(() => [
  { name: t('chat.newChat'), icon: 'message-square' },
  { name: t('chat.newGroup'), icon: 'users' },
])

const longPressActions = computed(() => {
  if (!longPressConv.value) return []
  const conv = longPressConv.value
  return [
    { name: conv.is_pinned ? t('chat.unpin') : t('chat.pin'), key: 'pin' },
    { name: conv.is_muted ? t('chat.unmute') : t('chat.mute'), key: 'mute' },
    { name: t('common.delete'), key: 'delete' },
  ]
})

onMounted(async () => {
  chatStore.connectChat()
  await chatStore.loadConversations()
  await chatStore.loadOnlineUsers()
  loadAvatars()
})

async function loadAvatars() {
  for (const conv of chatStore.conversations) {
    const avatarId = conv.type === 'private' ? conv.peer_user_avatar : conv.avatar
    if (avatarId && !avatarUrls.value[avatarId]) {
      try {
        const url = await getFileUrl(avatarId)
        avatarUrls.value[avatarId] = url
      } catch (e) {
        // 静默处理
      }
    }
  }
}

function getConvAvatar(conv) {
  const avatarId = conv.type === 'private' ? conv.peer_user_avatar : conv.avatar
  if (avatarId && avatarUrls.value[avatarId]) {
    return avatarUrls.value[avatarId]
  }
  return ''
}

function getConvAvatarText(conv) {
  const name = getConvName(conv)
  return name ? name.charAt(0) : ''
}

function getConvName(conv) {
  if (conv.type === 'private') {
    return conv.peer_user_name || conv.name || t('chat.privateChat')
  }
  return conv.name || t('chat.groupChat')
}

function getPreview(conv) {
  if (!conv.last_message_preview) return ''
  return conv.last_message_preview
}

function isOnline(conv) {
  if (conv.type !== 'private' || !conv.peer_user_id) return false
  return chatStore.isUserOnline(conv.peer_user_id)
}

function formatTime(timeStr) {
  if (!timeStr) return ''
  const date = new Date(timeStr.replace(/-/g, '/'))
  const now = new Date()
  const diff = now.getTime() - date.getTime()
  const oneDay = 86400000

  if (diff < oneDay && now.getDate() === date.getDate()) {
    const h = date.getHours().toString().padStart(2, '0')
    const m = date.getMinutes().toString().padStart(2, '0')
    return `${h}:${m}`
  }

  const yesterday = new Date(now.getTime() - oneDay)
  if (date.getDate() === yesterday.getDate() && date.getMonth() === yesterday.getMonth()) {
    return t('chat.yesterday')
  }

  if (date.getFullYear() === now.getFullYear()) {
    return `${date.getMonth() + 1}/${date.getDate()}`
  }

  return `${date.getFullYear()}/${date.getMonth() + 1}/${date.getDate()}`
}

function handleSelectConversation(conv) {
  uni.navigateTo({
    url: `/pages/chat/index?id=${conv.id}`,
  })
}

function handleLongPress(conv) {
  longPressConv.value = conv
  showLongPressMenu.value = true
  try {
    uni.vibrateShort({ type: 'medium' })
  } catch (e) {
    // 部分平台不支持
  }
}

async function handleLongPressAction({ index }) {
  const conv = longPressConv.value
  if (!conv) return

  const action = longPressActions.value[index]
  if (!action) return

  try {
    if (action.key === 'pin') {
      await chatStore.togglePin(conv.id, !conv.is_pinned)
    } else if (action.key === 'mute') {
      await chatStore.toggleMute(conv.id, !conv.is_muted)
    } else if (action.key === 'delete') {
      const idx = chatStore.conversations.findIndex((c) => c.id === conv.id)
      if (idx >= 0) chatStore.conversations.splice(idx, 1)
    }
  } catch (e) {
    uni.showToast({ title: t('common.fail'), icon: 'none' })
  }
}

function handleNewChatAction({ index }) {
  if (index === 0) {
    uni.navigateTo({ url: '/pages/chat/contacts' })
  } else if (index === 1) {
    uni.navigateTo({ url: '/pages/chat/create-group' })
  }
}
</script>

<style lang="scss" scoped>
.page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
  padding-bottom: 140rpx;
}

.navbar-title {
  font-size: 36rpx;
  font-weight: 700;
  color: var(--color-text-primary);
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
  background-color: rgba(0, 0, 0, 0.05);
}

// 渐变背景头部
.header-bg {
  background: linear-gradient(180deg, var(--color-primary-bg) 0%, var(--color-bg-page) 100%);
}

.header-content {
  padding-bottom: 8rpx;
}

// 搜索栏
.search-wrapper {
  padding: 8rpx 24rpx 16rpx;
}

.search-bar {
  display: flex;
  align-items: center;
  height: 68rpx;
  padding: 0 24rpx;
  background-color: var(--color-bg-card);
  border-radius: 34rpx;
  gap: 12rpx;
  box-shadow: 0 2rpx 8rpx rgba(0, 0, 0, 0.04);
}

.search-input {
  flex: 1;
  height: 68rpx;
  font-size: 26rpx;
  color: var(--color-text-primary);
  background-color: transparent;
}

// 内容区域
.content-area {
  margin-top: -4rpx;
}

// 会话列表
.conversation-list {
  background-color: var(--color-bg-card);
  border-radius: 24rpx 24rpx 0 0;
  overflow: hidden;
}

.conversation-item {
  display: flex;
  align-items: center;
  padding: 24rpx 32rpx;
  gap: 24rpx;
  position: relative;
}

.conversation-item::after {
  content: '';
  position: absolute;
  left: 120rpx;
  right: 32rpx;
  bottom: 0;
  height: 1rpx;
  background-color: var(--color-divider);
}

.conversation-item:last-child::after {
  display: none;
}

.conversation-item--pinned {
  background-color: var(--color-bg-input);
}

.conversation-item:active {
  background-color: var(--color-bg-hover);
}

.conv-avatar-wrapper {
  position: relative;
  flex-shrink: 0;
}

.online-dot {
  position: absolute;
  bottom: 2rpx;
  right: 2rpx;
  width: 18rpx;
  height: 18rpx;
  border-radius: 50%;
  background-color: var(--color-success);
  border: 3rpx solid var(--color-bg-card);
}

.conv-content {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 10rpx;
}

.conv-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.conv-name {
  flex: 1;
  font-size: 30rpx;
  color: var(--color-text-primary);
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.conv-name--unread {
  font-weight: 600;
}

.conv-time {
  flex-shrink: 0;
  font-size: 22rpx;
  color: var(--color-text-placeholder);
  margin-left: 16rpx;
}

.conv-bottom {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.conv-preview-wrapper {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 8rpx;
}

.conv-preview {
  flex: 1;
  font-size: 24rpx;
  color: var(--color-text-secondary);
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.unread-wrapper {
  flex-shrink: 0;
  margin-left: 12rpx;
}

.unread-dot {
  width: 16rpx;
  height: 16rpx;
  border-radius: 50%;
  background-color: var(--color-text-placeholder);
}

// 空状态
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding-top: 200rpx;
  gap: 16rpx;
}

.empty-icon-wrapper {
  width: 160rpx;
  height: 160rpx;
  border-radius: 50%;
  background-color: var(--color-bg-input);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 16rpx;
}

.empty-text {
  font-size: 32rpx;
  font-weight: 600;
  color: var(--color-text-secondary);
}

.empty-sub {
  font-size: 26rpx;
  color: var(--color-text-placeholder);
}

.empty-action {
  display: flex;
  align-items: center;
  gap: 8rpx;
  margin-top: 32rpx;
  padding: 16rpx 40rpx;
  background-color: var(--color-primary);
  border-radius: 40rpx;
}

.empty-action-text {
  font-size: 28rpx;
  color: #ffffff;
  font-weight: 500;
}

// 加载状态
.loading-state {
  display: flex;
  justify-content: center;
  padding-top: 200rpx;
}
</style>
