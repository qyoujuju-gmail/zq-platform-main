<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="t('notification.announcementDetail')" show-back />

    <!-- 加载中 -->
    <view v-if="loading" class="loading-state">
      <view class="skeleton-card">
        <view class="skeleton-line skeleton-line--h1" />
        <view class="skeleton-meta">
          <view class="skeleton-line skeleton-line--meta" />
          <view class="skeleton-line skeleton-line--meta" />
        </view>
        <view class="skeleton-divider" />
        <view v-for="i in 6" :key="i" class="skeleton-line" :class="`skeleton-line--p${i % 3}`" />
      </view>
    </view>

    <!-- 内容 -->
    <scroll-view
      v-else-if="detail"
      class="content-scroll"
      scroll-y
      :show-scrollbar="false"
      :style="{ height: scrollHeight + 'px' }"
    >
      <view class="detail-card">
        <!-- 优先级标签 -->
        <view v-if="detail.priority > 0 || detail.is_top" class="badge-row">
          <view v-if="detail.is_top" class="badge badge--top">
            <zq-icon name="pin" :size="12" color="var(--color-primary)" />
            <text class="badge-text badge-text--top">{{ t('notification.pinned') }}</text>
          </view>
          <view v-if="detail.priority === 2" class="badge badge--urgent">
            <zq-icon name="alert-circle" :size="12" color="var(--color-error)" />
            <text class="badge-text badge-text--urgent">{{ t('notification.urgent') }}</text>
          </view>
          <view v-else-if="detail.priority === 1" class="badge badge--important">
            <zq-icon name="alert-triangle" :size="12" color="var(--color-warning)" />
            <text class="badge-text badge-text--important">{{ t('notification.important') }}</text>
          </view>
        </view>

        <!-- 标题 -->
        <text class="detail-title">{{ detail.title }}</text>

        <!-- 元信息 -->
        <view class="meta-row">
          <view class="meta-item">
            <zq-icon name="user" :size="14" color="var(--color-text-placeholder)" />
            <text class="meta-text">{{ detail.publisher_name }}</text>
          </view>
          <view class="meta-item">
            <zq-icon name="clock" :size="14" color="var(--color-text-placeholder)" />
            <text class="meta-text">{{ formatFullTime(detail.publish_time) }}</text>
          </view>
        </view>

        <zq-divider />

        <!-- 正文 -->
        <rich-text :nodes="detail.content" class="detail-content" />
      </view>
    </scroll-view>

    <!-- 错误/空状态 -->
    <view v-else class="empty-state">
      <zq-empty :description="t('notification.announcementNotFound')" />
    </view>
  </view>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { useTheme } from '@/composables/useTheme'
import { getAnnouncementDetailApi } from '@/api/message'
import { getContentHeight } from '@/utils/platform'

const { t } = useI18n()
const { themeVars } = useTheme()

const loading = ref(true)
const detail = ref(null)

const scrollHeight = getContentHeight(true, false)

onMounted(async () => {
  const pages = getCurrentPages()
  const currentPage = pages[pages.length - 1]
  const id = currentPage.$page?.options?.id || currentPage.options?.id
  if (!id) {
    loading.value = false
    return
  }
  try {
    detail.value = await getAnnouncementDetailApi(id)
  } catch (e) {
    console.error('加载公告详情失败', e)
  } finally {
    loading.value = false
  }
})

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

.loading-state {
  padding: 24rpx;
}

.skeleton-card {
  background-color: var(--color-bg-card);
  border-radius: 24rpx;
  padding: 40rpx;
  display: flex;
  flex-direction: column;
  gap: 20rpx;
}

.skeleton-line {
  border-radius: 8rpx;
  background-color: var(--color-bg-input);
  animation: skeleton-pulse 1.5s ease-in-out infinite;
}

.skeleton-line--h1 { height: 40rpx; width: 75%; }
.skeleton-meta { display: flex; gap: 24rpx; }
.skeleton-line--meta { height: 24rpx; width: 120rpx; }
.skeleton-divider { height: 1rpx; background-color: var(--color-divider); margin: 8rpx 0; }
.skeleton-line--p0 { height: 24rpx; width: 100%; }
.skeleton-line--p1 { height: 24rpx; width: 90%; }
.skeleton-line--p2 { height: 24rpx; width: 70%; }

@keyframes skeleton-pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

.content-scroll {
  background-color: var(--color-bg-page);
}

.detail-card {
  margin: 24rpx;
  background-color: var(--color-bg-card);
  border-radius: 24rpx;
  padding: 40rpx;
  margin-bottom: 48rpx;
}

.badge-row {
  display: flex;
  gap: 12rpx;
  flex-wrap: wrap;
  margin-bottom: 24rpx;
}

.badge {
  display: flex;
  align-items: center;
  gap: 8rpx;
  padding: 6rpx 18rpx;
  border-radius: 20rpx;
}

.badge--top { background-color: rgba(99, 102, 241, 0.1); }
.badge--urgent { background-color: rgba(239, 68, 68, 0.1); }
.badge--important { background-color: rgba(245, 158, 11, 0.1); }

.badge-text { font-size: 22rpx; }
.badge-text--top { color: var(--color-primary); }
.badge-text--urgent { color: var(--color-error); }
.badge-text--important { color: var(--color-warning); }

.detail-title {
  display: block;
  font-size: 36rpx;
  font-weight: 700;
  color: var(--color-text-primary);
  line-height: 1.5;
  margin-bottom: 24rpx;
}

.meta-row {
  display: flex;
  align-items: center;
  gap: 32rpx;
  flex-wrap: wrap;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 8rpx;
}

.meta-text {
  font-size: 24rpx;
  color: var(--color-text-placeholder);
}

.detail-content {
  font-size: 28rpx;
  color: var(--color-text-primary);
  line-height: 1.9;
}

.empty-state {
  display: flex;
  justify-content: center;
  padding-top: 160rpx;
}
</style>
