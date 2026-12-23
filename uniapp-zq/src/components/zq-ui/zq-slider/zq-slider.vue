<template>
  <view class="zq-slider" :class="[{ 'zq-slider--disabled': disabled }]" @click="handleClick">
    <view class="zq-slider__bar" ref="barRef">
      <view class="zq-slider__track" :style="trackStyle" />
      <view class="zq-slider__thumb" :style="thumbStyle" @touchstart="onTouchStart" @touchmove.stop.prevent="onTouchMove" @touchend="onTouchEnd">
        <view class="zq-slider__thumb-btn" />
      </view>
    </view>
    <text v-if="showValue" class="zq-slider__value">{{ currentValue }}</text>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  modelValue: { type: Number, default: 0 },
  min: { type: Number, default: 0 },
  max: { type: Number, default: 100 },
  step: { type: Number, default: 1 },
  disabled: { type: Boolean, default: false },
  activeColor: { type: String, default: '' },
  inactiveColor: { type: String, default: '' },
  showValue: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue', 'change', 'drag-start', 'drag-end'])

const currentValue = computed(() => props.modelValue)
const percentage = computed(() => ((currentValue.value - props.min) / (props.max - props.min)) * 100)

const trackStyle = computed(() => ({
  width: `${percentage.value}%`,
  backgroundColor: props.activeColor || undefined,
}))

const thumbStyle = computed(() => ({
  left: `${percentage.value}%`,
}))

let startX = 0
let startValue = 0
let barWidth = 0

function getBarWidth() {
  return new Promise((resolve) => {
    uni.createSelectorQuery().in(getCurrentInstance()).select('.zq-slider__bar').boundingClientRect((rect) => {
      resolve(rect ? rect.width : 300)
    }).exec()
  })
}

function clampValue(val) {
  val = Math.round(val / props.step) * props.step
  return Math.min(Math.max(val, props.min), props.max)
}

function onTouchStart(e) {
  if (props.disabled) return
  startX = e.touches[0].clientX
  startValue = currentValue.value
  emit('drag-start')
  uni.createSelectorQuery().select('.zq-slider__bar').boundingClientRect((rect) => {
    barWidth = rect ? rect.width : 300
  }).exec()
}

function onTouchMove(e) {
  if (props.disabled || !barWidth) return
  const deltaX = e.touches[0].clientX - startX
  const deltaValue = (deltaX / barWidth) * (props.max - props.min)
  const val = clampValue(startValue + deltaValue)
  emit('update:modelValue', val)
}

function onTouchEnd() {
  if (props.disabled) return
  emit('change', currentValue.value)
  emit('drag-end')
}

function handleClick(e) {
  if (props.disabled) return
  uni.createSelectorQuery().select('.zq-slider__bar').boundingClientRect((rect) => {
    if (!rect) return
    const x = e.detail ? e.detail.x : e.touches?.[0]?.clientX
    if (x === undefined) return
    const percent = (x - rect.left) / rect.width
    const val = clampValue(props.min + percent * (props.max - props.min))
    emit('update:modelValue', val)
    emit('change', val)
  }).exec()
}

function getCurrentInstance() {
  return undefined
}
</script>

<style lang="scss" scoped>
.zq-slider {
  display: flex;
  align-items: center;
  padding: 20rpx 0;
}

.zq-slider__bar {
  position: relative;
  flex: 1;
  height: 6rpx;
  background-color: var(--color-bg-input);
  border-radius: 999rpx;
}

.zq-slider__track {
  position: absolute;
  left: 0;
  top: 0;
  height: 100%;
  background-color: var(--color-primary);
  border-radius: 999rpx;
}

.zq-slider__thumb {
  position: absolute;
  top: 50%;
  transform: translate(-50%, -50%);
  z-index: 1;
}

.zq-slider__thumb-btn {
  width: 44rpx;
  height: 44rpx;
  border-radius: 50%;
  background-color: #ffffff;
  box-shadow: 0 2rpx 8rpx rgba(0, 0, 0, 0.15);
}

.zq-slider--disabled {
  opacity: 0.5;
}

.zq-slider__value {
  margin-left: 16rpx;
  font-size: 24rpx;
  color: var(--color-text-secondary);
  min-width: 48rpx;
  text-align: center;
}
</style>
