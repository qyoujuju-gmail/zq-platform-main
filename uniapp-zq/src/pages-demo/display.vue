<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="t('demo.display')" show-back />

    <view class="page-content">
      <!-- Card -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.card') }}</text>
        <zq-card title="Basic Card" icon="file-text">
          <text class="card-demo-text">This is a basic card with title and icon.</text>
        </zq-card>
        <zq-card title="Card with Extra" extra="More">
          <text class="card-demo-text">Card with extra action in header.</text>
          <template #footer>
            <zq-button type="primary" size="mini" text="Action" />
          </template>
        </zq-card>
        <zq-card title="Border Card" :shadow="false" border>
          <text class="card-demo-text">Card with border style instead of shadow.</text>
        </zq-card>
      </view>

      <!-- Avatar -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.avatar') }}</text>
        <view class="demo-block__content">
          <view class="demo-row">
            <zq-avatar size="mini" icon="user" />
            <zq-avatar size="small" icon="user" />
            <zq-avatar size="normal" icon="user" />
            <zq-avatar size="large" icon="user" />
          </view>
          <view class="demo-row">
            <zq-avatar text="A" />
            <zq-avatar text="ZQ" bg-color="var(--color-success)" />
            <zq-avatar text="UI" bg-color="var(--color-warning)" />
            <zq-avatar icon="user" bg-color="var(--color-error)" />
          </view>
          <view class="demo-row">
            <zq-avatar shape="square" icon="user" />
            <zq-avatar shape="square" text="SQ" bg-color="var(--color-info)" />
          </view>
        </view>
      </view>

      <!-- Progress -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.progress') }}</text>
        <view class="demo-block__content">
          <text class="demo-label">Basic</text>
          <zq-progress :percentage="50" />
          <text class="demo-label">Custom Color</text>
          <zq-progress :percentage="75" color="var(--color-success)" />
          <text class="demo-label">Stroke Width</text>
          <zq-progress :percentage="60" :stroke-width="16" />
          <text class="demo-label">Inactive</text>
          <zq-progress :percentage="40" inactive />
          <text class="demo-label">Custom Text</text>
          <zq-progress :percentage="progressVal" :pivot-text="`${progressVal}/100`" />
          <view style="margin-top: 16rpx;">
            <zq-button type="primary" size="mini" icon="minus" @click="progressVal = Math.max(0, progressVal - 10)" />
            <zq-button type="primary" size="mini" icon="plus" @click="progressVal = Math.min(100, progressVal + 10)" />
          </view>
        </view>
      </view>

      <!-- Skeleton -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.skeleton') }}</text>
        <view class="demo-card">
          <zq-skeleton :loading="skeletonLoading" :row="3" title avatar>
            <view class="skeleton-content">
              <zq-avatar icon="user" />
              <view style="margin-left: 16rpx; flex: 1;">
                <text class="skeleton-title">Title Content</text>
                <text class="skeleton-desc">This is the loaded content that replaces the skeleton.</text>
              </view>
            </view>
          </zq-skeleton>
        </view>
        <view style="margin-top: 16rpx;">
          <zq-button type="primary" size="small" :text="skeletonLoading ? 'Show Content' : 'Show Skeleton'" @click="skeletonLoading = !skeletonLoading" />
        </view>
      </view>

      <!-- Steps -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.steps') }}</text>
        <view class="demo-block__content">
          <text class="demo-label">Horizontal</text>
          <zq-steps :steps="stepsData" :active="stepsActive" />
          <view class="demo-row" style="margin-top: 24rpx;">
            <zq-button type="primary" size="mini" text="Prev" @click="stepsActive = Math.max(0, stepsActive - 1)" />
            <zq-button type="primary" size="mini" text="Next" @click="stepsActive = Math.min(3, stepsActive + 1)" />
          </view>
        </view>
        <view class="demo-block__content" style="margin-top: 16rpx;">
          <text class="demo-label">Vertical</text>
          <zq-steps :steps="stepsDataVertical" :active="1" direction="vertical" />
        </view>
      </view>

      <!-- Collapse -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.collapse') }}</text>
        <view class="demo-card">
          <zq-collapse title="Section 1" icon="info" expanded>
            This is the content of section 1. You can put any content here.
          </zq-collapse>
          <zq-collapse title="Section 2" icon="settings">
            This is the content of section 2. It supports any Vue components.
          </zq-collapse>
          <zq-collapse title="Section 3" icon="star" :border="false">
            This is the content of section 3. Collapse panels are great for FAQs.
          </zq-collapse>
        </view>
      </view>

      <!-- CountDown -->
      <view class="demo-block">
        <text class="demo-block__title">{{ t('demo.countDown') }}</text>
        <view class="demo-block__content">
          <text class="demo-label">Basic (HH:mm:ss)</text>
          <zq-count-down :time="countDownTime" />
          <text class="demo-label">Custom Format</text>
          <zq-count-down :time="countDownTime" format="DD:HH:mm:ss" />
          <text class="demo-label">Custom Slot</text>
          <zq-count-down :time="countDownTime" v-slot="{ time }">
            <view class="countdown-custom">
              <view class="countdown-block">{{ String(time.hours).padStart(2, '0') }}</view>
              <text class="countdown-colon">:</text>
              <view class="countdown-block">{{ String(time.minutes).padStart(2, '0') }}</view>
              <text class="countdown-colon">:</text>
              <view class="countdown-block">{{ String(time.seconds).padStart(2, '0') }}</view>
            </view>
          </zq-count-down>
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

const progressVal = ref(60)
const skeletonLoading = ref(true)
const stepsActive = ref(1)

const stepsData = [
  { title: 'Step 1' },
  { title: 'Step 2' },
  { title: 'Step 3' },
  { title: 'Step 4' },
]

const stepsDataVertical = [
  { title: 'Order Placed', desc: '2024-01-01 10:00' },
  { title: 'Processing', desc: '2024-01-02 14:30' },
  { title: 'Shipped', desc: 'Pending' },
]

const countDownTime = 30 * 60 * 60 * 1000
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

.demo-label {
  display: block;
  font-size: 24rpx;
  color: var(--color-text-secondary);
  margin-bottom: 12rpx;
  margin-top: 16rpx;

  &:first-child { margin-top: 0; }
}

.skeleton-content {
  display: flex;
  align-items: flex-start;
  padding: 24rpx;
}

.skeleton-title {
  display: block;
  font-size: 28rpx;
  font-weight: 600;
  color: var(--color-text-primary);
  margin-bottom: 8rpx;
}

.skeleton-desc {
  display: block;
  font-size: 24rpx;
  color: var(--color-text-secondary);
  line-height: 1.5;
}

.countdown-custom {
  display: flex;
  align-items: center;
  gap: 8rpx;
}

.countdown-block {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 56rpx;
  height: 56rpx;
  background-color: var(--color-primary);
  color: #ffffff;
  font-size: 26rpx;
  font-weight: 600;
  border-radius: 8rpx;
}

.countdown-colon {
  font-size: 28rpx;
  font-weight: 600;
  color: var(--color-primary);
}

.card-demo-text {
  font-size: 26rpx;
  color: var(--color-text-secondary);
  line-height: 1.6;
}
</style>
