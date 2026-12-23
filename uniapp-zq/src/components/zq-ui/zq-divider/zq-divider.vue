<template>
  <view class="zq-divider" :class="[{ 'zq-divider--hairline': hairline }, { 'zq-divider--dashed': dashed }]">
    <view v-if="$slots.default" class="zq-divider__content" :class="[`zq-divider__content--${contentPosition}`]">
      <view class="zq-divider__line zq-divider__line--left" />
      <text class="zq-divider__text"><slot /></text>
      <view class="zq-divider__line zq-divider__line--right" />
    </view>
    <view v-else class="zq-divider__line" />
  </view>
</template>

<script setup>
defineProps({
  hairline: { type: Boolean, default: true },
  dashed: { type: Boolean, default: false },
  contentPosition: {
    type: String,
    default: 'center',
    validator: (v) => ['left', 'center', 'right'].includes(v),
  },
})
</script>

<style lang="scss" scoped>
.zq-divider {
  display: flex;
  align-items: center;
  margin: 32rpx 0;
}

.zq-divider__line {
  flex: 1;
  height: 2rpx;
  background-color: var(--color-divider);
}

.zq-divider--hairline .zq-divider__line {
  height: 1rpx;
}

.zq-divider--dashed .zq-divider__line {
  background-color: transparent;
  border-top: 2rpx dashed var(--color-divider);
  height: 0;
}

.zq-divider__content {
  display: flex;
  align-items: center;
  width: 100%;
}

.zq-divider__text {
  padding: 0 24rpx;
  font-size: 24rpx;
  color: var(--color-text-secondary);
  white-space: nowrap;
}

.zq-divider__content--left .zq-divider__line--left { max-width: 10%; }
.zq-divider__content--right .zq-divider__line--right { max-width: 10%; }
</style>
