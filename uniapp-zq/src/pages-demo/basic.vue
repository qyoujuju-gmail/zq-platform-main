<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="t('demo.basic')" show-back />

    <view class="page-content">
      <!-- Button -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.button') }}</text>
        <view class="demo-block__content">
          <view class="demo-row">
            <zq-button type="primary" text="Primary" />
            <zq-button type="success" text="Success" />
            <zq-button type="warning" text="Warning" />
          </view>
          <view class="demo-row">
            <zq-button type="danger" text="Danger" />
            <zq-button type="info" text="Info" />
            <zq-button type="default" text="Default" />
          </view>
          <view class="demo-row">
            <zq-button type="primary" plain text="Plain" />
            <zq-button type="primary" round text="Round" />
            <zq-button type="primary" loading />
          </view>
          <view class="demo-row">
            <zq-button type="primary" size="mini" text="Mini" />
            <zq-button type="primary" size="small" text="Small" />
            <zq-button type="primary" size="large" text="Large" />
          </view>
          <view class="demo-row">
            <zq-button type="primary" icon="heart" text="Icon" />
            <zq-button type="primary" disabled text="Disabled" />
          </view>
          <zq-button type="primary" block text="Block Button" />
        </view>
      </view>

      <!-- Cell -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.cell') }}</text>
        <view class="demo-card">
          <zq-cell title="Title" value="Value" />
          <zq-cell title="Title" value="Value" label="Description" />
          <zq-cell title="Title" is-link />
          <zq-cell title="Title" value="Value" is-link />
          <zq-cell title="With Icon" icon="settings" is-link :border="false" />
        </view>
      </view>

      <!-- Tag -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.tag') }}</text>
        <view class="demo-block__content">
          <view class="demo-row">
            <zq-tag text="Default" />
            <zq-tag type="primary" text="Primary" />
            <zq-tag type="success" text="Success" />
            <zq-tag type="warning" text="Warning" />
            <zq-tag type="danger" text="Danger" />
          </view>
          <view class="demo-row">
            <zq-tag type="primary" plain text="Plain" />
            <zq-tag type="primary" round text="Round" />
            <zq-tag type="primary" mark text="Mark" />
          </view>
          <view class="demo-row">
            <zq-tag type="primary" size="small" text="Small" />
            <zq-tag type="primary" text="Normal" />
            <zq-tag type="primary" size="large" text="Large" />
          </view>
          <view class="demo-row">
            <zq-tag type="primary" closeable text="Closeable" />
            <zq-tag type="danger" closeable text="Close" />
          </view>
        </view>
      </view>

      <!-- Badge -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.badge') }}</text>
        <view class="demo-block__content">
          <view class="demo-row" style="gap: 48rpx;">
            <zq-badge :value="5">
              <view class="demo-badge-box" />
            </zq-badge>
            <zq-badge :value="10">
              <view class="demo-badge-box" />
            </zq-badge>
            <zq-badge :value="200" :max="99">
              <view class="demo-badge-box" />
            </zq-badge>
            <zq-badge dot>
              <view class="demo-badge-box" />
            </zq-badge>
          </view>
          <view class="demo-row" style="gap: 48rpx;">
            <zq-badge :value="1" type="primary">
              <view class="demo-badge-box" />
            </zq-badge>
            <zq-badge :value="2" type="success">
              <view class="demo-badge-box" />
            </zq-badge>
            <zq-badge :value="3" type="warning">
              <view class="demo-badge-box" />
            </zq-badge>
          </view>
        </view>
      </view>

      <!-- Divider -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.divider') }}</text>
        <view class="demo-block__content">
          <zq-divider />
          <zq-divider>Center</zq-divider>
          <zq-divider content-position="left">Left</zq-divider>
          <zq-divider content-position="right">Right</zq-divider>
          <zq-divider dashed>Dashed</zq-divider>
        </view>
      </view>

      <!-- Loading -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.loading') }}</text>
        <view class="demo-block__content">
          <view class="demo-row">
            <zq-loading type="zq" />
            <zq-loading type="spinner" />
            <zq-loading type="circular" />
          </view>
          <view class="demo-row">
            <zq-loading type="zq" :text="t('component.loadingText')" />
          </view>
          <view class="demo-row">
            <zq-loading type="zq" vertical :text="t('component.loadingText')" />
          </view>
          <zq-divider>ZQ</zq-divider>
          <view class="demo-row">
            <zq-loading type="zq" :size="60" />
            <zq-loading type="zq" :size="80" />
            <zq-loading type="zq" :size="100" />
          </view>
          <view class="demo-row">
            <zq-loading type="zq" :size="80" text="加载中..." />
          </view>
          <view class="demo-row">
            <zq-loading type="zq" :size="80" vertical text="加载中..." />
          </view>
          <view class="demo-row">
            <zq-loading type="zq" :size="80" color="var(--color-success)" text="成功色" />
            <zq-loading type="zq" :size="80" color="var(--color-warning)" text="警告色" />
            <zq-loading type="zq" :size="80" color="var(--color-error)" text="错误色" />
          </view>
          <view class="demo-row">
            <zq-loading type="zq" :size="80" color="gray" text="灰色" />
          </view>
        </view>
      </view>

      <!-- Empty -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.empty') }}</text>
        <view class="demo-card">
          <zq-empty />
        </view>
        <view class="demo-card" style="margin-top: 16rpx;">
          <zq-empty icon="search" :description="t('component.emptyDesc')">
            <zq-button type="primary" size="small" round text="Go Back" />
          </zq-empty>
        </view>
      </view>

      <!-- Overlay -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.overlay') }}</text>
        <view class="demo-block__content">
          <zq-button type="primary" text="Show Overlay" @click="showOverlay = true" />
          <zq-overlay :show="showOverlay" @click="showOverlay = false" />
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useTheme } from '../composables/useTheme'

const { t } = useI18n()
const { themeVars } = useTheme()

const showOverlay = ref(false)
</script>

<style lang="scss" scoped>
.page {
  min-height: 100vh;
  background-color: var(--color-bg-page);
}

.page-content {
  padding: 24rpx;
  padding-bottom: 80rpx;
}

.demo-block {
  margin-bottom: 32rpx;
}

.demo-block__title {
  font-size: 28rpx;
  font-weight: 600;
  color: var(--color-text-primary);
  padding: 0 8rpx 20rpx;
  display: block;
}

.demo-block__content {
  padding: 24rpx;
  background-color: var(--color-bg-card);
  border-radius: 16rpx;
}

.demo-card {
  border-radius: 16rpx;
  overflow: hidden;
}

.demo-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 16rpx;
  margin-bottom: 20rpx;

  &:last-child { margin-bottom: 0; }
}

.demo-badge-box {
  width: 80rpx;
  height: 80rpx;
  background-color: var(--color-bg-input);
  border-radius: 12rpx;
}
</style>
