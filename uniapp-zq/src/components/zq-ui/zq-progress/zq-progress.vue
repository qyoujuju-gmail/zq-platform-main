<template>
  <view class="zq-progress">
    <view class="zq-progress__bar" :style="{ height: `${strokeWidth}rpx`, borderRadius: `${strokeWidth}rpx` }">
      <view class="zq-progress__track" :style="trackStyle" />
    </view>
    <text v-if="showPivot" class="zq-progress__pivot" :style="pivotStyle">{{ pivotText || `${percentage}%` }}</text>
  </view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  percentage: { type: Number, default: 0 },
  strokeWidth: { type: Number, default: 8 },
  color: { type: String, default: '' },
  trackColor: { type: String, default: '' },
  showPivot: { type: Boolean, default: true },
  pivotText: { type: String, default: '' },
  pivotColor: { type: String, default: '' },
  inactive: { type: Boolean, default: false },
})

const trackStyle = computed(() => ({
  width: `${Math.min(Math.max(props.percentage, 0), 100)}%`,
  backgroundColor: props.inactive ? 'var(--color-text-disabled)' : (props.color || 'var(--color-primary)'),
  borderRadius: `${props.strokeWidth}rpx`,
}))

const pivotStyle = computed(() => ({
  color: props.pivotColor || (props.inactive ? 'var(--color-text-disabled)' : 'var(--color-primary)'),
}))
</script>

<style lang="scss" scoped>
.zq-progress {
  display: flex;
  align-items: center;
  width: 100%;
}

.zq-progress__bar {
  flex: 1;
  background-color: var(--color-bg-input);
  overflow: hidden;
}

.zq-progress__track {
  height: 100%;
  transition: width 0.3s ease;
}

.zq-progress__pivot {
  margin-left: 12rpx;
  font-size: 24rpx;
  font-weight: 500;
  white-space: nowrap;
  flex-shrink: 0;
}
</style>
