<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="t('common.theme')" show-back />

    <view class="page-content">
      <view class="card" style="border-radius: 40rpx; overflow: hidden; margin-bottom: 32rpx;">
        <zq-cell :title="t('common.followSystem')" icon="monitor" clickable @click="selectTheme('system')">
          <template #right-icon>
            <zq-icon v-if="appStore.themeMode === 'system'" name="check" :size="20" color="var(--color-primary)" />
          </template>
        </zq-cell>
        
        <zq-cell :title="t('common.light')" icon="sun" clickable @click="selectTheme('light')">
          <template #right-icon>
            <zq-icon v-if="appStore.themeMode === 'light'" name="check" :size="20" color="var(--color-primary)" />
          </template>
        </zq-cell>
        
        <zq-cell :title="t('common.dark')" icon="moon" clickable :border="false" @click="selectTheme('dark')">
          <template #right-icon>
            <zq-icon v-if="appStore.themeMode === 'dark'" name="check" :size="20" color="var(--color-primary)" />
          </template>
        </zq-cell>
      </view>

      <!-- 预览 -->
      <view class="preview-section">
        <text class="preview-title">{{ t('common.theme') }}</text>
        <view class="preview-cards">
          <view class="preview-card preview-light" @click="selectTheme('light')">
            <view class="preview-header-bar" />
            <view class="preview-body">
              <view class="preview-line" />
              <view class="preview-line short" />
            </view>
            <text class="preview-label">{{ t('common.light') }}</text>
          </view>
          <view class="preview-card preview-dark" @click="selectTheme('dark')">
            <view class="preview-header-bar" />
            <view class="preview-body">
              <view class="preview-line" />
              <view class="preview-line short" />
            </view>
            <text class="preview-label">{{ t('common.dark') }}</text>
          </view>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { useI18n } from 'vue-i18n'
import { useAppStore } from '../stores/app'
import { useTheme } from '../composables/useTheme'

const { t } = useI18n()
const appStore = useAppStore()
const { themeVars } = useTheme()

function selectTheme(mode) {
  appStore.setThemeMode(mode)
  uni.showToast({
    title: t('common.success'),
    icon: 'none',
    duration: 1000,
  })
}
</script>

<style lang="scss" scoped>
.page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
}

.page-content {
  padding: 24rpx;
}

.preview-section {
  padding: 0 8rpx;
}

.preview-title {
  font-size: 26rpx;
  color: var(--color-text-secondary);
  margin-bottom: 20rpx;
}

.preview-cards {
  display: flex;
  gap: 24rpx;
}

.preview-card {
  flex: 1;
  border-radius: 16rpx;
  overflow: hidden;
  border: 4rpx solid transparent;
  padding-bottom: 16rpx;
}

.preview-light {
  background-color: #f3f4f6;
  border-color: var(--color-border);
}

.preview-light .preview-header-bar {
  height: 40rpx;
  background-color: #ffffff;
  margin-bottom: 16rpx;
}

.preview-light .preview-body {
  padding: 0 16rpx;
}

.preview-light .preview-line {
  height: 16rpx;
  background-color: #d1d5db;
  border-radius: 8rpx;
  margin-bottom: 12rpx;
}

.preview-light .preview-line.short {
  width: 60%;
}

.preview-light .preview-label {
  font-size: 22rpx;
  color: #374151;
  text-align: center;
  display: block;
  margin-top: 12rpx;
}

.preview-dark {
  background-color: #0f172a;
  border-color: #334155;
}

.preview-dark .preview-header-bar {
  height: 40rpx;
  background-color: #1e293b;
  margin-bottom: 16rpx;
}

.preview-dark .preview-body {
  padding: 0 16rpx;
}

.preview-dark .preview-line {
  height: 16rpx;
  background-color: #475569;
  border-radius: 8rpx;
  margin-bottom: 12rpx;
}

.preview-dark .preview-line.short {
  width: 60%;
}

.preview-dark .preview-label {
  font-size: 22rpx;
  color: #e5e7eb;
  text-align: center;
  display: block;
  margin-top: 12rpx;
}
</style>
