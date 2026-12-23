<template>
  <view class="zq-badge">
    <slot />
    <view
      v-if="showBadge"
      class="zq-badge__content"
      :class="[
        { 'zq-badge__content--dot': dot },
        { 'zq-badge__content--fixed': $slots.default },
        `zq-badge__content--${type}`,
      ]"
      :style="customStyle"
    >
      <text v-if="!dot" class="zq-badge__text">{{ displayValue }}</text>
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  value: { type: [Number, String], default: '' },
  max: { type: Number, default: 99 },
  dot: { type: Boolean, default: false },
  showZero: { type: Boolean, default: false },
  type: {
    type: String,
    default: 'danger',
    validator: (v) => ['primary', 'success', 'warning', 'danger', 'info'].includes(v),
  },
  offset: { type: Array, default: () => [] },
})

const showBadge = computed(() => {
  if (props.dot) return true
  if (props.value === '' || props.value === null || props.value === undefined) return false
  if (typeof props.value === 'number' && props.value === 0) return props.showZero
  return true
})

const displayValue = computed(() => {
  if (typeof props.value === 'number' && props.max && props.value > props.max) {
    return `${props.max}+`
  }
  return String(props.value)
})

const customStyle = computed(() => {
  if (props.offset && props.offset.length === 2) {
    return {
      top: `${props.offset[0]}rpx`,
      right: `${props.offset[1]}rpx`,
    }
  }
  return {}
})
</script>

<style lang="scss" scoped>
.zq-badge {
  position: relative;
  display: inline-flex;
}

.zq-badge__content {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 32rpx;
  height: 32rpx;
  padding: 0 8rpx;
  font-size: 20rpx;
  font-weight: 500;
  color: #ffffff;
  border-radius: 999rpx;
  box-sizing: border-box;
}

.zq-badge__content--fixed {
  position: absolute;
  top: 0;
  right: 0;
  transform: translate(50%, -50%);
}

.zq-badge__content--dot {
  min-width: 16rpx;
  width: 16rpx;
  height: 16rpx;
  padding: 0;
  border-radius: 50%;
}

.zq-badge__content--danger { background-color: var(--color-error); }
.zq-badge__content--primary { background-color: var(--color-primary); }
.zq-badge__content--success { background-color: var(--color-success); }
.zq-badge__content--warning { background-color: var(--color-warning); }
.zq-badge__content--info { background-color: var(--color-info); }

.zq-badge__text {
  line-height: 1;
  font-size: 20rpx;
}
</style>
