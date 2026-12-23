<template>
  <view
    class="zq-radio"
    :class="[
      { 'zq-radio--checked': isChecked },
      { 'zq-radio--disabled': disabled },
      { 'zq-radio--label-left': labelPosition === 'left' },
    ]"
    @click="handleClick"
  >
    <view class="zq-radio__icon" :style="iconStyle">
      <view v-if="isChecked" class="zq-radio__icon-dot" :style="dotStyle" />
    </view>
    <text v-if="$slots.default || label" class="zq-radio__label">
      <slot>{{ label }}</slot>
    </text>
  </view>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  name: { type: [String, Number], required: true },
  modelValue: { type: [String, Number], default: '' },
  label: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
  checkedColor: { type: String, default: '' },
  labelPosition: {
    type: String,
    default: 'right',
    validator: (v) => ['left', 'right'].includes(v),
  },
})

const emit = defineEmits(['update:modelValue', 'change'])

const isChecked = computed(() => props.modelValue === props.name)

const iconStyle = computed(() => {
  if (isChecked.value) {
    return { borderColor: props.checkedColor || 'var(--color-primary)' }
  }
  return {}
})

const dotStyle = computed(() => ({
  backgroundColor: props.checkedColor || 'var(--color-primary)',
}))

function handleClick() {
  if (props.disabled) return
  emit('update:modelValue', props.name)
  emit('change', props.name)
}
</script>

<style lang="scss" scoped>
.zq-radio {
  display: inline-flex;
  align-items: center;
  gap: 12rpx;
}

.zq-radio--label-left {
  flex-direction: row-reverse;
}

.zq-radio__icon {
  width: 40rpx;
  height: 40rpx;
  border: 2rpx solid var(--color-border);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
  flex-shrink: 0;
  box-sizing: border-box;
}

.zq-radio--checked .zq-radio__icon {
  border-color: var(--color-primary);
}

.zq-radio__icon-dot {
  width: 20rpx;
  height: 20rpx;
  border-radius: 50%;
  background-color: var(--color-primary);
}

.zq-radio--disabled {
  opacity: 0.5;
}

.zq-radio__label {
  font-size: 28rpx;
  color: var(--color-text-primary);
  line-height: 1.4;
}

.zq-radio--disabled .zq-radio__label {
  color: var(--color-text-disabled);
}
</style>
