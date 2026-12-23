<template>
  <view
    class="zq-switch"
    :class="[
      { 'zq-switch--on': isOn },
      { 'zq-switch--disabled': disabled },
      { 'zq-switch--loading': loading },
      `zq-switch--${size}`,
    ]"
    :style="switchStyle"
    @click.stop="handleClick"
  >
    <view class="zq-switch__node">
      <view v-if="loading" class="zq-switch__loading" />
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  modelValue: { type: [Boolean, String, Number], default: false },
  activeValue: { type: [Boolean, String, Number], default: true },
  inactiveValue: { type: [Boolean, String, Number], default: false },
  activeColor: { type: String, default: '' },
  inactiveColor: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
  loading: { type: Boolean, default: false },
  size: {
    type: String,
    default: 'normal',
    validator: (v) => ['small', 'normal', 'large'].includes(v),
  },
})

const emit = defineEmits(['update:modelValue', 'change'])

const isOn = computed(() => props.modelValue === props.activeValue)

const switchStyle = computed(() => {
  const style = {}
  if (isOn.value && props.activeColor) {
    style.backgroundColor = props.activeColor
  }
  if (!isOn.value && props.inactiveColor) {
    style.backgroundColor = props.inactiveColor
  }
  return style
})

function handleClick() {
  if (props.disabled || props.loading) return
  const newValue = isOn.value ? props.inactiveValue : props.activeValue
  emit('update:modelValue', newValue)
  emit('change', newValue)
}
</script>

<style lang="scss" scoped>
.zq-switch {
  position: relative;
  display: inline-flex;
  width: 96rpx;
  height: 52rpx;
  border-radius: 52rpx;
  background-color: var(--color-border);
  transition: background-color 0.3s;
  flex-shrink: 0;
}

.zq-switch--on {
  background-color: var(--color-primary);
}

.zq-switch--small {
  width: 76rpx;
  height: 42rpx;
}

.zq-switch--large {
  width: 112rpx;
  height: 60rpx;
}

.zq-switch__node {
  position: absolute;
  top: 4rpx;
  left: 4rpx;
  width: 44rpx;
  height: 44rpx;
  border-radius: 50%;
  background-color: #ffffff;
  box-shadow: 0 2rpx 4rpx rgba(0, 0, 0, 0.15);
  transition: transform 0.3s;
  display: flex;
  align-items: center;
  justify-content: center;
}

.zq-switch--on .zq-switch__node {
  transform: translateX(44rpx);
}

.zq-switch--small .zq-switch__node {
  width: 34rpx;
  height: 34rpx;
}

.zq-switch--small.zq-switch--on .zq-switch__node {
  transform: translateX(34rpx);
}

.zq-switch--large .zq-switch__node {
  width: 52rpx;
  height: 52rpx;
}

.zq-switch--large.zq-switch--on .zq-switch__node {
  transform: translateX(52rpx);
}

.zq-switch--disabled {
  opacity: 0.5;
}

.zq-switch__loading {
  width: 28rpx;
  height: 28rpx;
  border: 3rpx solid var(--color-border);
  border-top-color: var(--color-primary);
  border-radius: 50%;
  animation: zq-switch-spin 0.6s linear infinite;
}

@keyframes zq-switch-spin {
  to { transform: rotate(360deg); }
}
</style>
