<template>
  <view class="zq-time-picker" :class="[
    { 'zq-time-picker--disabled': disabled },
    { 'zq-time-picker--error': error },
    { 'zq-time-picker--border': border },
  ]">
    <view v-if="label || $slots.label" class="zq-time-picker__label" :style="labelStyle">
      <text v-if="required" class="zq-time-picker__required">*</text>
      <slot name="label">
        <text class="zq-time-picker__label-text">{{ label }}</text>
      </slot>
    </view>
    <picker
      mode="time"
      :value="modelValue || ''"
      :start="start"
      :end="end"
      :disabled="disabled"
      @change="handleChange"
    >
      <view class="zq-time-picker__body">
        <text v-if="modelValue" class="zq-time-picker__value">{{ modelValue }}</text>
        <text v-else class="zq-time-picker__placeholder">{{ placeholder }}</text>
        <zq-icon v-if="!disabled" name="clock" :size="16" color="var(--color-text-placeholder)" />
      </view>
    </picker>
    <view v-if="errorMessage" class="zq-time-picker__error-msg">
      <text class="zq-time-picker__error-text">{{ errorMessage }}</text>
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  modelValue: { type: String, default: '' },
  label: { type: String, default: '' },
  placeholder: { type: String, default: '请选择时间' },
  disabled: { type: Boolean, default: false },
  border: { type: Boolean, default: true },
  required: { type: Boolean, default: false },
  error: { type: Boolean, default: false },
  errorMessage: { type: String, default: '' },
  labelWidth: { type: String, default: '180rpx' },
  start: { type: String, default: '' },
  end: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue', 'change'])

const labelStyle = computed(() => ({ width: props.labelWidth }))

function handleChange(e) {
  const value = e.detail.value
  emit('update:modelValue', value)
  emit('change', value)
}
</script>

<style lang="scss" scoped>
.zq-time-picker {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  padding: 12rpx 32rpx;
  background-color: var(--color-bg-card);
  min-height: 88rpx;
}

.zq-time-picker--border {
  position: relative;
  &::after {
    content: '';
    position: absolute;
    bottom: 0;
    left: 32rpx;
    right: 32rpx;
    height: 1rpx;
    background-color: var(--color-divider);
  }
}

.zq-time-picker--disabled {
  opacity: 0.6;
}

.zq-time-picker__label {
  display: flex;
  align-items: center;
  flex-shrink: 0;
  margin-right: 24rpx;
}

.zq-time-picker__required {
  color: var(--color-error);
  font-size: 28rpx;
  margin-right: 4rpx;
}

.zq-time-picker__label-text {
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-time-picker {
  :deep(.uni-picker-container) {
    flex: 1;
    min-width: 0;
  }
}

.zq-time-picker__body {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
}

.zq-time-picker__value {
  flex: 1;
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-time-picker__placeholder {
  flex: 1;
  font-size: 28rpx;
  color: var(--color-text-placeholder);
}

.zq-time-picker--error .zq-time-picker__value {
  color: var(--color-error);
}

.zq-time-picker__error-msg {
  width: 100%;
  padding-top: 8rpx;
}

.zq-time-picker__error-text {
  font-size: 24rpx;
  color: var(--color-error);
}
</style>
