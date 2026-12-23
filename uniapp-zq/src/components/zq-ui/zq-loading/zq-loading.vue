<template>
  <view class="zq-loading" :class="[{ 'zq-loading--vertical': vertical }]">
    <view class="zq-loading__spinner" :class="[`zq-loading__spinner--${type}`]" :style="spinnerStyle">
      <view v-if="type === 'spinner'" class="zq-loading__spinner-lines">
        <view v-for="i in 12" :key="i" class="zq-loading__spinner-line" />
      </view>
      <view v-else-if="type === 'zq'" class="zq-loading__zq">
        <view class="zq-loading__zq-dot zq-loading__zq-dot--1" :style="dotStyle" />
        <view class="zq-loading__zq-dot zq-loading__zq-dot--2" :style="dotStyle" />
        <view class="zq-loading__zq-dot zq-loading__zq-dot--3" :style="dotStyle" />
      </view>
      <view v-else class="zq-loading__circular" />
    </view>
    <text v-if="$slots.default || text" class="zq-loading__text" :style="textStyle">
      <slot>{{ text }}</slot>
    </text>
  </view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  type: {
    type: String,
    default: 'circular',
    validator: (v) => ['circular', 'spinner', 'zq'].includes(v),
  },
  size: { type: [Number, String], default: 80 },
  color: { type: String, default: '' },
  text: { type: String, default: '' },
  textSize: { type: [Number, String], default: 24 },
  vertical: { type: Boolean, default: false },
})

const spinnerStyle = computed(() => ({
  width: props.type === 'zq' ? 'auto' : `${props.size}rpx`,
  height: props.type === 'zq' ? 'auto' : `${props.size}rpx`,
  borderColor: props.color || undefined,
}))

const dotSize = computed(() => Math.round(Number(props.size) * 0.28))

const dotStyle = computed(() => {
  let bgColor = props.color || undefined
  if (props.color === 'gray') {
    bgColor = '#8e8e93'
  }
  return {
    width: `${dotSize.value}rpx`,
    height: `${dotSize.value}rpx`,
    backgroundColor: bgColor,
  }
})

const textStyle = computed(() => ({
  fontSize: `${props.textSize}rpx`,
  color: props.color || undefined,
}))
</script>

<style lang="scss" scoped>
.zq-loading {
  display: inline-flex;
  align-items: center;
  gap: 16rpx;
}

.zq-loading--vertical {
  flex-direction: column;
}

.zq-loading__spinner {
  flex-shrink: 0;
}

.zq-loading__circular {
  width: 100%;
  height: 100%;
  border: 3rpx solid var(--color-border);
  border-top-color: var(--color-primary);
  border-radius: 50%;
  animation: zq-loading-spin 0.8s linear infinite;
  box-sizing: border-box;
}

.zq-loading__spinner-lines {
  position: relative;
  width: 100%;
  height: 100%;
  animation: zq-loading-spin 0.8s steps(12) infinite;
}

.zq-loading__spinner-line {
  position: absolute;
  top: 0;
  left: 50%;
  width: 4rpx;
  height: 25%;
  margin-left: -2rpx;
  border-radius: 999rpx;
  background-color: var(--color-text-placeholder);
  transform-origin: center bottom;
}

.zq-loading__spinner-line:nth-child(1) { transform: rotate(0deg) translateY(-130%); opacity: 1; }
.zq-loading__spinner-line:nth-child(2) { transform: rotate(30deg) translateY(-130%); opacity: 0.92; }
.zq-loading__spinner-line:nth-child(3) { transform: rotate(60deg) translateY(-130%); opacity: 0.83; }
.zq-loading__spinner-line:nth-child(4) { transform: rotate(90deg) translateY(-130%); opacity: 0.75; }
.zq-loading__spinner-line:nth-child(5) { transform: rotate(120deg) translateY(-130%); opacity: 0.67; }
.zq-loading__spinner-line:nth-child(6) { transform: rotate(150deg) translateY(-130%); opacity: 0.58; }
.zq-loading__spinner-line:nth-child(7) { transform: rotate(180deg) translateY(-130%); opacity: 0.5; }
.zq-loading__spinner-line:nth-child(8) { transform: rotate(210deg) translateY(-130%); opacity: 0.42; }
.zq-loading__spinner-line:nth-child(9) { transform: rotate(240deg) translateY(-130%); opacity: 0.33; }
.zq-loading__spinner-line:nth-child(10) { transform: rotate(270deg) translateY(-130%); opacity: 0.25; }
.zq-loading__spinner-line:nth-child(11) { transform: rotate(300deg) translateY(-130%); opacity: 0.17; }
.zq-loading__spinner-line:nth-child(12) { transform: rotate(330deg) translateY(-130%); opacity: 0.08; }

@keyframes zq-loading-spin {
  to { transform: rotate(360deg); }
}

/* ── ZQ 品牌加载 ── */
.zq-loading__zq {
  display: flex;
  align-items: flex-end;
  gap: 10rpx;
  height: 60rpx;
}

.zq-loading__zq-dot {
  border-radius: 50%;
  background-color: var(--color-primary);
  flex-shrink: 0;
}

.zq-loading__zq-dot--1 {
  animation: zq-dot-bounce 1.2s cubic-bezier(0.36, 0.07, 0.19, 0.97) 0s infinite;
}

.zq-loading__zq-dot--2 {
  animation: zq-dot-bounce 1.2s cubic-bezier(0.36, 0.07, 0.19, 0.97) 0.18s infinite;
}

.zq-loading__zq-dot--3 {
  animation: zq-dot-bounce 1.2s cubic-bezier(0.36, 0.07, 0.19, 0.97) 0.36s infinite;
}

@keyframes zq-dot-bounce {
  0%, 80%, 100% {
    transform: translateY(0) scale(1);
    opacity: 0.5;
  }
  40% {
    transform: translateY(-200%) scale(1.1);
    opacity: 1;
  }
}

.zq-loading__text {
  font-size: 28rpx;
  color: var(--color-text-secondary);
  line-height: 1.4;
}
</style>
