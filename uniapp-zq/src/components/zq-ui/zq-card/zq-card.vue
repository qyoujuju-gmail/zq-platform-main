<template>
  <view class="zq-card" :class="[
    { 'zq-card--shadow': shadow },
    { 'zq-card--border': border },
    { 'zq-card--full': full },
  ]" @click="$emit('click', $event)">
    <view v-if="title || $slots.header" class="zq-card__header">
      <slot name="header">
        <view class="zq-card__header-left">
          <zq-icon v-if="icon" :name="icon" :size="18" color="var(--color-text-primary)" class="zq-card__icon" />
          <text class="zq-card__title">{{ title }}</text>
        </view>
        <view v-if="extra || $slots.extra" class="zq-card__extra">
          <slot name="extra">
            <text class="zq-card__extra-text">{{ extra }}</text>
          </slot>
        </view>
      </slot>
    </view>
    <view v-if="thumb" class="zq-card__thumb">
      <image :src="thumb" mode="aspectFill" class="zq-card__thumb-img" />
    </view>
    <view class="zq-card__body">
      <slot />
    </view>
    <view v-if="$slots.footer" class="zq-card__footer">
      <slot name="footer" />
    </view>
  </view>
</template>

<script setup>
const props = defineProps({
  title: { type: String, default: '' },
  icon: { type: String, default: '' },
  extra: { type: String, default: '' },
  thumb: { type: String, default: '' },
  shadow: { type: Boolean, default: true },
  border: { type: Boolean, default: false },
  full: { type: Boolean, default: false },
})

defineEmits(['click'])
</script>

<style lang="scss" scoped>
.zq-card {
  background-color: var(--color-bg-card);
  border-radius: 16rpx;
  overflow: hidden;
  margin: 0 24rpx 24rpx;
}

.zq-card--full {
  margin-left: 0;
  margin-right: 0;
  border-radius: 0;
}

.zq-card--shadow {
  box-shadow: 0 2rpx 12rpx rgba(0, 0, 0, 0.04);
}

.zq-card--border {
  border: 1rpx solid var(--color-divider);
}

.zq-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 24rpx 32rpx;
  border-bottom: 1rpx solid var(--color-divider);
}

.zq-card__header-left {
  display: flex;
  align-items: center;
  flex: 1;
  min-width: 0;
}

.zq-card__icon {
  margin-right: 12rpx;
}

.zq-card__title {
  font-size: 30rpx;
  font-weight: 600;
  color: var(--color-text-primary);
  line-height: 1.4;
}

.zq-card__extra {
  flex-shrink: 0;
  margin-left: 16rpx;
}

.zq-card__extra-text {
  font-size: 24rpx;
  color: var(--color-text-secondary);
}

.zq-card__thumb {
  width: 100%;
}

.zq-card__thumb-img {
  width: 100%;
  height: 320rpx;
  display: block;
}

.zq-card__body {
  padding: 24rpx 24rpx;
}

.zq-card__footer {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  padding: 16rpx 32rpx;
  border-top: 1rpx solid var(--color-divider);
  gap: 16rpx;
}
</style>
