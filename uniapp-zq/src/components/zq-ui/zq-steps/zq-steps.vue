<template>
  <view class="zq-steps" :class="[`zq-steps--${direction}`]">
    <view
      v-for="(item, index) in steps"
      :key="index"
      class="zq-steps__item"
      :class="[
        { 'zq-steps__item--active': index === active },
        { 'zq-steps__item--finish': index < active },
      ]"
    >
      <view class="zq-steps__icon">
        <view v-if="index < active" class="zq-steps__icon-inner zq-steps__icon-inner--finish">
          <zq-icon name="check" :size="12" color="#ffffff" />
        </view>
        <view v-else-if="index === active" class="zq-steps__icon-inner zq-steps__icon-inner--active">
          <text class="zq-steps__icon-text">{{ index + 1 }}</text>
        </view>
        <view v-else class="zq-steps__icon-inner zq-steps__icon-inner--wait">
          <text class="zq-steps__icon-text">{{ index + 1 }}</text>
        </view>
      </view>
      <view class="zq-steps__content">
        <text class="zq-steps__title" :class="[
          { 'zq-steps__title--active': index === active },
          { 'zq-steps__title--finish': index < active },
        ]">{{ item.title || item }}</text>
        <text v-if="item.desc" class="zq-steps__desc">{{ item.desc }}</text>
      </view>
      <view v-if="index < steps.length - 1" class="zq-steps__line" :class="[{ 'zq-steps__line--finish': index < active }]" />
    </view>
  </view>
</template>

<script setup>
defineProps({
  steps: { type: Array, default: () => [] },
  active: { type: Number, default: 0 },
  direction: { type: String, default: 'horizontal', validator: (v) => ['horizontal', 'vertical'].includes(v) },
})
</script>

<style lang="scss" scoped>
.zq-steps--horizontal {
  display: flex;
  align-items: flex-start;
}

.zq-steps--horizontal .zq-steps__item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  position: relative;
}

.zq-steps__icon {
  position: relative;
  z-index: 1;
  margin-bottom: 12rpx;
}

.zq-steps__icon-inner {
  width: 44rpx;
  height: 44rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.zq-steps__icon-inner--finish {
  background-color: var(--color-primary);
}

.zq-steps__icon-inner--active {
  background-color: var(--color-primary);
}

.zq-steps__icon-inner--wait {
  background-color: var(--color-bg-input);
}

.zq-steps__icon-text {
  font-size: 22rpx;
  font-weight: 600;
  color: #ffffff;
}

.zq-steps__icon-inner--wait .zq-steps__icon-text {
  color: var(--color-text-placeholder);
}

.zq-steps__content {
  text-align: center;
}

.zq-steps__title {
  font-size: 24rpx;
  color: var(--color-text-placeholder);
  line-height: 1.4;
}

.zq-steps__title--active {
  color: var(--color-primary);
  font-weight: 500;
}

.zq-steps__title--finish {
  color: var(--color-text-primary);
}

.zq-steps__desc {
  display: block;
  font-size: 22rpx;
  color: var(--color-text-placeholder);
  margin-top: 4rpx;
}

/* Horizontal line */
.zq-steps--horizontal .zq-steps__line {
  position: absolute;
  top: 22rpx;
  left: 50%;
  width: 100%;
  height: 2rpx;
  background-color: var(--color-border);
}

.zq-steps--horizontal .zq-steps__line--finish {
  background-color: var(--color-primary);
}

/* Vertical */
.zq-steps--vertical .zq-steps__item {
  display: flex;
  flex-direction: row;
  position: relative;
  padding-bottom: 32rpx;
}

.zq-steps--vertical .zq-steps__icon {
  margin-bottom: 0;
  margin-right: 16rpx;
}

.zq-steps--vertical .zq-steps__content {
  text-align: left;
  flex: 1;
}

.zq-steps--vertical .zq-steps__line {
  position: absolute;
  top: 44rpx;
  left: 22rpx;
  width: 2rpx;
  height: calc(100% - 44rpx);
  background-color: var(--color-border);
}

.zq-steps--vertical .zq-steps__line--finish {
  background-color: var(--color-primary);
}
</style>
