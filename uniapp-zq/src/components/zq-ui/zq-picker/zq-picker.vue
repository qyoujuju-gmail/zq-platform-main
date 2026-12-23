<template>
  <view class="zq-picker" :class="[
    { 'zq-picker--disabled': disabled },
    { 'zq-picker--error': error },
    { 'zq-picker--border': border },
  ]">
    <view v-if="label || $slots.label" class="zq-picker__label" :style="labelStyle">
      <text v-if="required" class="zq-picker__required">*</text>
      <slot name="label">
        <text class="zq-picker__label-text">{{ label }}</text>
      </slot>
    </view>
    <picker
      :mode="mode"
      :value="pickerValue"
      :range="range"
      :range-key="rangeKey"
      :disabled="disabled"
      @change="handleChange"
    >
      <view class="zq-picker__body">
        <text v-if="displayText" class="zq-picker__value">{{ displayText }}</text>
        <text v-else class="zq-picker__placeholder">{{ placeholder }}</text>
        <zq-icon v-if="!disabled" name="chevron-down" :size="16" color="var(--color-text-placeholder)" />
      </view>
    </picker>
    <view v-if="errorMessage" class="zq-picker__error-msg">
      <text class="zq-picker__error-text">{{ errorMessage }}</text>
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  modelValue: { type: [String, Number, Array], default: '' },
  mode: { type: String, default: 'selector' },
  label: { type: String, default: '' },
  placeholder: { type: String, default: '请选择' },
  disabled: { type: Boolean, default: false },
  border: { type: Boolean, default: true },
  required: { type: Boolean, default: false },
  error: { type: Boolean, default: false },
  errorMessage: { type: String, default: '' },
  labelWidth: { type: String, default: '180rpx' },
  range: { type: Array, default: () => [] },
  rangeKey: { type: String, default: '' },
  valueKey: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue', 'change'])

const labelStyle = computed(() => ({ width: props.labelWidth }))

const pickerValue = computed(() => {
  if (props.mode === 'selector') {
    if (props.valueKey) {
      return props.range.findIndex(item => item[props.valueKey] === props.modelValue)
    }
    return props.range.indexOf(props.modelValue)
  }
  return props.modelValue
})

const displayText = computed(() => {
  if (props.modelValue === '' || props.modelValue === null || props.modelValue === undefined) {
    return ''
  }
  if (props.mode === 'selector') {
    const index = pickerValue.value
    if (index >= 0 && index < props.range.length) {
      const item = props.range[index]
      return props.rangeKey ? item[props.rangeKey] : item
    }
    return ''
  }
  return String(props.modelValue)
})

function handleChange(e) {
  let value = e.detail.value
  if (props.mode === 'selector') {
    const index = Number(value)
    if (index >= 0 && index < props.range.length) {
      const item = props.range[index]
      value = props.valueKey ? item[props.valueKey] : item
    }
  }
  emit('update:modelValue', value)
  emit('change', value)
}
</script>

<style lang="scss" scoped>
.zq-picker {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  padding: 12rpx 32rpx;
  background-color: var(--color-bg-card);
  min-height: 88rpx;
}

.zq-picker--border {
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

.zq-picker--disabled {
  opacity: 0.6;
}

.zq-picker__label {
  display: flex;
  align-items: center;
  flex-shrink: 0;
  margin-right: 24rpx;
}

.zq-picker__required {
  color: var(--color-error);
  font-size: 28rpx;
  margin-right: 4rpx;
}

.zq-picker__label-text {
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-picker__body {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-width: 0;
}

.zq-picker__value {
  flex: 1;
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-picker__placeholder {
  flex: 1;
  font-size: 28rpx;
  color: var(--color-text-placeholder);
}

.zq-picker--error .zq-picker__value {
  color: var(--color-error);
}

.zq-picker__error-msg {
  width: 100%;
  padding-top: 8rpx;
}

.zq-picker__error-text {
  font-size: 24rpx;
  color: var(--color-error);
}
</style>
