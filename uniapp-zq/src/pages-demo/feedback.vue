<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="t('demo.feedback')" show-back />

    <view class="page-content">
      <!-- Popup -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.popup') }}</text>
        <view class="demo-block__content">
          <view class="demo-row">
            <zq-button type="primary" size="small" text="Center" @click="showPopupCenter = true" />
            <zq-button type="primary" size="small" text="Bottom" @click="showPopupBottom = true" />
            <zq-button type="primary" size="small" text="Top" @click="showPopupTop = true" />
          </view>
          <view class="demo-row">
            <zq-button type="primary" size="small" text="Left" @click="showPopupLeft = true" />
            <zq-button type="primary" size="small" text="Right" @click="showPopupRight = true" />
            <zq-button type="primary" size="small" text="Round Bottom" @click="showPopupRound = true" />
          </view>
        </view>

        <zq-popup v-model:show="showPopupCenter" closeable>
          <view class="popup-demo-content">
            <text class="popup-demo-text">Center Popup</text>
          </view>
        </zq-popup>

        <zq-popup v-model:show="showPopupBottom" position="bottom" round>
          <view class="popup-demo-bottom">
            <text class="popup-demo-title">Bottom Popup</text>
            <text class="popup-demo-desc">This is a bottom popup with round corners</text>
            <zq-button type="primary" block text="Confirm" @click="showPopupBottom = false" />
          </view>
        </zq-popup>

        <zq-popup v-model:show="showPopupTop" position="top">
          <view class="popup-demo-top">
            <text class="popup-demo-text">Top Popup</text>
          </view>
        </zq-popup>

        <zq-popup v-model:show="showPopupLeft" position="left">
          <view class="popup-demo-side">
            <text class="popup-demo-text">Left Popup</text>
          </view>
        </zq-popup>

        <zq-popup v-model:show="showPopupRight" position="right">
          <view class="popup-demo-side">
            <text class="popup-demo-text">Right Popup</text>
          </view>
        </zq-popup>

        <zq-popup v-model:show="showPopupRound" position="bottom" round closeable title="Title">
          <view class="popup-demo-bottom">
            <text class="popup-demo-desc">Round bottom popup with title and close button</text>
            <zq-button type="primary" block text="Close" @click="showPopupRound = false" />
          </view>
        </zq-popup>
      </view>

      <!-- ActionSheet -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.actionSheet') }}</text>
        <view class="demo-block__content">
          <view class="demo-row">
            <zq-button type="primary" size="small" text="Basic" @click="showActionSheet1 = true" />
            <zq-button type="primary" size="small" text="With Title" @click="showActionSheet2 = true" />
            <zq-button type="primary" size="small" text="With Status" @click="showActionSheet3 = true" />
          </view>
        </view>

        <zq-action-sheet
          v-model:show="showActionSheet1"
          :actions="actions1"
          :cancel-text="t('common.cancel')"
          @select="onActionSelect"
        />

        <zq-action-sheet
          v-model:show="showActionSheet2"
          title="Title"
          description="Description text"
          :actions="actions1"
          :cancel-text="t('common.cancel')"
        />

        <zq-action-sheet
          v-model:show="showActionSheet3"
          :actions="actions2"
          :cancel-text="t('common.cancel')"
        />
      </view>

      <!-- NoticeBar -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.noticeBar') }}</text>
        <view class="demo-block__content" style="padding: 0;">
          <zq-notice-bar text="This is a warning notice bar message." />
          <view style="height: 16rpx;" />
          <zq-notice-bar type="primary" text="This is a primary notice bar." />
          <view style="height: 16rpx;" />
          <zq-notice-bar type="success" text="This is a success notice bar." left-icon="check-circle" />
          <view style="height: 16rpx;" />
          <zq-notice-bar type="danger" text="This is a danger notice bar." left-icon="alert-circle" mode="closeable" />
          <view style="height: 16rpx;" />
          <zq-notice-bar text="Link mode notice bar." mode="link" />
          <view style="height: 16rpx;" />
          <zq-notice-bar text="This is a long scrollable notice bar message that will scroll horizontally." scrollable />
          <view style="height: 16rpx;" />
          <zq-notice-bar wrapable text="This is a wrapable notice bar. It can display multiple lines of text content when the text is too long." />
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

const showPopupCenter = ref(false)
const showPopupBottom = ref(false)
const showPopupTop = ref(false)
const showPopupLeft = ref(false)
const showPopupRight = ref(false)
const showPopupRound = ref(false)

const showActionSheet1 = ref(false)
const showActionSheet2 = ref(false)
const showActionSheet3 = ref(false)

const actions1 = [
  { name: 'Option 1' },
  { name: 'Option 2' },
  { name: 'Option 3' },
]

const actions2 = [
  { name: 'Option 1', subname: 'Description' },
  { name: 'Option 2', subname: 'Description' },
  { name: 'Disabled', disabled: true },
  { name: 'Danger', color: 'var(--color-error)' },
]

function onActionSelect({ item, index }) {
  uni.showToast({ title: `Selected: ${item.name}`, icon: 'none' })
}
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

.demo-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 16rpx;
  margin-bottom: 20rpx;

  &:last-child { margin-bottom: 0; }
}

.popup-demo-content {
  padding: 80rpx 48rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}

.popup-demo-text {
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.popup-demo-bottom {
  padding: 32rpx;
}

.popup-demo-title {
  display: block;
  font-size: 32rpx;
  font-weight: 600;
  color: var(--color-text-primary);
  margin-bottom: 16rpx;
}

.popup-demo-desc {
  display: block;
  font-size: 26rpx;
  color: var(--color-text-secondary);
  margin-bottom: 32rpx;
  line-height: 1.5;
}

.popup-demo-top {
  padding: 48rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}

.popup-demo-side {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 48rpx;
}
</style>
